# nl-ai

A provider-neutral Python foundation for building AI applications.

**Status:** Phase 0. The package installs and is tested, but has no runtime features yet. See the [library plan](plans/nl-ai-library-plan.md) for what comes next.

## Install

Applications install a tagged release from GitHub. Put the URL in the dependency itself:

```toml
[project]
dependencies = ["nl-ai[gemini,web] @ git+https://github.com/nolanlarson/nl-ai@v0.0.1"]
```

Never depend on a bare `nl-ai`. This project is not on PyPI, so a package published there under that name would be someone else's.

- With `uv add`, pass `--raw`. Without it, uv moves the URL into a uv-only setting and leaves a bare `nl-ai`.
- uv's build backend accepts this dependency as it is. If your application is built with hatchling, also set `allow-direct-references = true` under `[tool.hatch.metadata]`.

| Extra | Adds |
|---|---|
| (none) | Core dependencies only |
| `llm` | LangChain core and LangGraph |
| `gemini` | `llm` and the LangChain Gemini integration |
| `web` | FastAPI |
| `observability` | structlog and the OpenTelemetry SDK |
| `security` | Token verification libraries |
| `google-cloud` | Firestore client |

Python 3.12 to 3.15 is supported.

## Develop

You need [uv](https://docs.astral.sh/uv/) 0.13 or later. It downloads the Python versions it needs.

| Command | What it does |
|---|---|
| `make setup` | Create `.venv` with every extra |
| `make format` | Format the code and apply safe fixes |
| `make test` | Run the tests |
| `make check` | Run everything CI runs |

Run `make` to list every command.

## Release

1. Set the version: `uv version X.Y.Z`.
2. Add a `## [X.Y.Z] - date` entry to [CHANGELOG.md](CHANGELOG.md).
3. Merge to `main` through a pull request.
4. Tag it: `git switch main && git pull && git tag -a vX.Y.Z -m vX.Y.Z && git push origin vX.Y.Z`.

The release workflow checks the tag, runs CI, installs the tag from GitHub as an application would, and publishes a GitHub release. Fix a bad release with a new version. Never move a tag.

## Decisions

Why things are the way they are: [docs/adr](docs/adr/README.md).
