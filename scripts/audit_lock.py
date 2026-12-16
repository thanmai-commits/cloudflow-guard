"""Check every uv lock pin (including inactive markers) against PyPI release JSON."""

import json
import re
import sys
from http.client import HTTPSConnection
from pathlib import Path

from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.version import Version

LOCK = Path(__file__).resolve().parents[1] / "requirements-dev.lock"


def entries():
    for line in LOCK.read_text().replace("\\\n", " ").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        requirement, *tokens = line.split("--hash=")
        pin = Requirement(requirement)
        (specifier,) = pin.specifier
        hashes = [token.strip() for token in tokens]
        if (
            specifier.operator != "=="
            or not hashes
            or not all(re.fullmatch("sha256:[0-9a-f]{64}", token) for token in hashes)
        ):
            raise ValueError(f"Expected an exact hashed pin for {pin.name}")
        yield pin.name, Version(specifier.version), hashes


def audit():
    failures = 0
    packages = 0
    checked = 0
    for name, version, hashes in entries():
        connection = HTTPSConnection("pypi.org", timeout=15)
        try:
            connection.request("GET", f"/pypi/{name}/{version}/json")
            response = connection.getresponse()
            if response.status != 200:
                raise RuntimeError(f"PyPI returned {response.status} for {name}")
            data = json.load(response)
        finally:
            connection.close()
        info = data["info"]
        files = {
            "sha256:" + entry["digests"]["sha256"]
            for entry in data["urls"]
            if not entry["yanked"]
        }
        missing = len(set(hashes) - files)
        advisories = [
            v["id"] for v in data["vulnerabilities"] if not v.get("withdrawn")
        ]
        supported = SpecifierSet(info["requires_python"] or "")
        excluded = [f"3.{m}" for m in range(12, 16) if f"3.{m}" not in supported]
        licenses = (
            info.get("license_expression")
            or [
                c.split(" :: ")[-1]
                for c in info["classifiers"]
                if c.startswith("License ::")
            ]
            or (info.get("license") or "review manually").splitlines()[0][:80]
        )
        print(name, version, licenses)
        if missing or advisories or excluded:
            failures += 1
            print(f"Review {name}: {missing=}, {advisories=}, {excluded=}")
        packages += 1
        checked += len(hashes)
    print(f"{packages} pins, {checked} hashes, {failures} pins flagged")
    return int(failures > 0 or not packages)


if __name__ == "__main__":
    sys.exit(audit())
