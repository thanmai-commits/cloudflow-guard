"""Read-only local diagnostics, independent of the CLI renderer."""

import json
import platform
import subprocess
import sys
from contextlib import closing
from http.client import HTTPConnection, HTTPException
from pathlib import Path

from botocore.exceptions import BotoCoreError, ClientError

from .adapters.sqs import list_queues
from .safety import ENDPOINT, UnsafeDestination, local_client, validate_endpoint


def docker_check(*args: str) -> tuple[bool, str]:
    try:
        result = subprocess.run(
            ["docker", *args],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=3,
            stdin=subprocess.DEVNULL,
            check=True,
        )
    except FileNotFoundError:
        return False, "Docker CLI missing, install Docker Desktop or check PATH"
    except subprocess.TimeoutExpired:
        return False, "timed out"
    except (OSError, subprocess.CalledProcessError):
        if "--host" in args:
            return False, "start Docker Desktop or check local socket permissions"
        if "compose" in args:
            return False, "check Docker Compose plugin installation"
        return False, "unavailable or access denied"
    return bool(result.stdout.strip()), result.stdout.strip() or "no version returned"


def floci_check() -> tuple[bool, str]:
    """Probe only the fixed loopback address, without proxies or redirects."""
    connection = HTTPConnection("127.0.0.1", 4566, timeout=2)
    try:
        connection.request("GET", "/_floci/health")
        response = connection.getresponse()
        if response.status != 200:
            return False, f"HTTP {response.status}"
        body = response.read(65537)
        if len(body) > 65536:
            return False, "oversized health response"
        match json.loads(body):
            case {"cloud": "aws", "status": "UP", "services": {"sqs": "running"}}:
                return True, "health endpoint reports SQS running"
            case _:
                return False, "check AWS emulator and SQS service status"
    except (OSError, HTTPException):
        return False, "cannot reach Floci, run docker compose up -d --wait"
    except (ValueError, RecursionError):
        return False, "invalid health response"
    finally:
        connection.close()


def diagnostics() -> dict[str, tuple[bool, str]]:
    desktop = Path.home() / ".docker/run/docker.sock"
    socket = desktop if desktop.is_socket() else Path("/var/run/docker.sock")
    checks = {
        "Python": (True, f"{platform.python_version()} {sys.executable}"),
        "Docker CLI": docker_check("--version"),
        "Compose plugin": docker_check("compose", "version", "--short"),
        "Local Docker engine": docker_check(
            "--host", f"unix://{socket}", "version", "--format", "{{.Server.Version}}"
        ),
    }
    try:
        validate_endpoint(ENDPOINT)
    except UnsafeDestination as exc:
        checks["Endpoint safety"] = False, str(exc)
        return checks
    checks["Endpoint safety"] = True, ENDPOINT
    checks["Floci 127.0.0.1:4566"] = floci_check()
    checks.update(sqs_checks())
    return checks


def sqs_checks() -> dict[str, tuple[bool, str]]:
    try:
        client = local_client(ENDPOINT)
    except (BotoCoreError, ClientError, ValueError, OSError):
        return {
            "Credential isolation": (False, "check local SDK configuration"),
            "SQS": (False, "client unavailable"),
        }
    checks = {
        "Credential isolation": (True, "explicit dummy keys, isolated SDK session")
    }
    try:
        with closing(client):
            list_queues(client)
    except UnsafeDestination:
        checks["SQS"] = False, "unexpected URL, verify FLOCI_BASE_URL and account"
    except (BotoCoreError, ClientError, OSError, ValueError):
        checks["SQS"] = False, "ListQueues failed, check docker compose logs floci"
    else:
        checks["SQS"] = True, "ListQueues succeeded"
    return checks
