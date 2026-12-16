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
