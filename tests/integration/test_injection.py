import json
from contextlib import closing
from pathlib import Path
from time import monotonic

import pytest

from cloudflow_guard import engine
from cloudflow_guard.adapters.sqs import list_queues, owned_queue
from cloudflow_guard.config import load_scenario
from cloudflow_guard.safety import local_client

pytestmark = pytest.mark.integration
SCENARIO = load_scenario(Path("scenarios/duplicate-order.yaml"))


def test_injected_inputs():
    with closing(local_client()) as client:
        with engine.injected_run(SCENARIO) as run:
            assert len(set(run.message_ids)) == SCENARIO.copies
            tags = client.list_queue_tags(QueueUrl=run.queue_url)["Tags"]
            assert tags["cloudflow-run"]
            bodies = {}
            while len(bodies) < SCENARIO.copies and monotonic() < run.deadline - 3:
                response = client.receive_message(
                    QueueUrl=run.queue_url, MaxNumberOfMessages=10, WaitTimeSeconds=1
                )
                for msg in response.get("Messages", []):
                    bodies[msg["MessageId"]] = msg["Body"]
            assert set(bodies) == set(run.message_ids)
            assert set(bodies.values()) == {
                json.dumps(
                    SCENARIO.payload.model_dump(), sort_keys=True, separators=(",", ":")
                )
            }
            print("Verified distinct IDs", run.message_ids)
        assert run.queue_url not in list_queues(client)
        assert not run.state_dir.exists()


def test_partial_send_cleanup(monkeypatch):
    client = local_client()
    calls = []

    def abort_second(params, **kwargs):
        calls.append(params["QueueUrl"])
        if len(calls) == 2:
            raise RuntimeError("interrupt second send")

    client.meta.events.register("before-parameter-build.sqs.SendMessage", abort_second)
    monkeypatch.setattr(engine, "local_client", lambda: client)
    with closing(local_client()) as observer, owned_queue(observer) as other:
        with (
            pytest.raises(RuntimeError, match="second send"),
            engine.injected_run(SCENARIO),
        ):
            pytest.fail("partial run")
        assert len(calls) == 2
        urls = list_queues(observer)
        assert other in urls and calls[0] not in urls
