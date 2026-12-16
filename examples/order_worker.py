"""Shared foreground consumer for both payment demonstrations."""

import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from cloudflow_guard.config import Order
from cloudflow_guard.safety import local_client, validate_queue_url


def process(
    client, url: str, db: sqlite3.Connection, count: int, *, unique_orders: bool
) -> list[str]:
    constraint = " UNIQUE" if unique_orders else ""
    db.execute(
        f"CREATE TABLE payments(order_id TEXT NOT NULL{constraint},amount_cents INTEGER NOT NULL)"
    )
    insert = "INSERT INTO payments(order_id,amount_cents) VALUES(?,?)"
    if unique_orders:
        insert += " ON CONFLICT(order_id) DO NOTHING"
    acknowledged = set()
    while len(acknowledged) < count:
        response = client.receive_message(
            QueueUrl=url, MaxNumberOfMessages=1, WaitTimeSeconds=1
        )
        for message in response.get("Messages", []):
            order = Order.model_validate_json(message["Body"])
            with db:
                db.execute(insert, (order.order_id, order.amount_cents))
            # A crash here may cause redelivery. The unique index protects the safe worker.
            result = client.delete_message(
                QueueUrl=url, ReceiptHandle=message["ReceiptHandle"]
            )
            if result["ResponseMetadata"]["HTTPStatusCode"] != 200:
                raise RuntimeError("Unconfirmed acknowledgement")
            acknowledged.add(message["MessageId"])
    return sorted(acknowledged)


def consume(*, unique_orders: bool) -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--queue-url", required=True, type=validate_queue_url)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--state-dir", required=True, type=Path)
    parser.add_argument(
        "--expected-inputs", required=True, type=int, choices=range(2, 11)
    )
    args = parser.parse_args()
    with (
        closing(local_client(args.endpoint)) as client,
        closing(sqlite3.connect(args.state_dir / "payments.sqlite3")) as db,
    ):
        ids = process(
            client,
            args.queue_url,
            db,
            args.expected_inputs,
            unique_orders=unique_orders,
        )
    (args.state_dir / "consumed.json").write_text(json.dumps(ids), encoding="utf-8")
