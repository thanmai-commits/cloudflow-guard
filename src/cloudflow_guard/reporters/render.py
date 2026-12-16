"""Encode only sanitized report fields. Never render exception strings."""

import json
from dataclasses import asdict
from pathlib import Path
from xml.etree import ElementTree as ET

from rich.console import Console

from .model import Report


def json_report(report: Report) -> bytes:
    data = asdict(report) | {"status": report.status}
    return (json.dumps(data, indent=2, allow_nan=False) + "\n").encode()


def junit_report(report: Report) -> bytes:
    suite = ET.Element(
        "testsuite",
        name=report.scenario,
        id=report.run_id,
        time=f"{report.duration_seconds:.6f}",
    )
    props = ET.SubElement(suite, "properties")
    for key, value in (("run_id", report.run_id), ("cleanup", report.cleanup)):
        ET.SubElement(props, "property", name=key, value=value)
    for name, status in report.assertions.items():
        case = ET.SubElement(suite, "testcase", classname=report.scenario, name=name)
        if status == "SKIP":
            ET.SubElement(case, "skipped", message="Observation unavailable")
        elif status == "FAIL":
            ET.SubElement(case, "failure", message=f"{name} differs from scenario")
    for error in report.errors:
        case = ET.SubElement(
            suite, "testcase", classname=report.scenario, name=error.category
        )
        ET.SubElement(case, "error", type=error.category, message=error.message)
    for attr, tag in (
        ("tests", "testcase"),
        ("errors", "error"),
        ("failures", "failure"),
        ("skipped", "skipped"),
    ):
        suite.set(attr, str(len(suite.findall(".//" + tag))))
    return ET.tostring(suite, encoding="utf-8", xml_declaration=True)


def _number(value: int | None) -> str:
    return "unavailable" if value is None else str(value)


def terminal(report: Report, directory: Path, *, published: bool) -> None:
    console = Console(markup=False, highlight=False, emoji=False)
    console.print(f"Scenario {report.scenario}  |  Run {report.run_id}")
    console.print(
        f"Messages sent {_number(report.messages_sent)}  |  consumed {_number(report.messages_consumed)}"
    )
    for name, status in report.assertions.items():
        detail = ""
        if name in report.expected:
            actual = _number(report.observed[name])
            if (
                name == "payment_count"
                and report.observed["payment_count_lower_bound"] is not None
            ):
                actual = f"at least {report.observed['payment_count_lower_bound']}"
            detail = f"  expected {report.expected[name]}, observed {actual}"
        console.print(f"  {name}  {status}{detail}")
    console.print(
        f"Execution {report.execution}  |  Duration {report.duration_seconds:.6f}s  |  Cleanup {report.cleanup}"
    )
    for error in report.errors:
        console.print(f"{error.category}: {error.message}")
    label = "Reports" if published else "Incomplete reports"
    console.print(
        f"{label} under {str(directory)!r} (report.json, junit.xml)", soft_wrap=True
    )
    console.print(
        f"Verdict {report.status}",
        style={"PASS": "green", "FAIL": "yellow", "ERROR": "red"}[report.status],
    )
