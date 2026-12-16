"""Bound blocking SQS work on the macOS/Linux CLI main thread."""

import signal
from contextlib import contextmanager
from time import monotonic


def remaining(deadline: float) -> float:
    seconds = deadline - monotonic()
    if seconds <= 0:
        raise TimeoutError("Scenario deadline exceeded")
    return seconds


def _expire(signum, frame):
    raise TimeoutError("SQS operation deadline exceeded")


@contextmanager
def network_budget(deadline: float | None):
    """Limit a group of calls, including time spent inside a single request."""
    if deadline is None:
        yield
        return
    if signal.getitimer(signal.ITIMER_REAL) != (0, 0):
        raise RuntimeError("Cannot replace an active process timer")
    previous = signal.signal(signal.SIGALRM, _expire)
    try:
        signal.setitimer(signal.ITIMER_REAL, remaining(deadline))
        yield
        remaining(deadline)
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
