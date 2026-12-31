# Architecture decision records

Each record states one decision, why it was made, and what it costs. To change a decision, add a new record that supersedes the old one.

| Record | Decision |
|---|---|
| [0001](0001-supported-python-versions.md) | Support Python 3.12 to 3.15 |
| [0002](0002-langchain-types-in-public-api.md) | Use LangChain types instead of wrapping them |
| [0003](0003-configuration.md) | Typed settings from a file per environment |
| [0004](0004-logging-and-observability.md) | structlog for logs, OpenTelemetry for traces |
| [0005](0005-first-model-provider.md) | Gemini through Google Cloud, using the service's identity |
| [0006](0006-second-model-provider.md) | Choose the second provider when something needs it |
| [0007](0007-shared-state-store.md) | Firestore for budgets, rate limits, and idempotency |
| [0008](0008-secrets-interface.md) | No secrets interface until something needs one |
| [0009](0009-error-and-model-call-schemas.md) | One error hierarchy and one model-call record |
| [0010](0010-versioning-and-dependency-bounds.md) | 0.x releases, and minimum versions that are tested and safe |
| [0011](0011-distribution.md) | Distribute as git tags on GitHub |
| [0012](0012-license.md) | No license for now |
| [0013](0013-build-and-quality-tooling.md) | uv, hatchling, ruff, mypy, pytest, and Make |
