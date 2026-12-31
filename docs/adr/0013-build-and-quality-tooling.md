# 0013. uv, hatchling, ruff, mypy, pytest, and Make

- Status: Accepted
- Date: 2026-12-27

## Context

The checks must give the same result on a developer's machine and in CI, and must protect the architecture from the first commit.

## Decision

- `uv` manages environments and the lock file. CI pins the uv minor version.
- `hatchling` builds the package. The version is written in `pyproject.toml`, and a release tag must match it.
- `ruff` lints and formats. `mypy` runs in strict mode. `pytest` treats warnings as errors.
- CI runs Make targets, so `make check` reproduces it.
- A test reads every import and fails if a part of the package imports something its extra does not install.
- `zizmor` scans the workflows. Actions are pinned by commit and updated by Dependabot.

## Consequences

- Few tools, all of them replaceable.
- `uv audit` is still a preview command. The pinned uv version keeps it from changing unnoticed.
- A new subpackage needs a line in the boundary test before CI passes.
