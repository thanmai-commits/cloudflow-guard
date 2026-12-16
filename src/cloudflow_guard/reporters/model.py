"""One sanitized snapshot for every presentation format."""

from dataclasses import dataclass, field

from ..config import Scenario
from ..engine import Progress
from ..worker import WorkerTimeout

MESSAGES = {
    "worker_path": "Select a readable, regular .py file with --worker.",
    "infrastructure": "Cannot establish the local queue. Check cloudflow doctor.",
    "injection": "SQS did not confirm every input. Check the emulator.",
    "worker": "Worker execution failed. Check the trusted adapter separately.",
    "timeout": "Execution timed out. Check the worker and scenario timeout.",
    "receipt": "Expected consumed.json with every distinct injected ID.",
    "observation": "Check the closed payments.sqlite3 ledger and its schema.",
    "cleanup": "Resource cleanup failed. Inspect the dedicated emulator and local state.",
    "interrupted": "Execution interrupted.",
    "reporting": "Reports incomplete. Discard this run's artifacts and check the destination.",
}


@dataclass(frozen=True)
class Error:
    category: str
    message: str


@dataclass
class Report:
    scenario: str
    run_id: str
    duration_seconds: float
    messages_sent: int | None
    messages_consumed: int | None
    expected: dict[str, int]
    observed: dict[str, int | None]
    assertions: dict[str, str]
    cleanup: str
    execution: str
    errors: list[Error] = field(default_factory=list)
    schema_version: int = 1

    @property
    def status(self) -> str:
        if self.errors or self.cleanup != "succeeded" or self.execution != "complete":
            return "ERROR"
        if "FAIL" in self.assertions.values():
            return "FAIL"
        return "PASS" if all(v == "PASS" for v in self.assertions.values()) else "ERROR"

    @property
    def exit_code(self) -> int:
        return {"PASS": 0, "FAIL": 1, "ERROR": 2}[self.status]

    def error(self, category: str) -> None:
        self.errors.append(Error(category, MESSAGES[category]))


def _outcome(value: bool | None) -> str:
    if value is None:
        return "SKIP"
    return "PASS" if value else "FAIL"


def snapshot(
    scenario: Scenario, progress: Progress, duration: float, error: BaseException | None
) -> Report:
    observed = progress.observation
    count = observed.payment_count if observed else None
    total = observed.total_cents if observed else None
    expected = scenario.expect
    cleanup = "failed" if progress.cleanup_failed else progress.queue.cleanup
    report = Report(
        scenario=scenario.name,
        run_id=progress.run_id,
        duration_seconds=round(duration, 6),
        messages_sent=progress.queue.sent,
        messages_consumed=progress.consumed,
        expected=expected.model_dump(),
        observed={
            "payment_count": count if total is not None else None,
            "payment_count_lower_bound": count if total is None else None,
            "total_cents": total,
        },
        assertions={
            "payment_count": _outcome(
                None if count is None else count == expected.payment_count
            ),
            "total_cents": _outcome(
                None if total is None else total == expected.total_cents
            ),
            "order_id": _outcome(observed.order_matches if observed else None),
            "amount_cents": _outcome(observed.amount_matches if observed else None),
        },
        cleanup=cleanup,
        execution="complete"
        if observed
        else ("not_started" if progress.stage == "worker_path" else "incomplete"),
    )
    if isinstance(error, KeyboardInterrupt):
        report.error("interrupted")
    elif error is not None and cleanup != "failed":
        report.error(
            "timeout"
            if isinstance(error, (TimeoutError, WorkerTimeout))
            else progress.stage
        )
    if cleanup in ("failed", "unknown"):
        report.error("cleanup")
    return report
