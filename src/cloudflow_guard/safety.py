"""Closed destination policy for the dedicated Floci instance."""

import json
import os
import re

import boto3
from botocore.config import Config
from botocore.loaders import Loader
from botocore.session import Session

ENDPOINT = "http://127.0.0.1:4566"
QUEUE_BASE = ENDPOINT + "/000000000000/"


class UnsafeDestination(ValueError):
    """Never include a rejected URL in diagnostics since it may contain secrets."""


def validate_endpoint(endpoint: str) -> None:
    if endpoint != ENDPOINT:
        raise UnsafeDestination("Only http://127.0.0.1:4566 is permitted")


def validate_queue_url(url: str, name: str | None = None) -> str:
    if not isinstance(url, str) or not url.startswith(QUEUE_BASE):
        raise UnsafeDestination("Unexpected queue origin or account")
    actual = url.removeprefix(QUEUE_BASE)
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", actual) or (
        name is not None and actual != name
    ):
        raise UnsafeDestination("Unexpected standard queue name")
    return url


def _guard_request(request, **kwargs):
    # SQS JSON sends QueueUrl in the body. Check the final HTTP target too.
    if request.url != ENDPOINT + "/":
        raise UnsafeDestination("Refused unexpected SQS destination")


def _check_list_response(response_dict, **kwargs):
    # Botocore can otherwise interpret an unrelated HTTP 200 as an empty list.
    if response_dict["status_code"] == 200:
        data = json.loads(response_dict["body"])
        if (
            not isinstance(data, dict)
            or data.keys() - {"QueueUrls", "NextToken"}
            or not isinstance(data.get("QueueUrls", []), list)
        ):
            raise ValueError("Invalid SQS ListQueues response")


def local_client(endpoint: str = ENDPOINT):
    validate_endpoint(endpoint)
    core = Session()
    # Per-session overrides avoid changing os.environ for other threads.
    store = core.get_component("config_store")
    for key, value in {
        "profile": None,
        "config_file": os.devnull,
        "credentials_file": os.devnull,
        "defaults_mode": "standard",
        # SDK metrics otherwise use an independent, environment-directed UDP socket.
        "csm_enabled": False,
        "ca_bundle": None,
    }.items():
        store.set_config_variable(key, value)
    core.register_component(
        "data_loader",
        Loader(
            extra_search_paths=[Loader.BUILTIN_DATA_PATH],
            include_default_search_paths=False,
        ),
    )
    session = boto3.Session(botocore_session=core)
    client = session.client(
        "sqs",
        endpoint_url=endpoint,
        region_name="us-east-1",
        aws_access_key_id="test",
        aws_secret_access_key="test",
        config=Config(
            signature_version="v4",
            proxies={},
            connect_timeout=2,
            read_timeout=3,
            retries={"total_max_attempts": 1, "mode": "standard"},
            ignore_configured_endpoint_urls=True,
        ),
    )
    client.meta.events.register_last("before-send.sqs", _guard_request)
    client.meta.events.register("before-parse.sqs.ListQueues", _check_list_response)
    return client
