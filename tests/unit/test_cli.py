import subprocess
from importlib.metadata import version
from unittest.mock import Mock, patch

import pytest
from typer.testing import CliRunner

from cloudflow_guard import doctor
from cloudflow_guard.cli import app

runner = CliRunner()


def test_version():
    result = runner.invoke(app, ["version"])
    assert result.exit_code == 0
    assert result.output.strip() == f"CloudFlow Guard {version('cloudflow-guard')}"


@pytest.mark.parametrize(
    ("engine", "health", "code"),
    [(True, True, 0), (False, True, 2), (True, False, 2)],
)
def test_independent_checks(monkeypatch, engine, health, code):
    def docker(*args):
        return (engine, "engine") if "--host" in args else (True, "installed")

    monkeypatch.setattr(doctor, "docker_check", docker)
    monkeypatch.setattr(doctor, "floci_check", lambda: (health, "health"))
    monkeypatch.setattr(doctor, "sqs_checks", lambda: {"SQS": (True, "stub")})
    result = runner.invoke(app, ["doctor"])
    assert result.exit_code == code
    assert "OK  Docker CLI" in result.output
    assert ("FAIL  Floci" in result.output) == (not health)
    assert ("FAIL  Local Docker engine" in result.output) == (not engine)
    assert ("Local checks passed" in result.output) == (code == 0)


@pytest.mark.parametrize(
    "error",
    [
        FileNotFoundError(),
        subprocess.TimeoutExpired("docker", 3),
        subprocess.CalledProcessError(1, "docker"),
    ],
)
def test_docker_failure(error):
    with patch.object(subprocess, "run", side_effect=error) as run:
        assert not doctor.docker_check("--version")[0]
        assert run.call_args.kwargs["timeout"] == 3


def test_docker_version():
    with patch.object(subprocess, "run", return_value=Mock(stdout="5.8.1\n")):
        assert doctor.docker_check("compose", "version") == (True, "5.8.1")


@pytest.mark.parametrize(
    ("status", "body", "ok"),
    [
        (200, b'{"cloud":"aws","status":"UP","services":{"sqs":"running"}}', True),
        (200, b'{"cloud":"aws","status":"UP","services":{"sqs":"stopped"}}', False),
        (200, b'{"cloud":"azure","status":"UP","services":{"sqs":"running"}}', False),
        (200, b"not json", False),
        (200, b"x" * 65537, False),
        (302, b"", False),
        (503, b"", False),
    ],
)
def test_health_contract(status, body, ok):
    with patch.object(doctor, "HTTPConnection") as http:
        connection = http.return_value
        response = connection.getresponse.return_value
        response.status = status
        response.read.return_value = body
        assert doctor.floci_check()[0] is ok
        http.assert_called_once_with("127.0.0.1", 4566, timeout=2)
        connection.request.assert_called_once_with("GET", "/_floci/health")
        connection.close.assert_called_once()


def test_health_timeout():
    with patch.object(doctor, "HTTPConnection") as http:
        http.return_value.request.side_effect = TimeoutError()
        assert not doctor.floci_check()[0]
        http.return_value.close.assert_called_once()


@pytest.mark.parametrize("command", ["--host", "compose"])
def test_docker_components_unavailable(command):
    with patch.object(
        subprocess, "run", side_effect=subprocess.CalledProcessError(1, "docker")
    ):
        assert not doctor.docker_check(command)[0]


def test_healthy_emulator_but_failed_sqs(monkeypatch):
    monkeypatch.setattr(doctor, "docker_check", Mock(return_value=(True, "ok")))
    monkeypatch.setattr(doctor, "floci_check", Mock(return_value=(True, "healthy")))
    with patch.object(doctor, "local_client") as factory:
        factory.return_value.list_queues.side_effect = TimeoutError
        result = runner.invoke(app, ["doctor"])
    assert result.exit_code == 2
    assert "OK  Floci" in result.output
    assert "FAIL  SQS" in result.output
