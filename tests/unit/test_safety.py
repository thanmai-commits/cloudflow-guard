from contextlib import closing
from unittest.mock import Mock, patch

import pytest
from botocore.awsrequest import AWSResponse
from botocore.exceptions import ClientError

from cloudflow_guard import doctor
from cloudflow_guard.safety import (
    ENDPOINT,
    QUEUE_BASE,
    UnsafeDestination,
    local_client,
    validate_endpoint,
    validate_queue_url,
)


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "localhost",
        "http://localhost:4566",
        "https://sqs.us-east-1.amazonaws.com",
        "http://8.8.8.8:4566",
        "http://user:secret@127.0.0.1:4566",
        "http://127.0.0.1:4566@evil.example",
        "http://127.0.0.1.example:4566",
        "http://localhost.example:4566",
        "http://127.1:4566",
        "http://[::1]:4566",
        "https://127.0.0.1:4566",
        "ftp://127.0.0.1:4566",
        "http://127.0.0.1:80",
        ENDPOINT + "/",
        ENDPOINT + "?",
        ENDPOINT + "#x",
        ENDPOINT + "\n",
    ],
)
def test_reject_before_sdk(bad):
    with (
        patch("cloudflow_guard.safety.Session") as session,
        pytest.raises(UnsafeDestination),
    ):
        local_client(bad)
    session.assert_not_called()


def test_canonical():
    validate_endpoint(ENDPOINT)
    assert validate_queue_url(QUEUE_BASE + "my_q-1", "my_q-1") == QUEUE_BASE + "my_q-1"


@pytest.mark.parametrize(
    "url",
    [
        "https://sqs.us-east-1.amazonaws.com/000000000000/a",
        ENDPOINT + "/123456789012/a",
        QUEUE_BASE,
        QUEUE_BASE + "a?x",
        QUEUE_BASE + "a#b",
        QUEUE_BASE + "../a",
        QUEUE_BASE + "a%2fb",
        QUEUE_BASE + "a/b",
        QUEUE_BASE + "a" * 81,
    ],
)
def test_bad_queue(url):
    with pytest.raises(UnsafeDestination):
        validate_queue_url(url)


def test_wrong_identity():
    with pytest.raises(UnsafeDestination):
        validate_queue_url(QUEUE_BASE + "other", "mine")


def test_isolated_signed_request(monkeypatch, tmp_path):
    forbidden = tmp_path / "synthetic"
    forbidden.write_text("[invalid")
    for key, value in {
        "AWS_PROFILE": "missing",
        "AWS_CONFIG_FILE": str(forbidden),
        "AWS_SHARED_CREDENTIALS_FILE": str(forbidden),
        "AWS_ACCESS_KEY_ID": "foreign",
        "AWS_SECRET_ACCESS_KEY": "foreign",
        "AWS_SESSION_TOKEN": "foreign",
        "AWS_ENDPOINT_URL_SQS": "https://remote.invalid",
        "AWS_ENDPOINT_URL": "https://remote.invalid",
        "HTTP_PROXY": "http://remote.invalid",
        "AWS_DEFAULT_REGION": "eu-west-1",
        "AWS_EC2_METADATA_DISABLED": "false",
        "AWS_DEFAULTS_MODE": "auto",
    }.items():
        monkeypatch.setenv(key, value)
    with (
        patch(
            "botocore.credentials.CredentialResolver.load_credentials",
            side_effect=AssertionError,
        ),
        patch(
            "botocore.utils.InstanceMetadataFetcher.retrieve_iam_role_credentials",
            side_effect=AssertionError,
        ),
        patch("botocore.configloader.raw_config_parse", return_value={}) as parse,
        patch("botocore.httpsession.URLLib3Session.send") as send,
        closing(local_client()) as client,
    ):
        assert all(call.args[0] == "/dev/null" for call in parse.call_args_list)
        config = client.meta.config
        assert config.proxies == {}
        assert (config.connect_timeout, config.read_timeout) == (2, 3)
        assert config.retries["total_max_attempts"] == 1
        assert client.meta.endpoint_url == ENDPOINT
        raw = Mock()
        raw.stream.return_value = [b"{}"]
        send.return_value = AWSResponse(ENDPOINT + "/", 200, {}, raw)
        client.list_queues()
        request = send.call_args.args[0]
        assert request.url == ENDPOINT + "/"
        assert b"Credential=test/" in request.headers["Authorization"]
        assert b"/us-east-1/sqs/" in request.headers["Authorization"]
        assert "X-Amz-Security-Token" not in request.headers
        creds = client._request_signer._credentials
        assert (creds.access_key, creds.secret_key, creds.token) == (
            "test",
            "test",
            None,
        )


def test_redirect_never_followed():
    with (
        closing(local_client()) as client,
        patch("botocore.httpsession.URLLib3Session.send") as send,
    ):
        raw = Mock()
        raw.stream.return_value = [b"{}"]
        send.return_value = AWSResponse(
            ENDPOINT + "/", 302, {"location": "https://remote.invalid"}, raw
        )
        with pytest.raises(ClientError):
            client.list_queues()
        assert send.call_count == 1


def test_final_destination_guard():
    def alter(request, **kwargs):
        request.url = "https://remote.invalid/"

    with (
        closing(local_client()) as client,
        patch("botocore.httpsession.URLLib3Session.send") as send,
    ):
        client.meta.events.register_first("before-send.sqs.ListQueues", alter)
        with pytest.raises(UnsafeDestination):
            client.list_queues()
        send.assert_not_called()


def test_unsafe_doctor(monkeypatch):
    monkeypatch.setattr(doctor, "ENDPOINT", "https://remote.invalid")
    monkeypatch.setattr(doctor, "docker_check", Mock(return_value=(True, "ok")))
    with (
        patch.object(doctor, "local_client") as factory,
        patch.object(doctor, "floci_check") as health,
    ):
        assert not doctor.diagnostics()["Endpoint safety"][0]
        factory.assert_not_called()
        health.assert_not_called()


@pytest.mark.parametrize(
    "result,ok",
    [
        ({}, True),
        ({"QueueUrls": ["https://remote.invalid"]}, False),
        (TimeoutError(), False),
    ],
)
def test_doctor_read_only(result, ok):
    with patch.object(doctor, "local_client") as factory:
        client = factory.return_value
        client.list_queues.side_effect = [result]
        assert doctor.sqs_checks()["SQS"][0] is ok
        assert [call[0] for call in client.method_calls] == ["list_queues", "close"]


def test_unrelated_http_success():
    with (
        closing(local_client()) as client,
        patch("botocore.httpsession.URLLib3Session.send") as send,
    ):
        raw = Mock()
        raw.stream.return_value = [b'{"unrelated":true}']
        send.return_value = AWSResponse(ENDPOINT + "/", 200, {}, raw)
        with pytest.raises(ValueError):
            client.list_queues()


def test_sdk_setup_failure():
    with patch.object(doctor, "local_client", side_effect=ValueError):
        checks = doctor.sqs_checks()
    assert not checks["Credential isolation"][0]
    assert not checks["SQS"][0]


def test_inherited_sdk_monitor_cannot_publish_udp(monkeypatch):
    monkeypatch.setenv("AWS_CSM_ENABLED", "true")
    monkeypatch.setenv("AWS_CSM_HOST", "monitor.invalid")
    with (
        patch("botocore.session.socket.socket") as socket,
        patch("botocore.httpsession.URLLib3Session.send") as send,
        closing(local_client()) as client,
    ):
        raw = Mock()
        raw.stream.return_value = [b"{}"]
        send.return_value = AWSResponse(ENDPOINT + "/", 200, {}, raw)
        client.list_queues()
        socket.return_value.sendto.assert_not_called()
