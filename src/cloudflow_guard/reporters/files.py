"""Descriptor-relative output in an exclusive per-run directory."""

import os
from contextlib import contextmanager, suppress
from pathlib import Path
from uuid import uuid4

from .model import Report
from .render import json_report, junit_report

DIRECTORY = os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY


@contextmanager
def output_directory(root: Path, run_id: str):
    """Reject traversal and symlinks at every level, including existing parents."""
    if ".." in root.parts or not run_id.isalnum() or root.anchor == "//":
        raise ValueError("Unsafe report path")
    fd = os.open(root.anchor or ".", DIRECTORY)
    try:
        components = root.parts[1:] if root.anchor else root.parts
        for part in components:
            with suppress(FileExistsError):
                os.mkdir(part, mode=0o700, dir_fd=fd)
            child = os.open(part, DIRECTORY, dir_fd=fd)
            os.close(fd)
            fd = child
        os.mkdir(run_id, mode=0o700, dir_fd=fd)
        child = os.open(run_id, DIRECTORY, dir_fd=fd)
        os.close(fd)
        fd = child
        yield fd
    finally:
        os.close(fd)


def _remove_owned(fd: int, name: str, identity: os.stat_result) -> None:
    if os.path.samestat(identity, os.stat(name, dir_fd=fd, follow_symlinks=False)):
        os.unlink(name, dir_fd=fd)


def publish(fd: int, report: Report) -> None:
    """Stage both payloads. Link each without replacement. Roll back our links on error."""
    staged = {}
    try:
        for name, encode in (("junit.xml", junit_report), ("report.json", json_report)):
            data = encode(report)
            temp = f".cloudflow-{uuid4().hex}.tmp"
            file_fd = os.open(
                temp,
                os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW,
                0o600,
                dir_fd=fd,
            )
            with os.fdopen(file_fd, "wb") as stream:
                staged[name] = (temp, os.fstat(file_fd))
                stream.write(data)
                stream.flush()
                os.fsync(file_fd)
        for name, (temp, identity) in staged.items():
            if not os.path.samestat(
                identity, os.stat(temp, dir_fd=fd, follow_symlinks=False)
            ):
                raise OSError("Staged file changed")
            os.link(temp, name, src_dir_fd=fd, dst_dir_fd=fd, follow_symlinks=False)
            _remove_owned(fd, temp, identity)
    except BaseException:
        for name, (temp, identity) in staged.items():
            for path in (name, temp):
                with suppress(OSError):
                    _remove_owned(fd, path, identity)
        raise
