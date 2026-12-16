"""Run explicitly with the dedicated emulator stopped or paused."""

from pathlib import Path

import pytest
from botocore.exceptions import EndpointConnectionError, ReadTimeoutError

from cloudflow_guard.config import load_scenario
from cloudflow_guard.engine import injected_run


@pytest.mark.integration
def test_no_emulator():
    scenario = load_scenario(Path("scenarios/duplicate-order.yaml"))
    with (
        pytest.raises((EndpointConnectionError, ReadTimeoutError)),
        injected_run(scenario),
    ):
        pytest.fail("expected an unavailable local emulator")


@pytest.mark.integration
def test_cli_outage(tmp_path):
    import json

    from typer.testing import CliRunner

    from cloudflow_guard.cli import app

    result = CliRunner().invoke(
        app,
        [
            "run",
            "scenarios/duplicate-order.yaml",
            "--worker",
            "examples/safe.py",
            "--report-dir",
            str(tmp_path),
        ],
    )
    assert result.exit_code == 2
    report = json.loads(next(tmp_path.glob("*/report.json")).read_text())
    assert report["status"] == "ERROR"
    assert report["errors"][0]["category"] == "infrastructure"
    assert report["messages_sent"] is report["messages_consumed"] is None
    assert set(report["assertions"].values()) == {"SKIP"}
