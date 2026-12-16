"""Scope a scenario's resources to one run."""

import json
from contextlib import closing, contextmanager
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from uuid import uuid4

from .adapters.sqs import owned_queue, send_copies
from .assertions.sqlite import Observation, observe
from .config import Scenario
from .deadline import remaining
from .safety import local_client
from .worker import resolve_worker, run_worker, verify_receipt


@dataclass(frozen=True)
class Run:
    run_id: str
    queue_url: str
    state_dir: Path
    message_ids: tuple[str, ...]
    deadline: float


@contextmanager
def injected_run(scenario: Scenario):
    deadline = monotonic() + scenario.timeout_seconds
    run_id = uuid4().hex
    body = json.dumps(
        scenario.payload.model_dump(), sort_keys=True, separators=(",", ":")
    )
    with (
        TemporaryDirectory(prefix=f"cloudflow-{run_id}-") as directory,
        closing(local_client()) as client,
        owned_queue(client, deadline=deadline) as url,
    ):
        ids = send_copies(client, url, body, scenario.copies, deadline)
        yield Run(run_id, url, Path(directory).resolve(), ids, deadline)
        remaining(deadline)


@dataclass(frozen=True)
class Result:
    run_id: str
    queue_url: str
    message_ids: tuple[str, ...]
    consumed: int
    observation: Observation

    @property
    def passed(self) -> bool:
        return not self.observation.failures


def execute(scenario: Scenario, *, worker: Path) -> Result:
    """Mismatches are observations. Operational and cleanup errors propagate."""
    selected = resolve_worker(worker)
    with injected_run(scenario) as run:
        run_worker(
            selected, run.queue_url, run.state_dir, len(run.message_ids), run.deadline
        )
        consumed = verify_receipt(run.state_dir, run.message_ids)
        observed = observe(run.state_dir, scenario, run.deadline)
        return Result(run.run_id, run.queue_url, run.message_ids, consumed, observed)
