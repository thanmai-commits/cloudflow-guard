"""Run the installed wheel's public controls from the checkout in a fresh output root."""

import json
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from xml.etree import ElementTree

from cloudflow_guard.adapters.sqs import list_queues
from cloudflow_guard.safety import local_client


def control(root: Path, worker: str, code: int, count: int, total: int) -> None:
    target = root / worker
    result = subprocess.run(
        [
            Path(sys.executable).with_name("cloudflow"),
            "run",
            "scenarios/duplicate-order.yaml",
            "--worker",
            f"examples/{worker}.py",
            "--report-dir",
            target,
        ],
        timeout=30,
        check=False,
    )
    if result.returncode != code:
        sys.exit(f"{worker} expected exit {code}, got {result.returncode}")
    (directory,) = target.iterdir()
    report = json.loads((directory / "report.json").read_bytes())
    suite = ElementTree.parse(directory / "junit.xml").getroot()
    status = "FAIL" if code else "PASS"
    assert report["schema_version"] == 1 and report["execution"] == "complete"
    assert report["scenario"] == suite.get("name") == "duplicate-order"
    assert report["run_id"] == suite.get("id") == directory.name
    assert report["status"] == status and report["errors"] == []
    assert report["cleanup"] == "succeeded"
    assert report["messages_sent"] == report["messages_consumed"] == 3
    assert report["expected"] == {"payment_count": 1, "total_cents": 10000}
    assert report["observed"] == {
        "payment_count": count,
        "total_cents": total,
        "payment_count_lower_bound": None,
    }
    assert report["assertions"] == {
        "payment_count": status,
        "total_cents": status,
        "order_id": "PASS",
        "amount_cents": "PASS",
    }
    assert suite.get("tests") == "4" and len(suite.findall("testcase")) == 4
    assert suite.get("errors") == suite.get("skipped") == "0"
    assert not suite.findall(".//error") and not suite.findall(".//skipped")
    assert int(suite.get("failures")) == len(suite.findall(".//failure")) == 2 * code
    assert {
        case.get("name"): "FAIL" if case.find("failure") is not None else "PASS"
        for case in suite.findall("testcase")
    } == report["assertions"]
    assert float(suite.get("time")) == report["duration_seconds"] > 0
    print(f"{worker} exit {code}, JSON and JUnit verified", flush=True)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without Python optimization")
    output = Path(sys.argv[1])
    output.mkdir(parents=True, exist_ok=False)
    with closing(local_client()) as client:
        before = set(list_queues(client))
        try:
            control(output, "buggy", 1, 3, 30000)
            control(output, "safe", 0, 1, 10000)
        finally:
            if set(list_queues(client)) != before:
                sys.exit("Queue set changed. Inspect the dedicated instance.")
    print("Queue set unchanged")
