"""Observe a closed ledger independently of worker status and receipt claims."""

import os
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path
from time import monotonic

from ..config import Scenario
from ..deadline import remaining
from ..worker import state_file


class ObservationError(RuntimeError):
    pass


@dataclass(frozen=True)
class Observation:
    payment_count: int
    total_cents: int | None
    failures: tuple[str, ...]
    order_matches: bool | None = None
    amount_matches: bool | None = None


def _read_rows(path: Path, deadline: float) -> list[tuple[str, int]]:
    for suffix in ("-wal", "-shm", "-journal"):
        if os.path.lexists(str(path) + suffix):
            raise ObservationError("Expected one closed database without sidecars")
    # WAL readers may create sidecars even with mode=ro. SQLite header
    # bytes 18 and 19 must both indicate the rollback journal format.
    with path.open("rb") as stream:
        if stream.read(20)[18:20] != bytes((1, 1)):
            raise ObservationError("Expected a valid rollback-journal SQLite database")
    uri = path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=0)) as db:
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 65536)
        db.set_progress_handler(lambda: monotonic() >= deadline, 100)
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        if db.execute("PRAGMA quick_check(1)").fetchone() != ("ok",):
            raise ObservationError("SQLite integrity check failed")
        table = db.execute(
            "SELECT type FROM pragma_table_list WHERE schema='main' AND name='payments' LIMIT 1"
        ).fetchone()
        if table != ("table",):
            raise ObservationError("Expected an ordinary payments table")
        columns = dict(
            db.execute(
                "SELECT name, upper(type) FROM pragma_table_info('payments') WHERE name IN ('order_id','amount_cents')"
            )
        )
        if columns != {"order_id": "TEXT", "amount_cents": "INTEGER"}:
            raise ObservationError(
                "Expected payments(order_id TEXT, amount_cents INTEGER)"
            )
        return db.execute(
            "SELECT order_id, amount_cents FROM payments LIMIT 11"
        ).fetchall()


def observe(directory: Path, scenario: Scenario, deadline: float) -> Observation:
    remaining(deadline)
    path = state_file(directory, "payments.sqlite3")
    try:
        rows = _read_rows(path, min(deadline, monotonic() + 1))
    except sqlite3.Error as exc:
        raise ObservationError("Unreadable or malformed payments database") from exc
    remaining(deadline)
    if any(type(order) is not str or type(amount) is not int for order, amount in rows):
        raise ObservationError("Invalid SQLite payment storage types")
    if len(rows) > 10:
        return Observation(11, None, ("At least 11 payments exceed the count limit",))
    total = sum(amount for _, amount in rows)
    failures = []
    order_matches = all(order == scenario.payload.order_id for order, _ in rows)
    amount_matches = all(amount == scenario.payload.amount_cents for _, amount in rows)
    if not order_matches:
        failures.append("Unexpected order ID")
    if not amount_matches:
        failures.append("Unexpected payment amount")
    if len(rows) != scenario.expect.payment_count:
        failures.append("Payment count differs from expectation")
    if total != scenario.expect.total_cents:
        failures.append("Total cents differ from expectation")
    return Observation(len(rows), total, tuple(failures), order_matches, amount_matches)
