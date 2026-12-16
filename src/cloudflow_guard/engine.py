"""Scope a scenario's resources to one run."""

import json
from contextlib import ExitStack, closing, contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic
from uuid import uuid4

from .adapters.sqs import QueueProgress, owned_queue, send_copies
from .assertions.sqlite import Observation, observe
from .config import Scenario
from .deadline import remaining
from .safety import local_client
from .worker import WorkerCleanupError, resolve_worker, run_worker, verify_receipt


@dataclass(frozen=True)
class Run:
    run_id: str
    queue_url: str
    state_dir: Path
    message_ids: tuple[str, ...]
    deadline: float


@dataclass
class Progress:
    """Facts retained if a later operation fails, including during cleanup."""

    run_id: str = field(default_factory=lambda: uuid4().hex, init=False)
    queue: QueueProgress = field(default_factory=QueueProgress)
    stage: str = "worker_path"
    consumed: int | None = None
    observation: Observation | None = None
    cleanup_failed: bool = False


@contextmanager
def injected_run(scenario: Scenario, *, progress: Progress | None = None):
    deadline = monotonic() + scenario.timeout_seconds
    progress = progress or Progress()
    progress.stage = "infrastructure"
    body = json.dumps(
        scenario.payload.model_dump(), sort_keys=True, separators=(",", ":")
    )
    resources = ExitStack()
    try:
        directory = resources.enter_context(
            TemporaryDirectory(prefix=f"cloudflow-{progress.run_id}-")
        )
        client = resources.enter_context(closing(local_client()))
        url = resources.enter_context(
            owned_queue(client, deadline=deadline, progress=progress.queue)
        )
        progress.stage = "injection"
        ids = send_copies(
            client, url, body, scenario.copies, deadline, progress=progress.queue
        )
        yield Run(progress.run_id, url, Path(directory).resolve(), ids, deadline)
        remaining(deadline)
    finally:
        try:
            resources.close()
        except BaseException:
            progress.cleanup_failed = True
            raise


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


def execute(
    scenario: Scenario, *, worker: Path, progress: Progress | None = None
) -> Result:
    """Mismatches are observations. Operational and cleanup errors propagate."""
    progress = progress or Progress()
    selected = resolve_worker(worker)
    with injected_run(scenario, progress=progress) as run:
        progress.stage = "worker"
        try:
            run_worker(
                selected,
                run.queue_url,
                run.state_dir,
                len(run.message_ids),
                run.deadline,
            )
        except WorkerCleanupError:
            progress.cleanup_failed = True
            raise
        progress.stage = "receipt"
        progress.consumed = verify_receipt(run.state_dir, run.message_ids)
        progress.stage = "observation"
        progress.observation = observe(run.state_dir, scenario, run.deadline)
        return Result(
            run.run_id,
            run.queue_url,
            run.message_ids,
            progress.consumed,
            progress.observation,
        )
