"""Run once, retain partial measurements and publish after cleanup."""

from pathlib import Path
from time import monotonic

from .. import engine
from ..config import Scenario
from .files import output_directory, publish
from .model import snapshot
from .render import terminal


def run_and_report(scenario: Scenario, worker: Path, root: Path) -> int:
    progress = engine.Progress()
    with output_directory(root, progress.run_id) as fd:
        started = monotonic()
        error = None
        try:
            engine.execute(scenario, worker=worker, progress=progress)
        except (Exception, KeyboardInterrupt) as exc:  # noqa: BLE001 - redact all diagnostics at the CLI boundary
            error = exc
        report = snapshot(scenario, progress, monotonic() - started, error)
        try:
            publish(fd, report)
        except (Exception, KeyboardInterrupt) as exc:  # noqa: BLE001 - redact all diagnostics at the CLI boundary
            if isinstance(exc, KeyboardInterrupt):
                report.error("interrupted")
            report.error("reporting")
            terminal(report, root / progress.run_id, published=False)
            return 2
    terminal(report, root / progress.run_id, published=True)
    return report.exit_code
