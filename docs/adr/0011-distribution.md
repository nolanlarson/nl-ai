# 0011. Distribute as git tags on GitHub

- Status: Accepted
- Date: 2026-12-27

## Context

A package index needs an account, publishing credentials, and, if private, sign-in for every consumer. The repository is public and one person upgrades each application. The name `nl-ai` was not registered on PyPI when this was decided, so anyone could claim it.

## Decision

A release is a `vX.Y.Z` tag. Applications put the URL in the dependency itself, for example `nl-ai[web] @ git+https://github.com/nolanlarson/nl-ai@v0.1.0`, never a bare name with a separate source setting that only one tool reads. The `Private :: Do Not Upload` classifier blocks an accidental upload.

## Consequences

- Nothing to set up or pay for, and installs need no credentials.
- A tool that ignores uv-specific settings still cannot fetch a stranger's package by that name.
- No version ranges: each application names an exact tag. Its lock file records the commit.
- If the repository becomes private, applications need a read-only deploy key, and the release workflow's install check needs a token.
- Move to Artifact Registry when a second developer joins.
