from unittest.mock import Mock

import pytest

from cloudflow_guard.adapters.sqs import OwnershipError, owned_queue
from cloudflow_guard.safety import QUEUE_BASE, UnsafeDestination


class Missing(Exception):
    pass


@pytest.fixture
def client():
    sqs = Mock()
    sqs.exceptions.QueueDoesNotExist = Missing

    def mark_deleted(**kwargs):
        sqs.get_queue_url.side_effect = Missing
        return sqs.delete_queue.return_value

    sqs.delete_queue.return_value = {"ResponseMetadata": {"HTTPStatusCode": 200}}
    sqs.delete_queue.side_effect = mark_deleted

    def create(QueueName, tags):
        url = QUEUE_BASE + QueueName
        sqs.get_queue_url.side_effect = None
        sqs.get_queue_url.return_value = {"QueueUrl": url}
        sqs.list_queue_tags.return_value = {"Tags": tags}
        return {"QueueUrl": url}

    sqs.get_queue_url.side_effect = Missing
    sqs.create_queue.side_effect = create
    return sqs


def test_existing_queue(client):
    client.get_queue_url.side_effect = lambda QueueName: {
        "QueueUrl": QUEUE_BASE + QueueName
    }
    with pytest.raises(OwnershipError), owned_queue(client):
        pytest.fail("collision")
    client.create_queue.assert_not_called()
    client.delete_queue.assert_not_called()


def test_uncertain_absence(client):
    client.get_queue_url.side_effect = TimeoutError
    with pytest.raises(TimeoutError), owned_queue(client):
        pytest.fail("lookup failed")
    client.create_queue.assert_not_called()


def test_hostile_creation_response(client):
    client.create_queue.side_effect = None
    client.create_queue.return_value = {"QueueUrl": "https://remote.invalid"}
    with pytest.raises(UnsafeDestination), owned_queue(client):
        pytest.fail("unsafe")
    client.list_queue_tags.assert_not_called()
    client.delete_queue.assert_not_called()


def test_missing_tag(client):
    client.list_queue_tags.side_effect = lambda **kwargs: {}
    with pytest.raises(OwnershipError), owned_queue(client):
        pytest.fail("unowned")
    client.delete_queue.assert_not_called()


def test_changed_tag(client):
    with pytest.raises(OwnershipError), owned_queue(client):
        client.list_queue_tags.return_value = {"Tags": {"cloudflow-run": "other"}}
    client.delete_queue.assert_not_called()


def test_cleanup_on_failure(client):
    with pytest.raises(RuntimeError, match="body"), owned_queue(client) as url:
        raise RuntimeError("body")
    client.delete_queue.assert_called_once_with(QueueUrl=url)


def test_cleanup_failure_propagates(client):
    client.delete_queue.side_effect = TimeoutError
    with pytest.raises(TimeoutError), owned_queue(client):
        pass


def test_lookup_mismatch_only_deletes_verified_url(client):
    client.get_queue_url.side_effect = [Missing, {"QueueUrl": QUEUE_BASE + "another"}]

    def create(QueueName, tags):
        client.list_queue_tags.return_value = {"Tags": tags}
        return {"QueueUrl": QUEUE_BASE + QueueName}

    client.create_queue.side_effect = create
    with pytest.raises(UnsafeDestination), owned_queue(client):
        pytest.fail("wrong lookup")
    name = client.create_queue.call_args.kwargs["QueueName"]
    client.delete_queue.assert_called_once_with(QueueUrl=QUEUE_BASE + name)
