import sqlite3
from contextlib import closing
from pathlib import Path
from time import monotonic
from unittest.mock import patch

import pytest

from cloudflow_guard.assertions.sqlite import ObservationError, observe
from cloudflow_guard.config import load_scenario
from cloudflow_guard.worker import WorkerError

SCENARIO = load_scenario(Path("scenarios/duplicate-order.yaml"))
ORDER = SCENARIO.payload.order_id
AMOUNT = SCENARIO.payload.amount_cents


def ledger(directory, rows):
    path = directory / "payments.sqlite3"
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE payments(order_id TEXT, amount_cents INTEGER)")
        db.executemany("INSERT INTO payments VALUES (?,?)", rows)
    return path


def read(directory):
    return observe(directory, SCENARIO, monotonic() + 3)


def test_read_only_escaped_uri(tmp_path):
    directory = tmp_path / "a#1?mode=rw"
    directory.mkdir()
    path = ledger(directory, [(ORDER, AMOUNT)])
    original = sqlite3.connect

    def verify(database, **kwargs):
        assert database == path.as_uri() + "?mode=ro" and kwargs["uri"]
        db = original(database, **kwargs)
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            db.execute("DELETE FROM payments")
        return db

    with patch("sqlite3.connect", side_effect=verify):
        assert not read(directory).failures


def test_missing_and_symlink(tmp_path):
    with pytest.raises(WorkerError):
        read(tmp_path)
    path = tmp_path / "payments.sqlite3"
    assert not path.exists()
    path.symlink_to(tmp_path / "missing")
    with pytest.raises(WorkerError):
        read(tmp_path)


@pytest.mark.parametrize(
    "sql",
    [
        "CREATE TABLE unrelated(x)",
        "CREATE TABLE payments(order_id TEXT)",
        "CREATE VIEW payments AS SELECT 'x' order_id, 1 amount_cents",
    ],
)
def test_wrong_schema(tmp_path, sql):
    with closing(sqlite3.connect(tmp_path / "payments.sqlite3")) as db:
        db.execute(sql)
    with pytest.raises(ObservationError):
        read(tmp_path)


def test_corrupt(tmp_path):
    (tmp_path / "payments.sqlite3").write_bytes(b"not a database")
    with pytest.raises(ObservationError):
        read(tmp_path)


def test_locked_and_unsettled(tmp_path):
    path = ledger(tmp_path, [])
    with closing(sqlite3.connect(path)) as db:
        db.execute("BEGIN EXCLUSIVE")
        with pytest.raises(ObservationError):
            read(tmp_path)
    (tmp_path / "payments.sqlite3-wal").touch()
    with pytest.raises(ObservationError):
        read(tmp_path)


@pytest.mark.parametrize(
    "row", [(b"bytes", 1), (ORDER, None), (ORDER, 1.5), (ORDER, "invalid")]
)
def test_storage_types(tmp_path, row):
    ledger(tmp_path, [row])
    with pytest.raises(ObservationError):
        read(tmp_path)


@pytest.mark.parametrize(
    "rows", [[], [("wrong", AMOUNT)], [(ORDER, AMOUNT + 1)], [(ORDER, AMOUNT)] * 2]
)
def test_business_mismatch(tmp_path, rows):
    ledger(tmp_path, rows)
    result = read(tmp_path)
    assert result.failures
    assert result.payment_count == len(rows)
    assert result.total_cents == sum(amount for _, amount in rows)


def test_lower_bound(tmp_path):
    ledger(tmp_path, [(ORDER, AMOUNT)] * 30)
    result = read(tmp_path)
    assert result.failures and result.payment_count == 11 and result.total_cents is None


def test_wal_rejected_without_creating_sidecars(tmp_path):
    path = ledger(tmp_path, [])
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",)
    with pytest.raises(ObservationError):
        read(tmp_path)
    assert list(tmp_path.iterdir()) == [path]


def test_symlinked_directory(tmp_path):
    ledger(tmp_path, [])
    link = tmp_path / "link"
    link.symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(WorkerError):
        read(link)
