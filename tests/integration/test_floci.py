"""These tests require the real, dedicated Floci service."""

from contextlib import closing
from time import monotonic, sleep

import pytest

from cloudflow_guard.adapters.sqs import list_queues, owned_queue
from cloudflow_guard.doctor import floci_check
from cloudflow_guard.safety import local_client, validate_queue_url

pytestmark = pytest.mark.integration


@pytest.fixture
def sqs():
    assert floci_check()[0], "Start Floci with docker compose up -d --wait"
    with closing(local_client()) as client:
        yield client


def assert_deleted(sqs, url):
    deadline = monotonic() + 5
    while monotonic() < deadline:
        if url not in list_queues(sqs):
            try:
                sqs.get_queue_url(QueueName=url.rsplit("/", 1)[1])
            except sqs.exceptions.QueueDoesNotExist:
                print("Confirmed deleted", url)
                return
        sleep(0.1)
    pytest.fail(f"Queue still present: {url}")


def test_lifecycle(sqs):
    with owned_queue(sqs) as url:
        print("Created", url)
        assert validate_queue_url(url) in list_queues(sqs)
    assert_deleted(sqs, url)


def test_failed_body_preserves_other_queue(sqs):
    with owned_queue(sqs) as other:
        with (
            pytest.raises(AssertionError, match="intentional"),
            owned_queue(sqs) as url,
        ):
            assert url != other
            assert url in list_queues(sqs)
            raise AssertionError("intentional failure")
        assert_deleted(sqs, url)
        assert other in list_queues(sqs)
    assert_deleted(sqs, other)
