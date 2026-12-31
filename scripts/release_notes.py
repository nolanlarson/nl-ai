"""Check that a tag can be released, and print that version's changelog entry.

Usage: release_notes.py vX.Y.Z

Uses only the standard library, so it runs before anything is installed.
"""

import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ReleaseError(Exception):
    """The repository is not ready to release this tag."""


def release_notes(tag: str, *, version: str, changelog: str) -> str:
    if tag != f"v{version}":
        raise ReleaseError(f"tag {tag!r} does not match version {version!r} in pyproject.toml")
    entry = re.search(
        # From this version's heading to the next heading, the link list, or the end.
        rf"^## \[{re.escape(version)}\][^\n]*$(.*?)(?=^## |^\[[^\]]+\]: |\Z)",
        changelog,
        flags=re.MULTILINE | re.DOTALL,
    )
    if entry is None or not entry.group(1).strip():
        raise ReleaseError(f"CHANGELOG.md has no entry for {version}")
    return entry.group(1).strip() + "\n"


def project_version(root: Path = ROOT) -> str:
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    version: str = project["version"]
    return version


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print("usage: release_notes.py vX.Y.Z", file=sys.stderr)
        return 2
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    try:
        notes = release_notes(argv[0], version=project_version(), changelog=changelog)
    except ReleaseError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    sys.stdout.write(notes)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
