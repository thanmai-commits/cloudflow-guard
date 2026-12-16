import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from time import monotonic
from unittest.mock import Mock, patch

import pytest
from order_worker import process

from cloudflow_guard.config import load_scenario
from cloudflow_guard.engine import execute
from cloudflow_guard.safety import ENDPOINT, QUEUE_BASE
from cloudflow_guard.worker import OUTPUT_LIMIT, WorkerError, run_worker, verify_receipt

SCENARIO = load_scenario(Path("scenarios/duplicate-order.yaml"))
URL = QUEUE_BASE + "test"


def test_validate_before_queue(tmp_path):
    bad = tmp_path / "worker.txt"
    bad.write_text("")
    link = tmp_path / "worker.py"
    link.symlink_to(bad)
    with patch("cloudflow_guard.engine.local_client") as factory:
        for path in (bad, link, tmp_path, tmp_path / "absent.py"):
            with pytest.raises(WorkerError):
                execute(SCENARIO, worker=path)
        factory.assert_not_called()


def test_argument_list_and_isolation(tmp_path, monkeypatch):
    script = tmp_path / "a ; exit 1.py"
    script.write_text("""import sys, os, json
from pathlib import Path
Path("args").write_text(json.dumps([sys.executable, sys.argv[1:], list(os.environ)]))
""")
    for name in (
        "AWS_ACCESS_KEY_ID",
        "HTTP_PROXY",
        "https_proxy",
        "AWS_PROFILE",
        "PYTHONPATH",
    ):
        monkeypatch.setenv(name, "synthetic")
    run_worker(script, URL, tmp_path, SCENARIO.copies, monotonic() + 3)
    executable, args, env = json.loads((tmp_path / "args").read_text())
    assert executable == sys.executable
    assert args == [
        "--queue-url",
        URL,
        "--endpoint",
        ENDPOINT,
        "--state-dir",
        str(tmp_path),
        "--expected-inputs",
        str(SCENARIO.copies),
    ]
    assert not any(
        name.startswith("AWS_") or "PROXY" in name.upper() or name == "PYTHONPATH"
        for name in env
    )


def test_noisy_failure(tmp_path):
    script = tmp_path / "fail.py"
    script.write_text("print('x'*1000000+'tail')\nraise SystemExit(7)")
    with pytest.raises(WorkerError, match="exited 7") as error:
        run_worker(script, URL, tmp_path, 2, monotonic() + 3)
    assert "tail" in str(error.value)
    assert len(str(error.value)) < OUTPUT_LIMIT + 100


def test_timeout_kills_and_reaps(tmp_path):
    script = tmp_path / "hang.py"
    script.write_text("""import signal,os,time
from pathlib import Path
signal.signal(signal.SIGTERM,signal.SIG_IGN)
Path("pid").write_text(str(os.getpid()))
time.sleep(30)
""")
    start = monotonic()
    with pytest.raises(WorkerError, match="deadline"):
        run_worker(script, URL, tmp_path, 2, start + 1)
    assert monotonic() - start < 4
    with pytest.raises(ProcessLookupError):
        os.kill(int((tmp_path / "pid").read_text()), 0)


@pytest.mark.parametrize(
    "body",
    [
        "{",
        "{}",
        '["a"]',
        '["a","a"]',
        '["a","x"]',
        '["a",null]',
        '["a","b","c"]',
        " " * 16385,
    ],
)
def test_incomplete_receipt(tmp_path, body):
    (tmp_path / "consumed.json").write_text(body)
    with pytest.raises(WorkerError):
        verify_receipt(tmp_path, ("a", "b"))


def test_exact_receipt(tmp_path):
    path = tmp_path / "consumed.json"
    other = tmp_path / "receipt"
    other.write_text('["b","a"]')
    path.symlink_to(other)
    with pytest.raises(WorkerError):
        verify_receipt(tmp_path, ("a", "b"))
    path.unlink()
    other.rename(path)
    assert verify_receipt(tmp_path, ("a", "b")) == 2


@pytest.mark.parametrize("unique", [True, False])
def test_commit_precedes_ack_even_on_redelivery(tmp_path, unique):
    client = Mock()
    ids = ["one", "one", "two"]
    client.receive_message.side_effect = [
        {
            "Messages": [
                {
                    "MessageId": mid,
                    "Body": SCENARIO.payload.model_dump_json(),
                    "ReceiptHandle": str(i),
                }
            ]
        }
        for i, mid in enumerate(ids)
    ]
    db_file = tmp_path / "ledger"

    def acknowledge(QueueUrl, ReceiptHandle):
        with closing(sqlite3.connect(db_file)) as reader:
            count = reader.execute("SELECT count(*) FROM payments").fetchone()[0]
        assert count == (1 if unique else int(ReceiptHandle) + 1)
        return {"ResponseMetadata": {"HTTPStatusCode": 200}}

    client.delete_message.side_effect = acknowledge
    with closing(sqlite3.connect(db_file)) as db:
        assert process(client, URL, db, len(set(ids)), unique_orders=unique) == sorted(
            set(ids)
        )
    assert client.delete_message.call_count == len(ids)


def test_database_error_never_acknowledged():
    client = Mock()
    client.receive_message.return_value = {
        "Messages": [{"Body": SCENARIO.payload.model_dump_json()}]
    }
    with closing(sqlite3.connect(":memory:")) as db:
        db.set_authorizer(
            lambda action, table, *_: (
                sqlite3.SQLITE_DENY
                if action == sqlite3.SQLITE_INSERT and table == "payments"
                else sqlite3.SQLITE_OK
            )
        )
        with pytest.raises(sqlite3.DatabaseError):
            process(client, URL, db, 2, unique_orders=True)
    client.delete_message.assert_not_called()


def test_failed_ack_produces_no_completion():
    client = Mock()
    client.receive_message.return_value = {
        "Messages": [
            {
                "Body": SCENARIO.payload.model_dump_json(),
                "ReceiptHandle": "x",
                "MessageId": "m",
            }
        ]
    }
    client.delete_message.return_value = {"ResponseMetadata": {"HTTPStatusCode": 500}}
    with (
        closing(sqlite3.connect(":memory:")) as db,
        pytest.raises(RuntimeError, match="acknowledgement"),
    ):
        process(client, URL, db, 2, unique_orders=False)


def test_exited_leader_cannot_leave_active_descendant(tmp_path):
    """The child closes the capture pipe and ignores TERM. It self-exits on regression."""
    script = tmp_path / "leader.py"
    script.write_text("""import subprocess, sys, time
from pathlib import Path
child = '''
import signal, time
from pathlib import Path
signal.signal(signal.SIGTERM, signal.SIG_IGN)
Path("ready").touch()
time.sleep(0.5)
Path("survived").touch()
'''
subprocess.Popen([sys.executable, "-c", child],
                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
while not Path("ready").exists():
    time.sleep(0.01)
""")
    run_worker(script, URL, tmp_path, 2, monotonic() + 3)
    import time

    time.sleep(0.6)
    assert (tmp_path / "ready").exists()
    assert not (tmp_path / "survived").exists()


def test_interrupted_spawn_keeps_handle_until_cleanup(tmp_path):
    import signal
    import subprocess

    original = subprocess.Popen
    children = []

    def interrupt(*args, **kwargs):
        children.append(original(*args, **kwargs))
        signal.raise_signal(signal.SIGINT)
        return children[-1]

    script = tmp_path / "wait.py"
    script.write_text("import time; time.sleep(10)")
    with (
        patch("cloudflow_guard.worker.subprocess.Popen", side_effect=interrupt),
        pytest.raises(KeyboardInterrupt),
    ):
        run_worker(script, URL, tmp_path, 2, monotonic() + 2)
    assert children[0].returncode is not None


def test_no_group_signal_after_reap():
    from cloudflow_guard.worker import _stop

    with patch("os.killpg") as send:
        _stop(Mock(returncode=0))
    send.assert_not_called()


@pytest.mark.skipif(not hasattr(os, "waitid"), reason="waitid ownership check")
def test_external_reap_does_not_signal_stale_group():
    from cloudflow_guard.worker import _stop

    with (
        patch("os.waitid", side_effect=ChildProcessError),
        patch("os.killpg") as send,
        pytest.raises(ChildProcessError),
    ):
        _stop(Mock(pid=123, returncode=None))
    send.assert_not_called()
