from hashlib import md5
from pathlib import Path
from time import monotonic, sleep
from unittest.mock import Mock, patch

import pytest

from cloudflow_guard.adapters.sqs import InjectionError, send_copies
from cloudflow_guard.config import load_scenario
from cloudflow_guard.deadline import network_budget
from cloudflow_guard.engine import injected_run
from cloudflow_guard.safety import QUEUE_BASE

SCENARIO = load_scenario(Path("scenarios/duplicate-order.yaml"))


def reply(body, mid):
    return {
        "MessageId": mid,
        "MD5OfMessageBody": md5(body.encode(), usedforsecurity=False).hexdigest(),
        "ResponseMetadata": {"HTTPStatusCode": 200},
    }


@pytest.mark.parametrize(
    "second",
    [
        {},
        reply("x", ""),
        reply("x", "first"),
        reply("wrong", "second"),
        reply("x", "second") | {"ResponseMetadata": {}},
        TimeoutError(),
    ],
)
def test_ambiguous_send_aborts(second):
    client = Mock()
    client.send_message.side_effect = [reply("x", "first"), second]
    with pytest.raises((InjectionError, TimeoutError)):
        send_copies(client, QUEUE_BASE + "test", "x", 3, monotonic() + 1)
    assert client.send_message.call_count == 2


def test_blocked_request_budget():
    with pytest.raises(TimeoutError), network_budget(monotonic() + 0.03):
        sleep(1)
    with pytest.raises(TimeoutError), network_budget(monotonic() - 1):
        pytest.fail("expired")


@pytest.mark.parametrize("failure", [RuntimeError, KeyboardInterrupt])
def test_interrupted_run(failure):
    with (
        patch("cloudflow_guard.engine.local_client") as factory,
        patch("cloudflow_guard.engine.owned_queue") as queue,
        patch("cloudflow_guard.engine.send_copies", return_value=("a", "b", "c")),
    ):
        with pytest.raises(failure), injected_run(SCENARIO) as run:
            assert run.state_dir.stat().st_mode & 0o077 == 0
            raise failure
        queue.return_value.__exit__.assert_called_once()
        factory.return_value.close.assert_called_once()
        assert not run.state_dir.exists()
