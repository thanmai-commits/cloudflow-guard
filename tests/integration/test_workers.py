from contextlib import closing
from pathlib import Path

import pytest

from cloudflow_guard.adapters.sqs import list_queues
from cloudflow_guard.config import load_scenario
from cloudflow_guard.engine import execute
from cloudflow_guard.safety import local_client
from cloudflow_guard.worker import WorkerError

pytestmark = pytest.mark.integration
SCENARIO = load_scenario(Path("scenarios/duplicate-order.yaml"))


@pytest.mark.parametrize("adapter,idempotent", [("buggy", False), ("safe", True)])
def test_payment_effects(adapter, idempotent):
    result = execute(SCENARIO, worker=Path("examples") / f"{adapter}.py")
    with closing(local_client()) as client:
        assert result.queue_url not in list_queues(client)
        with pytest.raises(client.exceptions.QueueDoesNotExist):
            client.get_queue_url(QueueName=result.queue_url.rsplit("/", 1)[1])
    count = SCENARIO.expect.payment_count if idempotent else SCENARIO.copies
    print(adapter, result.run_id, result.consumed, result.observation, "queue removed")
    assert result.consumed == len(set(result.message_ids)) == SCENARIO.copies
    assert result.observation.payment_count == count
    assert result.observation.total_cents == count * SCENARIO.payload.amount_cents
    assert result.passed is idempotent


def test_premature_success_is_execution_error(tmp_path):
    script = tmp_path / "premature.py"
    script.write_text("""
import json, sys
from pathlib import Path
from contextlib import closing
from cloudflow_guard.safety import local_client, validate_queue_url
url = validate_queue_url(sys.argv[sys.argv.index("--queue-url") + 1])
with closing(local_client()) as sqs:
    msg = sqs.receive_message(QueueUrl=url, MaxNumberOfMessages=1, WaitTimeSeconds=1)["Messages"][0]
    sqs.delete_message(QueueUrl=url, ReceiptHandle=msg["ReceiptHandle"])
    Path("consumed.json").write_text(json.dumps([msg["MessageId"]]))
""")
    with closing(local_client()) as client:
        before = set(list_queues(client))
        with pytest.raises(WorkerError, match="Receipt"):
            execute(SCENARIO, worker=script)
        assert set(list_queues(client)) == before
