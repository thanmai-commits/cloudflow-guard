"""Read-only local diagnostics, independent of the CLI renderer."""

import json
import platform
import subprocess
from http.client import HTTPConnection, HTTPException
from pathlib import Path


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
        return False, "Docker CLI missing"
    except subprocess.TimeoutExpired:
        return False, "timed out"
    except (OSError, subprocess.CalledProcessError):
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
                return False, "AWS emulator or SQS health unconfirmed"
    except (OSError, HTTPException):
        return False, "cannot reach health endpoint"
    except (ValueError, RecursionError):
        return False, "invalid health response"
    finally:
        connection.close()


def diagnostics() -> dict[str, tuple[bool, str]]:
    desktop = Path.home() / ".docker/run/docker.sock"
    socket = desktop if desktop.is_socket() else Path("/var/run/docker.sock")
    return {
        "Python": (True, platform.python_version()),
        "Docker CLI": docker_check("--version"),
        "Compose plugin": docker_check("compose", "version", "--short"),
        "Local Docker engine": docker_check(
            "--host", f"unix://{socket}", "version", "--format", "{{.Server.Version}}"
        ),
        "Floci 127.0.0.1:4566": floci_check(),
    }
