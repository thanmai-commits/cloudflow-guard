from pathlib import Path
from unittest.mock import patch

import pytest
from typer.testing import CliRunner

from cloudflow_guard.cli import app
from cloudflow_guard.config import MAX_BYTES, ScenarioError, load_scenario

EXAMPLE = Path("scenarios/duplicate-order.yaml")
TEXT = EXAMPLE.read_text()


def test_validation_offline():
    with patch("socket.socket.connect", side_effect=AssertionError):
        result = CliRunner().invoke(app, ["validate", str(EXAMPLE)])
    assert result.exit_code == 0
    assert load_scenario(EXAMPLE).name in result.output


@pytest.mark.parametrize(
    "source",
    [
        "",
        "[]",
        "[",
        TEXT + "---\n{}",
        TEXT + "name: wrong\n",
        TEXT + "command: whoami\n",
        TEXT + "endpoint: http://example.com",
        TEXT.replace("payload:", "payload:\n  path: file"),
        TEXT.replace("expect:", "expect:\n  sql: DROP"),
        TEXT.replace("order_id:", "order_id: first\n  order_id:"),
        TEXT.replace("payload:", "payload:\n  <<: {extra: value}"),
        TEXT.replace("duplicate-order", "&ref abc").replace("order-001", "*ref"),
        "!!python/object/apply:os.system ['whoami']",
        TEXT.replace("3\n", "true\n"),
        TEXT.replace("version: 1", "version: true"),
        TEXT.replace("version: 1", "version: 2"),
        TEXT.replace("sqs", "s3"),
        TEXT.replace("copies: 3", "copies: '3'"),
        TEXT.replace("amount_cents: 10000", "amount_cents: 1.0"),
        TEXT.replace("payment_count: 1", "payment_count: false"),
        TEXT.replace("total_cents: 10000", "total_cents: '10000'"),
        TEXT.replace("duplicate-order", "A" * 65),
        TEXT.replace("order-001", "../x"),
        TEXT.replace("order-001", "é"),
        TEXT.replace("payment_count: 1", "payment_count: 0"),
        TEXT.replace("total_cents: 10000", "total_cents: 0"),
        TEXT.replace("timeout_seconds: 15", ""),
        TEXT.replace("timeout_seconds: 15", "timeout_seconds: true"),
    ],
)
def test_bad_document(tmp_path, source):
    path = tmp_path / "case.yaml"
    path.write_text(source)
    with patch("os.system", side_effect=AssertionError):
        result = CliRunner().invoke(app, ["validate", str(path)])
    assert result.exit_code == 2
    assert "Invalid scenario:" in result.output


@pytest.mark.parametrize(
    "key,low,high",
    [
        ("amount_cents", 1, 100_000_000),
        ("copies", 2, 10),
        ("timeout_seconds", 1, 60),
        ("payment_count", 0, 10),
        ("total_cents", 0, 1_000_000_000),
    ],
)
def test_bounds(tmp_path, key, low, high):
    import yaml

    path = tmp_path / "scenario"
    for value in (low - 1, low, high, high + 1):
        doc = yaml.safe_load(TEXT)
        group = next(
            group for group in (doc, doc["payload"], doc["expect"]) if key in group
        )
        group[key] = value
        if group is doc["expect"] and value == 0:
            group.update(payment_count=0, total_cents=0)
        path.write_text(yaml.safe_dump(doc))
        if low <= value <= high:
            load_scenario(path)
        else:
            with pytest.raises(ScenarioError):
                load_scenario(path)


def test_file_limit(tmp_path):
    path = tmp_path / "scenario"
    with pytest.raises(ScenarioError):
        load_scenario(path)
    path.write_bytes(TEXT.encode().ljust(MAX_BYTES))
    load_scenario(path)
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(ScenarioError, match="16 KiB"):
        load_scenario(path)


def test_unknown_key_is_not_echoed_into_ci_logs(tmp_path):
    path = tmp_path / "case.yaml"
    path.write_text(TEXT + "private-input-key: value\n")
    result = CliRunner().invoke(app, ["validate", str(path)])
    assert result.exit_code == 2
    assert "private-input-key" not in result.output
    assert "Extra inputs" in result.output
