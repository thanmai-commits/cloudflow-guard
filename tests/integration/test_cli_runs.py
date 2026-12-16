"""Run the installed command, two real adapters and the real Floci service."""

import json
import os
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

from cloudflow_guard.adapters.sqs import list_queues, owned_queue
from cloudflow_guard.config import load_scenario
from cloudflow_guard.safety import local_client

pytestmark = pytest.mark.integration
SCENARIO = Path("scenarios/duplicate-order.yaml")


@pytest.mark.parametrize("worker,code", [("buggy", 1), ("safe", 0)])
def test_public_controls(tmp_path, worker, code):
    config = load_scenario(SCENARIO)
    root = tmp_path / worker
    with closing(local_client()) as client, owned_queue(client) as other:
        before = set(list_queues(client))
        assert other in before
        process = subprocess.run(
            [
                str(Path(sys.executable).with_name("cloudflow")),
                "run",
                str(SCENARIO),
                "--worker",
                f"examples/{worker}.py",
                "--report-dir",
                str(root),
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=config.timeout_seconds + 12,
            env={**os.environ, "NO_COLOR": "1", "TERM": "dumb"},
        )
        assert set(list_queues(client)) == before
    assert process.returncode == code, process.stdout + process.stderr
    (directory,) = root.iterdir()
    data = json.loads((directory / "report.json").read_text())
    xml = ET.parse(directory / "junit.xml").getroot()
    status = "FAIL" if code else "PASS"
    count = config.copies if code else config.expect.payment_count
    assert data["run_id"] == directory.name == xml.get("id")
    assert data["scenario"] == config.name == xml.get("name")
    assert data["status"] == status
    assert f"Verdict {status}" in process.stdout
    assert data["schema_version"] == 1 and data["cleanup"] == "succeeded"
    assert data["messages_sent"] == data["messages_consumed"] == config.copies
    assert data["expected"] == config.expect.model_dump()
    assert data["observed"]["payment_count"] == count
    assert data["observed"]["total_cents"] == count * config.payload.amount_cents
    assert not data["errors"] and float(xml.get("time")) == data["duration_seconds"] > 0
    assert data["assertions"] == {
        "payment_count": status,
        "total_cents": status,
        "amount_cents": "PASS",
        "order_id": "PASS",
    }
    assert (
        int(xml.get("tests")) == len(xml.findall("testcase")) == len(data["assertions"])
    )
    assert (
        int(xml.get("failures"))
        == len(xml.findall("testcase/failure"))
        == (2 if code else 0)
    )
    assert xml.get("errors") == xml.get("skipped") == "0"
    for case in xml.findall("testcase"):
        assert (case.find("failure") is not None) == (
            data["assertions"][case.get("name")] == "FAIL"
        )
    print(worker, process.returncode, data["observed"], "cleanup verified")
