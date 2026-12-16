"""Check release archives and a fresh, runtime-only wheel installation."""

import os
import subprocess
import sys
import tarfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path
from tempfile import TemporaryDirectory

from packaging.requirements import Requirement

ROOT = Path(__file__).resolve().parents[1]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
SCENARIO = "scenarios/duplicate-order.yaml"


def check_metadata(raw: bytes) -> None:
    meta = BytesParser().parsebytes(raw)
    assert meta["Name"] == PROJECT["name"] == "cloudflow-guard"
    assert meta["Version"] == PROJECT["version"]
    assert meta["Requires-Python"] == PROJECT["requires-python"]
    assert meta["License-Expression"] == "Apache-2.0"
    assert meta["License-File"] == "LICENSE"
    assert set(meta.get_all("Project-URL")) == {
        f"{label}, {url}" for label, url in PROJECT["urls"].items()
    }
    deps = [Requirement(line) for line in meta.get_all("Requires-Dist")]
    assert {dep for dep in deps if not dep.marker or dep.marker.evaluate()} == {
        Requirement(line) for line in PROJECT["dependencies"]
    }


def check_archives(directory: Path) -> None:
    (wheel,) = directory.glob("*.whl")
    (sdist,) = directory.glob("*.tar.gz")
    base = f"cloudflow_guard-{PROJECT['version']}"
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
        assert f"{base}.dist-info/licenses/LICENSE" in names
        assert {n for n in names if not n.startswith(f"{base}.dist-info/")} == {
            str(p.relative_to(ROOT / "src"))
            for p in (ROOT / "src/cloudflow_guard").rglob("*.py")
        }
        check_metadata(archive.read(f"{base}.dist-info/METADATA"))
    with tarfile.open(sdist) as archive:
        names = set(archive.getnames())
        assert all(n.startswith(base + "/") or n == base for n in names)
        for name in (
            SCENARIO,
            "compose.yaml",
            "LICENSE",
            "requirements-dev.lock",
            "examples/safe.py",
            "examples/buggy.py",
            "examples/order_worker.py",
        ):
            assert (
                archive.extractfile(f"{base}/{name}").read()
                == (ROOT / name).read_bytes()
            )
        check_metadata(archive.extractfile(f"{base}/PKG-INFO").read())


def check_install(env: Path) -> None:
    python = env.absolute() / "bin/python"
    cli = python.with_name("cloudflow")
    clean = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    with TemporaryDirectory() as work:

        def run(*args):
            return subprocess.check_output(args, text=True, cwd=work, env=clean).strip()

        run(
            python,
            "-I",
            "-c",
            """
import cloudflow_guard, sysconfig
from pathlib import Path
from importlib.metadata import distribution
path = Path(cloudflow_guard.__file__).resolve()
assert path.is_relative_to(Path(sysconfig.get_path("purelib")).resolve())
assert path == distribution("cloudflow-guard").locate_file("cloudflow_guard/__init__.py").resolve()
""",
        )
        print(run(python, "-I", "-m", "pip", "check"))
        assert run(cli, "version") == f"CloudFlow Guard {PROJECT['version']}"
        assert (
            run(cli, "validate", ROOT / SCENARIO)
            == "Valid scenario: duplicate-order (v1)"
        )


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without Python optimization")
    check_archives(Path(sys.argv[1]))
    check_install(Path(sys.argv[2]))
    print(
        "Verified metadata, archives, installed import, dependencies, CLI and offline validation"
    )
