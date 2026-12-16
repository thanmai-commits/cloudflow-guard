"""Read-only discovery and scoped ownership of disposable standard queues."""

from contextlib import contextmanager
from uuid import uuid4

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


@contextmanager
def owned_queue(client):
    """Yield only after proof of ownership. Never accept a deletion target."""
    name = f"cloudflow-{uuid4().hex}"
    token = uuid4().hex
    try:
        _lookup(client, name)
    except client.exceptions.QueueDoesNotExist:
        pass
    else:
        raise OwnershipError(f"Queue already exists: {name}")

    try:
        result = client.create_queue(QueueName=name, tags={"cloudflow-run": token})
        url = validate_queue_url(result["QueueUrl"], name)
    except Exception as error:
        error.add_note(f"Creation uncertain. Inspect {name} manually.")
        raise
    try:
        _check_owner(client, url, token)
        yield _lookup(client, name)
    finally:
        _check_owner(client, url, token)
        client.delete_queue(QueueUrl=url)
