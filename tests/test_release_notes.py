"""The release gate. A mistake here would only show up while releasing."""

import pytest

from release_notes import ROOT, ReleaseError, project_version, release_notes

CHANGELOG = """\
# Changelog

## [Unreleased]

## [0.2.0] - 2026-02-01

### Added

- Second.

## [0.1.0] - 2026-01-01

- First.

[0.1.0]: https://example.invalid/v0.1.0
"""


def test_returns_only_that_versions_entry() -> None:
    notes = release_notes("v0.2.0", version="0.2.0", changelog=CHANGELOG)
    assert notes == "### Added\n\n- Second.\n"


def test_last_entry_stops_before_the_link_list() -> None:
    assert release_notes("v0.1.0", version="0.1.0", changelog=CHANGELOG) == "- First.\n"


@pytest.mark.parametrize("tag", ["0.2.0", "v0.1.0", "v0.2.0rc1"])
def test_tag_must_match_the_version(tag: str) -> None:
    with pytest.raises(ReleaseError, match="does not match"):
        release_notes(tag, version="0.2.0", changelog=CHANGELOG)


@pytest.mark.parametrize(
    "changelog",
    [
        "# Changelog\n",
        "## [0.3.0]\n\n## [0.2.0]\n\n- Old.\n",
        "## [0.30]\n\n- A dot must not match any character.\n",
    ],
)
def test_entry_must_exist_and_say_something(changelog: str) -> None:
    with pytest.raises(ReleaseError, match="no entry"):
        release_notes("v0.3.0", version="0.3.0", changelog=changelog)


# Fails in the pull request that bumps the version, not later when the tag is pushed.
def test_current_version_has_a_changelog_entry() -> None:
    version = project_version()
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert release_notes(f"v{version}", version=version, changelog=changelog)
