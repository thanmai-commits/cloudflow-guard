"""Run one explicitly selected, trusted foreground Python adapter."""

import json
import os
import select
import selectors
import signal
import subprocess
import sys
from contextlib import closing, contextmanager
from pathlib import Path
from time import sleep

from .deadline import remaining
from .safety import ENDPOINT, validate_queue_url

OUTPUT_LIMIT = 4096


class WorkerError(RuntimeError):
    pass


def resolve_worker(path: Path) -> Path:
    if (
        path.is_symlink()
        or path.suffix != ".py"
        or not path.is_file()
        or not os.access(path, os.R_OK)
    ):
        raise WorkerError("Select a readable regular Python (.py) file")
    return path.resolve(strict=True)


class WorkerTimeout(WorkerError):
    pass


class WorkerCleanupError(WorkerError):
    pass


def _exited(pid: int) -> bool:
    """Observe without reaping. Keep the group leader PID reserved until _stop."""
    if hasattr(os, "waitid"):
        return bool(os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT))
    # macOS CPython 3.12 lacks waitid. EVFILT_PROC also leaves status waitable.
    event = select.kevent(
        pid,
        filter=select.KQ_FILTER_PROC,
        flags=select.KQ_EV_ADD,
        fflags=select.KQ_NOTE_EXIT,
    )
    with closing(select.kqueue()) as queue:
        try:
            return bool(queue.control([event], 1, 0))
        except ProcessLookupError:
            return True


def _signal_group(pid: int, sig: signal.Signals) -> None:
    try:
        os.killpg(pid, sig)
    except ProcessLookupError:
        pass
    except PermissionError:
        # Darwin reports EPERM for a group containing only an unreaped
        # leader. Our contract excludes descendants changing credentials.
        if sys.platform != "darwin" or not _exited(pid):
            raise


def _stop(process: subprocess.Popen) -> None:
    # No poll/wait until both group signals are finished. Never signal after reap.
    if process.returncode is not None:
        return
    # A foreign waiter violates the foreground contract. Where waitid is
    # available, refuse a stale PID if that waiter has already taken status.
    if hasattr(os, "waitid"):
        _exited(process.pid)
    try:
        _signal_group(process.pid, signal.SIGTERM)
        if not _exited(process.pid):
            sleep(0.25)
    finally:
        try:
            _signal_group(process.pid, signal.SIGKILL)
        finally:
            process.wait(timeout=1)


def _collect(process: subprocess.Popen, deadline: float) -> bytes:
    """Drain output without waiting for descendants holding a pipe open."""
    tail = bytearray()
    with selectors.DefaultSelector() as selector:
        selector.register(process.stdout, selectors.EVENT_READ)
        while True:
            timeout = min(0.05, remaining(deadline))
            if selector.select(timeout):
                chunk = os.read(process.stdout.fileno(), 16384)
                if not chunk:
                    break
                tail.extend(chunk)
                del tail[:-OUTPUT_LIMIT]
                if len(chunk) == 16384:
                    continue
            if _exited(process.pid):
                break
        while not _exited(process.pid):
            sleep(min(0.01, remaining(deadline)))
    return bytes(tail)


@contextmanager
def _defer_interrupt():
    """Do not lose the child handle during spawn or interrupt the bounded reap."""
    interrupted = False

    def remember(signum, frame):
        nonlocal interrupted
        interrupted = True

    previous = signal.signal(signal.SIGINT, remember)
    try:
        yield
    finally:
        signal.signal(signal.SIGINT, previous)
    if interrupted:
        raise KeyboardInterrupt


def run_worker(
    worker: Path, queue_url: str, state_dir: Path, expected_inputs: int, deadline: float
) -> None:
    args = [
        sys.executable,
        str(worker),
        "--queue-url",
        validate_queue_url(queue_url),
        "--endpoint",
        ENDPOINT,
        "--state-dir",
        str(state_dir),
        "--expected-inputs",
        str(expected_inputs),
    ]
    if signal.getsignal(signal.SIGCHLD) != signal.SIG_DFL:
        raise WorkerError("Worker execution requires default child reaping")
    remaining(deadline)
    process = None
    try:
        with _defer_interrupt():
            process = subprocess.Popen(
                args,
                shell=False,
                start_new_session=True,
                cwd=state_dir,
                env={
                    "PATH": os.defpath,
                    "PYTHONNOUSERSITE": "1",
                    "PYTHONDONTWRITEBYTECODE": "1",
                },
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
            )
        tail = _collect(process, deadline)
    except (TimeoutError, subprocess.TimeoutExpired) as exc:
        raise WorkerTimeout("Worker deadline exceeded") from exc
    finally:
        if process is not None:
            with _defer_interrupt():
                try:
                    process.stdout.close()
                finally:
                    try:
                        _stop(process)
                    except (OSError, subprocess.TimeoutExpired) as exc:
                        raise WorkerCleanupError("Worker group cleanup failed") from exc
    if process.returncode:
        raise WorkerError(
            f"Worker exited {process.returncode}: {tail.decode('utf-8', 'replace')!r}"
        )


def state_file(directory: Path, name: str) -> Path:
    """Only fixed direct children of a private, settled state directory."""
    if (
        directory.is_symlink()
        or directory.resolve() != directory.absolute()
        or name not in {"payments.sqlite3", "consumed.json"}
    ):
        raise WorkerError("Unsafe state path")
    path = directory / name
    if path.is_symlink() or not path.is_file() or path.stat().st_nlink != 1:
        raise WorkerError(f"Missing or unsafe {name}")
    return path


def verify_receipt(directory: Path, sent: tuple[str, ...]) -> int:
    path = state_file(directory, "consumed.json")
    try:
        with path.open("rb") as stream:
            data = stream.read(16385)
        if len(data) > 16384:
            raise WorkerError("Oversized consumed.json")
        ids = json.loads(data.decode("utf-8"))
    except (ValueError, RecursionError) as exc:
        raise WorkerError("Invalid consumed.json") from exc
    if (
        not isinstance(ids, list)
        or len(ids) != len(sent)
        or not all(isinstance(mid, str) for mid in ids)
        or len(set(ids)) != len(sent)
        or set(ids) != set(sent)
    ):
        raise WorkerError("Receipt must match every distinct injected message ID")
    return len(ids)
