"""Fail if a declared minimum version has a known vulnerability.

An application may install any version from the minimum up, and the lock file only ever tests
the newest. So each minimum is looked up in the OSV database (https://osv.dev) by itself.

Usage: audit_minimums.py
"""

import json
import re
import sys
import tomllib
import urllib.request
from collections.abc import Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
OSV_BATCH_URL = "https://api.osv.dev/v1/querybatch"


def declared_minimums(project: dict[str, Any]) -> list[tuple[str, str]]:
    """Every (distribution, minimum version) an application can be given."""
    requirements: list[str] = list(project.get("dependencies", []))
    for extra in project.get("optional-dependencies", {}).values():
        requirements.extend(extra)

    minimums = set()
    for requirement in requirements:
        name = re.match(r"[A-Za-z0-9._-]+", requirement)
        if name is None:
            raise ValueError(f"unreadable requirement: {requirement!r}")
        if name[0] == project["name"]:
            continue  # an extra that includes another of our own extras
        floor = re.search(r">=\s*([^,;\s]+)", requirement)
        if floor is None:
            raise ValueError(f"{requirement!r} declares no minimum version")
        minimums.add((name[0].lower(), floor[1]))
    return sorted(minimums)


def known_advisories(minimums: Sequence[tuple[str, str]]) -> dict[str, list[str]]:
    queries = [
        {"package": {"ecosystem": "PyPI", "name": name}, "version": version}
        for name, version in minimums
    ]
    request = urllib.request.Request(
        OSV_BATCH_URL,
        data=json.dumps({"queries": queries}).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "nl-ai-audit"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 (fixed https URL)
        results = json.load(response)["results"]
    return {
        f"{name} {version}": [advisory["id"] for advisory in result["vulns"]]
        for (name, version), result in zip(minimums, results, strict=True)
        if result.get("vulns")
    }


def main() -> int:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    minimums = declared_minimums(project)
    found = known_advisories(minimums)
    for dependency, advisories in found.items():
        print(f"FAIL  minimum {dependency} is affected by {', '.join(advisories)}")
    if not found:
        print(f"ok    no known advisories for {len(minimums)} declared minimum versions")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
