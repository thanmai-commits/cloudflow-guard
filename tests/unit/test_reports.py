import json
import os
from hashlib import md5
from pathlib import Path
from unittest.mock import Mock, patch
from xml.etree import ElementTree as ET

import pytest
from typer.testing import CliRunner

from cloudflow_guard import engine
from cloudflow_guard.assertions.sqlite import Observation
from cloudflow_guard.cli import app
from cloudflow_guard.config import load_scenario
from cloudflow_guard.reporters.files import output_directory, publish
from cloudflow_guard.reporters.model import snapshot
from cloudflow_guard.reporters.render import junit_report
from cloudflow_guard.safety import QUEUE_BASE
from cloudflow_guard.worker import WorkerError, WorkerTimeout

SCENARIO = Path("scenarios/duplicate-order.yaml")
CONFIG = load_scenario(SCENARIO)
SECRET = "synthetic-secret /private/worker/path"
RUNNER = CliRunner()


def invoke(root, worker="examples/safe.py", scenario=SCENARIO):
    return RUNNER.invoke(
        app, ["run", str(scenario), "--worker", str(worker), "--report-dir", str(root)]
    )


def read(root):
    (directory,) = root.iterdir()
    raw = (directory / "report.json").read_text()
    xml = (directory / "junit.xml").read_text()
    assert SECRET not in raw + xml
    data = json.loads(raw)
    suite = ET.fromstring(xml)
    for key, tag in (
        ("tests", "testcase"),
        ("skipped", "skipped"),
        ("failures", "failure"),
        ("errors", "error"),
    ):
        assert int(suite.get(key)) == len(suite.findall(".//" + tag))
    return data, suite


@pytest.fixture
def client(monkeypatch):
    class Missing(Exception):
        pass

    sdk = Mock()
    sdk.exceptions.QueueDoesNotExist = Missing
    sdk.get_queue_url.side_effect = Missing

    def create(QueueName, tags):
        response = {"QueueUrl": QUEUE_BASE + QueueName}
        sdk.get_queue_url.side_effect = None
        sdk.get_queue_url.return_value = response
        sdk.list_queue_tags.return_value = {"Tags": tags}
        return response

    def send(QueueUrl, MessageBody):
        return {
            "MessageId": str(sdk.send_message.call_count),
            "MD5OfMessageBody": md5(
                MessageBody.encode(), usedforsecurity=False
            ).hexdigest(),
            "ResponseMetadata": {"HTTPStatusCode": 200},
        }

    sdk.create_queue.side_effect = create
    sdk.send_message.side_effect = send

    def mark_deleted(**kwargs):
        sdk.get_queue_url.side_effect = Missing
        return sdk.delete_queue.return_value

    sdk.delete_queue.return_value = {"ResponseMetadata": {"HTTPStatusCode": 200}}
    sdk.delete_queue.side_effect = mark_deleted
    monkeypatch.setattr(engine, "local_client", lambda: sdk)
    return sdk


def test_invalid_config_and_missing_worker(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("name: [")
    root = tmp_path / "out"
    with patch.object(engine, "local_client") as factory:
        assert invoke(root, scenario=bad).exit_code == 2
        assert not root.exists()
        assert invoke(root, worker="absent.py").exit_code == 2
        factory.assert_not_called()
    data, suite = read(root)
    assert data["cleanup"] == "not_required"
    assert data["errors"][0]["category"] == "worker_path"
    assert suite.get("skipped") == "4"


@pytest.mark.parametrize(
    "error,category",
    [
        (KeyboardInterrupt(), "interrupted"),
        (WorkerTimeout(SECRET), "timeout"),
        (WorkerError(SECRET), "worker"),
    ],
)
def test_worker_failure_cleanup(client, tmp_path, error, category):
    with patch.object(engine, "run_worker", side_effect=error) as worker:
        result = invoke(tmp_path)
    assert result.exit_code == 2 and SECRET not in result.output
    assert "Verdict PASS" not in result.output
    client.delete_queue.assert_called_once()
    assert not worker.call_args.args[2].exists()
    data, suite = read(tmp_path)
    assert data["status"] == "ERROR" and data["cleanup"] == "succeeded"
    assert data["messages_sent"] == CONFIG.copies
    assert data["messages_consumed"] is None
    assert all(v is None for v in data["observed"].values())
    assert data["errors"][0]["category"] == category
    assert suite.get("skipped") == "4" and suite.get("errors") == "1"


@pytest.mark.parametrize(
    "receipt,category",
    [("not-json", "receipt"), ('["1"]', "receipt"), ('["1","2","3"]', "observation")],
)
def test_observation_errors(client, tmp_path, receipt, category):
    def worker(_script, _url, directory, *_):
        (directory / "consumed.json").write_text(receipt)
        (directory / "payments.sqlite3").write_bytes(b"bad")

    with patch.object(engine, "run_worker", side_effect=worker):
        assert invoke(tmp_path).exit_code == 2
    data, suite = read(tmp_path)
    assert data["errors"][0]["category"] == category
    assert data["messages_consumed"] == (
        CONFIG.copies if category == "observation" else None
    )
    assert suite.get("skipped") == "4"
    client.delete_queue.assert_called_once()


def test_partial_injection(client, tmp_path):
    send = client.send_message.side_effect

    def partial(**kwargs):
        if client.send_message.call_count > 1:
            raise TimeoutError
        return send(**kwargs)

    client.send_message.side_effect = partial
    assert invoke(tmp_path).exit_code == 2
    data, _ = read(tmp_path)
    assert data["messages_sent"] == 1
    assert data["messages_consumed"] is None
    assert data["cleanup"] == "succeeded"


@pytest.mark.parametrize("match", [True, False])
def test_cleanup_takes_precedence(client, tmp_path, match):
    client.delete_queue.side_effect = TimeoutError(SECRET)
    count = CONFIG.expect.payment_count + int(not match)
    observation = Observation(
        count, CONFIG.expect.total_cents, () if match else ("count",), True, True
    )
    with (
        patch.object(engine, "run_worker"),
        patch.object(engine, "verify_receipt", return_value=CONFIG.copies),
        patch.object(engine, "observe", return_value=observation),
    ):
        result = invoke(tmp_path)
    assert result.exit_code == 2 and "Verdict PASS" not in result.output
    data, suite = read(tmp_path)
    assert data["cleanup"] == "failed" and data["status"] == "ERROR"
    assert data["observed"]["payment_count"] == count
    assert suite.get("failures") == str(int(not match))
    assert suite.get("errors") == "1"


def test_unavailable_destination_before_acquisition(tmp_path):
    bad = tmp_path / "file"
    bad.write_text("unrelated")
    link = tmp_path / "link"
    link.symlink_to(tmp_path, target_is_directory=True)
    with patch.object(engine, "execute") as execute:
        for path in (link, link / "escape", tmp_path / ".." / "other", bad):
            assert invoke(path).exit_code == 2
        with patch(
            "cloudflow_guard.reporters.files.os.mkdir", side_effect=PermissionError
        ):
            assert invoke(tmp_path / "denied").exit_code == 2
        execute.assert_not_called()
    assert bad.read_text() == "unrelated"
    assert not (tmp_path / "escape").exists()


def test_repeated_runs_and_markup(tmp_path):
    root = tmp_path / "[bold]name"
    for _ in range(2):
        result = invoke(root, worker="missing.py")
        assert result.exit_code == 2 and "[bold]name" in result.output
    assert len(list(root.glob("*/report.json"))) == 2


def test_no_replacement(tmp_path):
    progress = engine.Progress()
    report = snapshot(CONFIG, progress, 0.1, WorkerError())
    with output_directory(tmp_path, progress.run_id) as fd:
        output = tmp_path / progress.run_id / "report.json"
        output.write_text("unrelated")
        with pytest.raises(FileExistsError):
            publish(fd, report)
        assert list(output.parent.iterdir()) == [output]
        assert output.read_text() == "unrelated"
    with pytest.raises(FileExistsError), output_directory(tmp_path, progress.run_id):
        pytest.fail("reused run directory")


def test_publication_failure_after_success(client, tmp_path):
    link = os.link

    def fail_second(src, dst, **kwargs):
        if dst == "report.json":
            client.delete_queue.assert_called_once()
            raise OSError(SECRET)
        link(src, dst, **kwargs)

    observation = Observation(
        CONFIG.expect.payment_count, CONFIG.expect.total_cents, (), True, True
    )
    with (
        patch.object(engine, "run_worker"),
        patch.object(engine, "verify_receipt", return_value=CONFIG.copies),
        patch.object(engine, "observe", return_value=observation),
        patch("os.link", side_effect=fail_second),
    ):
        result = invoke(tmp_path)
    assert result.exit_code == 2 and "Verdict ERROR" in result.output
    assert "Incomplete reports" in result.output and SECRET not in result.output
    assert not list(next(tmp_path.iterdir()).iterdir())


def test_lower_bound_and_xml_escaping():
    progress = engine.Progress(observation=Observation(11, None, ("overflow",)))
    progress.queue.cleanup = "succeeded"
    report = snapshot(CONFIG, progress, 1.25, None)
    report.scenario = 'a"&<b>'
    xml = ET.fromstring(junit_report(report))
    assert xml.get("name") == report.scenario
    assert xml.get("failures") == "1" and xml.get("skipped") == "3"
    assert report.observed["payment_count_lower_bound"] == 11
    assert report.observed["payment_count"] is report.observed["total_cents"] is None


def test_real_nonzero_worker_keeps_output_private(client, tmp_path):
    script = tmp_path / "bad.py"
    script.write_text(f"print({SECRET!r})\nraise SystemExit(9)")
    root = tmp_path / "results"
    result = invoke(root, worker=script)
    assert result.exit_code == 2 and SECRET not in result.output
    data, _ = read(root)
    assert data["execution"] == "incomplete"
    assert data["errors"][0]["category"] == "worker"
    client.delete_queue.assert_called_once()


def test_uncertain_creation(client, tmp_path):
    client.create_queue.side_effect = TimeoutError()
    assert invoke(tmp_path).exit_code == 2
    data, _ = read(tmp_path)
    assert data["cleanup"] == "unknown"
    client.delete_queue.assert_not_called()


def test_existing_output_symlink_preserved(tmp_path):
    progress = engine.Progress()
    report = snapshot(CONFIG, progress, 0.1, WorkerError())
    outside = tmp_path / "existing"
    outside.write_text("original")
    with output_directory(tmp_path, progress.run_id) as fd:
        target = tmp_path / progress.run_id / "junit.xml"
        target.symlink_to(outside)
        with pytest.raises(FileExistsError):
            publish(fd, report)
        assert target.is_symlink() and outside.read_text() == "original"


def test_actual_worker_timeout_exit_code(client, tmp_path):
    scenario = tmp_path / "case.yaml"
    scenario.write_text(
        SCENARIO.read_text().replace("timeout_seconds: 15", "timeout_seconds: 1")
    )
    script = tmp_path / "hang.py"
    script.write_text("import time; time.sleep(20)")
    root = tmp_path / "results"
    result = invoke(root, worker=script, scenario=scenario)
    assert result.exit_code == 2
    data, _ = read(root)
    assert data["errors"][0]["category"] == "timeout"
    assert data["cleanup"] == "succeeded"
    client.delete_queue.assert_called_once()


def test_delete_ack_without_removal_is_an_error(client, tmp_path):
    client.delete_queue.side_effect = None
    with (
        patch.object(engine, "run_worker"),
        patch.object(engine, "verify_receipt", return_value=CONFIG.copies),
        patch.object(
            engine, "observe", return_value=Observation(1, 10000, (), True, True)
        ),
    ):
        result = invoke(tmp_path)
    assert result.exit_code == 2
    data, suite = read(tmp_path)
    assert data["cleanup"] == "failed" and data["status"] == "ERROR"
    assert suite.find("testcase/error").get("type") == "cleanup"
    client.delete_queue.assert_called_once()
