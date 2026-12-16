"""Run one explicitly selected, trusted foreground Python adapter."""

import json
import os
import selectors
import signal
import subprocess
import sys
from contextlib import suppress
from pathlib import Path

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


def _stop(process: subprocess.Popen) -> None:
    # Signal the whole group, even when the leader exits before its children.
    with suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGTERM)
    with suppress(subprocess.TimeoutExpired):
        process.wait(timeout=0.25)
    with suppress(ProcessLookupError):
        os.killpg(process.pid, signal.SIGKILL)
    process.wait(timeout=1)


def _collect(process: subprocess.Popen, deadline: float) -> bytes:
    """Drain both streams through one pipe, retaining only the last 4 KiB."""
    tail = bytearray()
    with selectors.DefaultSelector() as selector:
        selector.register(process.stdout, selectors.EVENT_READ)
        while selector.select(remaining(deadline)):
            chunk = os.read(process.stdout.fileno(), 16384)
            if not chunk:
                break
            tail.extend(chunk)
            del tail[:-OUTPUT_LIMIT]
        process.wait(timeout=remaining(deadline))
    return bytes(tail)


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
    remaining(deadline)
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
    try:
        tail = _collect(process, deadline)
    except (TimeoutError, subprocess.TimeoutExpired) as exc:
        raise WorkerError("Worker deadline exceeded") from exc
    finally:
        process.stdout.close()
        if process.returncode is None:
            _stop(process)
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
