"""Discovery, injection and scoped ownership of disposable standard queues."""

from contextlib import contextmanager
from dataclasses import dataclass
from hashlib import md5
from time import monotonic
from uuid import uuid4

from cloudflow_guard.deadline import network_budget, remaining
from cloudflow_guard.safety import validate_queue_url


class OwnershipError(RuntimeError):
    pass


def list_queues(client) -> list[str]:
    result = client.list_queues()
    return [validate_queue_url(url) for url in result.get("QueueUrls", [])]


def _lookup(client, name):
    response = client.get_queue_url(QueueName=name)
    return validate_queue_url(response["QueueUrl"], name)


def _check_owner(client, url, token):
    tags = client.list_queue_tags(QueueUrl=url).get("Tags", {})
    if tags.get("cloudflow-run") != token:
        raise OwnershipError(f"Ownership unconfirmed for {url}, refusing deletion")


@dataclass
class QueueProgress:
    sent: int | None = None
    cleanup: str = "not_required"


@contextmanager
def owned_queue(
    client, *, deadline: float | None = None, progress: QueueProgress | None = None
):
    """Yield only after proof of ownership. Never accept a deletion target."""
    progress = progress or QueueProgress()
    name = f"cloudflow-{uuid4().hex}"
    token = uuid4().hex
    url = None
    try:
        with network_budget(deadline):
            try:
                _lookup(client, name)
            except client.exceptions.QueueDoesNotExist:
                pass
            else:
                raise OwnershipError(f"Queue already exists: {name}")
            try:
                progress.cleanup = "unknown"
                result = client.create_queue(
                    QueueName=name, tags={"cloudflow-run": token}
                )
                url = validate_queue_url(result["QueueUrl"], name)
            except BaseException as error:
                error.add_note(f"Creation uncertain. Inspect {name} manually.")
                raise
            _check_owner(client, url, token)
            _lookup(client, name)
        yield url
    finally:
        if url is not None:
            progress.cleanup = "failed"
            with network_budget(monotonic() + 5):
                _check_owner(client, url, token)
                result = client.delete_queue(QueueUrl=url)
                if result["ResponseMetadata"]["HTTPStatusCode"] != 200:
                    raise OwnershipError("Unconfirmed queue deletion")
                # Never retry deletion. A replacement could belong to another run.
                try:
                    _lookup(client, name)
                except client.exceptions.QueueDoesNotExist:
                    pass
                else:
                    raise OwnershipError("Queue still present after deletion")
            progress.cleanup = "succeeded"


class InjectionError(RuntimeError):
    pass


def send_copies(
    client,
    url: str,
    body: str,
    copies: int,
    deadline: float,
    *,
    progress: QueueProgress | None = None,
) -> tuple[str, ...]:
    """Send once per copy. A partial or ambiguous result invalidates the run."""
    validate_queue_url(url)
    digest = md5(body.encode(), usedforsecurity=False).hexdigest()
    ids = []
    with network_budget(deadline):
        for _ in range(copies):
            remaining(deadline)
            response = client.send_message(QueueUrl=url, MessageBody=body)
            message_id = response.get("MessageId")
            if (
                not isinstance(message_id, str)
                or not message_id.strip()
                or message_id in ids
                or response.get("MD5OfMessageBody") != digest
                or response.get("ResponseMetadata", {}).get("HTTPStatusCode") != 200
            ):
                raise InjectionError(f"Unconfirmed SQS send for copy {len(ids) + 1}")
            ids.append(message_id)
            if progress is not None:
                progress.sent = len(ids)
    return tuple(ids)
