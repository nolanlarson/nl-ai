# nl-ai[*] Library Plan

## Purpose

Build `nl-ai` as a reusable, provider-neutral Python library for creating production-capable AI applications in separate repositories.

It is built by one developer for personal applications on Google Cloud, and shaped so it can grow later without a rewrite. In practice that means neutral contracts now, Google adapters first, and everything else only when something needs it.

This repository contains the library only. The library must stay independent of any one domain. The applications that use it live in their own repositories, with their own plans.

A new application repository should be able to:

- Use LangChain and LangGraph with timeouts, retries, budgets, and telemetry already enforced.
- Change model provider through configuration, without touching domain code.
- Use FastAPI with consistent health, error, authentication, and request behavior.
- Emit structured logs and OpenTelemetry traces.
- Verify identities without hard-coding a vendor.
- Run the same application code locally, in CI, and in production.

## What the library owns

LangChain already provides a provider-neutral chat model, tool, and workflow interface. `nl-ai` does not wrap those in a second set of interfaces. It adds what LangChain leaves to each application:

| Concern | Owner |
|---|---|
| Chat model, message, and tool types | LangChain (`BaseChatModel`, `BaseTool`) |
| Workflow graphs and checkpoint interface | LangGraph |
| Trace and span API | OpenTelemetry |
| Alias routing, deadlines, retries, fallback, budgets, model-call records | `nl-ai` |
| Normalized errors and their HTTP mapping | `nl-ai` |
| Identity and shared-state contracts | `nl-ai` |
| Prompts, domain models, repositories, workflows, prompt evaluations | Application |

An application keeps LangChain types inside its `workflows/` package. Its domain code depends on an interface the application defines, such as an `LLMWorkflow`.

## Principles

1. **Provider-neutral core.** The base package imports no LangChain, web framework, cloud, or model-vendor SDK. Provider SDKs sit behind adapters.
2. **Application-neutral.** No domain models of any kind.
3. **Small installs.** Each provider SDK has its own extra. Using Gemini never installs OpenAI.
4. **Earned abstractions.** A protocol is added only when it has two implementations (one may be a fake) and a real consumer. Only Google adapters are built at first. No universal cloud or database abstraction.
5. **Configuration over conditionals.** Providers are selected by typed settings, not by `if provider == ...` in application code.
6. **One enforcement point.** Every model call passes through one policy layer. No supported API path goes around it.
7. **Fail closed.** Production startup fails on missing, unknown, or unsafe configuration. Local shortcuts are explicit and cannot be enabled in production.
8. **Observable from the first release.** Correlation IDs, traces, and model-call records ship with the first model call.
9. **Testable offline.** Consumers can replace the model, identity, state store, and clock with supplied fakes.

## Packaging

The distribution is `nl-ai` and the import is `nl_ai`. The core contracts are the base install, not an extra, because every other part depends on them.

| Install | Provides | Main dependencies |
|---|---|---|
| `nl-ai` | Settings, errors, protocols, request context, telemetry helpers | `pydantic`, `pydantic-settings[yaml]`, `opentelemetry-api` |
| `nl-ai[llm]` | Alias factory, policy model, budgets | `langchain-core`, `langgraph` |
| `nl-ai[gemini]` | `llm` plus the Gemini adapter | `langchain-google-genai` |
| `nl-ai[web]` | FastAPI application factory | `fastapi` |
| `nl-ai[observability]` | JSON logs, OpenTelemetry SDK and exporter setup | `structlog`, `opentelemetry-sdk` |
| `nl-ai[security]` | OIDC/JWT verification, access and authorization helpers | `pyjwt[crypto]`, `httpx` |
| `nl-ai[google-cloud]` | Firestore state store | `google-cloud-firestore` |

Each later provider gets its own extra. Using a feature without its extra raises a `ConfigurationError` that names the extra to install. `web` accepts any `IdentityVerifier`, so it does not depend on `security`.

### Distribution

Releases are git tags on GitHub. There is no package index to set up, pay for, or sign in to. Applications pin an exact tag, with the URL in the dependency itself:

```toml
dependencies = [
    "nl-ai[gemini,web,observability,security,google-cloud] @ git+https://github.com/nolanlarson/nl-ai@v0.2.0",
]
```

- Never a bare `nl-ai` with a separate `tool.uv.sources` entry. The name is not registered on PyPI, so a tool that ignores uv settings could install a stranger's package.
- Applications built with hatchling also need `allow-direct-references = true`. uv's build backend does not.
- The application's lock file records the exact commit, so a tag that is moved later does not change a locked install (confirmed with `uv` 0.13).
- The repository is public, so applications, CI, and container builds need no credentials. If it becomes private, each application needs a read-only deploy key.
- Container build stages need the `git` program.
- Nothing personal belongs in this repository, including project IDs and email addresses.

### Layout

```text
nl-ai/
├── src/nl_ai/
│   ├── core/
│   │   ├── context.py          # correlation ID, principal, deadline
│   │   ├── errors.py
│   │   ├── protocols.py
│   │   ├── settings.py
│   │   └── telemetry.py        # model-call record, span helpers, redaction
│   ├── llm/
│   │   ├── factory.py          # alias -> policy model
│   │   ├── policy_model.py     # the single enforcement point
│   │   ├── budget.py
│   │   └── providers/          # gemini.py
│   ├── web/                    # app.py, errors.py, health.py, middleware.py, rate_limit.py
│   ├── observability/          # json_logs.py, otel_setup.py, formats.py
│   ├── security/               # oidc.py, firebase.py, access.py
│   ├── google_cloud/           # firestore_state.py
│   └── testing/                # fakes and adapter conformance suites
├── examples/minimal_app/       # domain-free app, run in CI
├── tests/
├── scripts/                    # package, release, and audit checks
├── docs/adr/
├── .github/workflows/
├── Makefile
└── pyproject.toml
```

## Core contracts

The API is async-first. Synchronous model calls raise a clear error rather than running without policy.

```python
class IdentityVerifier(Protocol):
    async def verify(self, token: str) -> Principal: ...

class StateStore(Protocol):
    async def add_within_limit(
        self, key: str, amount: int, *, limit: int, ttl: timedelta
    ) -> CounterResult: ...          # atomic: adds only if the total stays within limit
    async def adjust(self, key: str, delta: int) -> None: ...
    async def put_if_absent(self, key: str, value: bytes, *, ttl: timedelta) -> bool: ...
    async def get(self, key: str) -> bytes | None: ...

class Clock(Protocol):
    def now(self) -> datetime: ...
    def monotonic(self) -> float: ...
```

`StateStore` exists because budgets, rate limits, and idempotency keys must be shared across instances. An in-memory counter resets on every scale-to-zero and is multiplied by every extra Cloud Run instance. It is not a general database interface, and application data does not go through it.

- The in-memory store is for tests and local use. Production always rejects it, because even a single instance loses its counters when it scales to zero.
- The first shared adapter is Firestore, which both planned consumers already use.
- The time window is part of the key. TTL is only for cleanup, because Firestore TTL deletion is delayed.

There is no secrets interface yet. Gemini, Firestore, and Cloud Run all use the service's own Google identity, so the first applications have no secrets to store. `SecretProvider` is added with the first integration that needs an API key.

## LLM layer

### Alias factory

`create_chat_model("fast")` returns a LangChain `BaseChatModel`, so it works in LangGraph nodes and LangChain agents without conversion. The application selects an alias, and configuration maps it to a provider, a pinned model, and a policy.

Each alias declares the capabilities it needs, such as structured output or tools. Startup fails if the model does not support them.

### Gemini adapter

- Calls Gemini through Google Cloud's Agent Platform (formerly Vertex AI), using the service's identity instead of an API key.
- Sets that backend explicitly. `langchain-google-genai` otherwise picks one from whatever environment variables exist. In a test on 4.6.1, a stray `GOOGLE_API_KEY` sent calls to the separate developer API.
- Sets the package's `max_retries` to 1, which means a single attempt.
- Google retires models on a published schedule, after which calls fail. Applications run a scheduled live check so a retired model is noticed before a user finds it.

### Policy model

The returned object wraps the provider's model and applies policy in this order:

1. Check input size and remaining deadline.
2. Reserve budget.
3. Call the provider, with retries.
4. Normalize errors.
5. Settle the budget against actual usage.
6. Emit the model-call record.

Requirements that are easy to get wrong:

- **Bound models stay wrapped.** `bind_tools` and `with_structured_output` must bind the provider's arguments onto the wrapper. If they delegate to the inner model, the result calls the provider directly and skips every policy. A prototype on `langchain-core` 1.9.7 confirmed both the bypass and the fix. The first release uses tool-calling for structured output.
- **Fallback, when added, lives inside the wrapper.** LangChain's `with_fallbacks()` returns a different type that is not a `BaseChatModel`.
- **The conformance suite tests every path:** plain, tools, and structured output, plus streaming when it is added.

### Retries and deadlines

- **`nl-ai` is the only retry owner for model calls.** SDK retries are turned off, and LangGraph retry policies are not used on model nodes. In a mock-transport test with the OpenAI adapter, stacking the SDK default with three attempts each in `nl-ai` and LangGraph sent 27 requests for one call. A single owner sent 3.
- Each alias sets a per-attempt timeout and an overall deadline. Retries and backoff fit inside the deadline, which never exceeds what is left of the HTTP request.
- Only errors marked retryable are retried, with jittered backoff that honors the provider's retry-after value.

Rules for features that arrive in Phase 4:

- Fallback is off unless configured, and is recorded when used. A fallback provider may handle data differently, so the application must cover it in its privacy terms.
- A circuit breaker stops calls to a repeatedly failing provider. Its state is per process.
- After the first streamed chunk reaches the caller, there is no retry or fallback. The stream ends with a typed error.

### Budgets and cost

- Limits apply per request, per user, and per day for the whole service.
- Cost is only known after a call, so the policy model reserves the maximum possible cost first and settles to actual usage afterwards. This stops concurrent requests from overspending together. If usage is unknown after a failure, the reservation stands.
- Amounts are integers in millionths of a dollar.
- Prices are set per alias in configuration. An unknown price is reported as unknown, never as zero, and startup fails if a cost budget depends on it.
- If the state store is unavailable, budgeted calls are refused.
- Setting `llm.enabled` to `false` refuses every model call, so AI can be switched off in a deployed application.

### Workflows and tools

- The library provides helpers to run a LangGraph workflow with context, tracing, and a step limit. The application builds the graph.
- The application supplies the LangGraph checkpointer. Checkpoints contain conversation content and need the same access control, retention, and deletion as other user data.
- Tools declare whether they are idempotent. Tools that are not are never retried automatically.

## Web layer

The FastAPI application factory provides:

- `/health/live` and `/health/ready`
- Standard JSON error responses
- Correlation ID and trace propagation, and structured access logs
- An authentication dependency that takes any `IdentityVerifier`
- Request size limits, request deadline, and CORS policy from typed settings
- Optional per-user rate limiting backed by `StateStore`
- Graceful shutdown hooks

Readiness checks configuration and the state store, and caches the result briefly because the endpoint is public. It never calls a model provider, because that costs money and would take the service down during a provider outage.

The library does not force a database, authentication provider, or frontend framework.

## Observability

The library instruments itself with the OpenTelemetry API, which does nothing until the application configures an SDK. There is no custom telemetry interface.

Every model call produces one record, attached to its span, with:

- Alias, provider, and resolved model
- Prompt name and version
- Attempts and latency
- Input and output tokens, and estimated cost or "unknown"
- Correlation ID and outcome code

Rules:

- Prompts, completions, tool arguments, authorization headers, and secrets are never recorded by default.
- OpenTelemetry's generative AI attribute names are still in Development status, so they are defined in one module.
- Logs are JSON on stdout with timestamp, severity, service, environment, application and library version, correlation ID, trace and span IDs, and error code. A `google` format adds the field names Cloud Logging recognizes. Cloud Run needs no logging SDK.
- LangChain sends traces to LangSmith when `LANGSMITH_TRACING` or `LANGCHAIN_TRACING_V2` is set. Production startup fails if either is on, unless the application explicitly allows external tracing.

## Configuration

Settings are typed, immutable after startup, and built with `pydantic-settings`. Structured settings live in a reviewed file per environment. Environment variables override single values.

```yaml
# config/production.yaml
service_name: my-app
auth:
  provider: firebase
  access: allowlist
state:
  provider: firestore
logging:
  format: google
web:
  request_deadline_seconds: 55
llm:
  enabled: true
  default_alias: fast
  budgets:
    per_user_daily_usd: 0.09
    service_daily_usd: 0.09
  aliases:
    fast:
      provider: gemini
      model: <pinned model id>
      location: <region or global>
      requires: [structured_output]
      attempt_timeout_seconds: 20
      deadline_seconds: 45
      max_attempts: 3
      max_input_tokens: 8000
      max_output_tokens: 1024
      price_per_million_tokens: { input: <usd>, output: <usd> }
```

```text
NL_AI_ENVIRONMENT=production
NL_AI_AUTH__AUDIENCE=<firebase project id>
NL_AI_AUTH__ALLOWED_EMAILS=["you@example.com"]
```

| Setting | Values in the first releases |
|---|---|
| `auth.provider` | `firebase`, `oidc`, and for local use `firebase-emulator` or `fake` |
| `auth.access` | `allowlist` (default) or `open` |
| `state.provider` | `firestore`, and for local use `memory` |
| `logging.format` | `json` or `google` |
| `llm.aliases.<name>.provider` | `gemini`, and for local use `fake` |

Rules:

- Aliases are defined in the file, not in environment variable names. A name such as `daily-summary` does not survive conversion to a variable name.
- `NL_AI_ENVIRONMENT` is required and has no default, so a deployment cannot fall back to local behavior.
- The library checks for unknown `NL_AI_*` variables itself and fails in production. `pydantic-settings` ignores them even with `extra="forbid"` (confirmed on 2.16.4), so a misspelled variable would otherwise pass unnoticed.
- Production rejects every value marked for local use above, and any emulator variable.
- Provider-specific options, such as `location`, are validated by that provider's adapter. Aliases on the `fake` provider need only the provider name.
- `.env` files are local-only.
- Allowed email addresses are personal data. Set them at deployment rather than committing them.

## Error model

Every error carries a stable `code`, a `retryable` flag, and an optional `retry_after`. Vendor messages are logged after redaction and never returned to clients.

| Error | Meaning | Retryable | HTTP |
|---|---|---|---|
| `ConfigurationError` | Invalid setup, normally caught at startup | No | 500 |
| `AuthenticationError` | Missing or invalid identity | No | 401 |
| `AuthorizationError` | Identity lacks permission | No | 403 |
| `InputTooLargeError` | Request or prompt over the limit | No | 413 |
| `QuotaExceededError` | Caller is over their rate limit or budget | No | 429 |
| `ModelCallsDisabledError` | AI is switched off by configuration | No | 503 |
| `ProviderRateLimitError` | The provider is throttling the service | Yes | 503 |
| `ProviderUnavailableError` | Provider failure | Yes | 503 |
| `ProviderTimeoutError` | Attempt or deadline exceeded | Yes | 504 |
| `ProviderRequestError` | Provider rejected the request or credentials | No | 500 |
| `ContentBlockedError` | Provider refused or filtered the content | No | 422 |
| `InvalidProviderResponseError` | Output failed schema validation | No | 502 |

All inherit from `NlAiError`. Caller limits and provider throttling are separate errors because the client should react differently to each. The timeout error avoids the name `TimeoutError`, which would shadow the Python builtin.

## Security requirements

### Identity

- Validate signature, issuer, audience, expiration, and a non-empty subject, with a small clock-skew allowance.
- Accept only configured signing algorithms. Never select one from the token header.
- Cache signing keys and refresh them on an unknown key ID, with a limit on refresh rate.
- Provide a Firebase preset over the generic OIDC verifier.
- The Firebase Auth emulator issues unsigned tokens. Support it with a separate verifier that can only be created when the environment is `local`.
- **Signing in is not permission.** By default, Firebase lets anyone create an account. Access therefore defaults to an allowlist, and `access: open` must be chosen deliberately.
- The allowlist matches email addresses only when the token marks them as verified. Otherwise someone could register an allowed address they do not own.

### Models and tools

- Treat model output, retrieved content, and tool results as untrusted input.
- Tools take the user's identity from the request context, never from model-generated arguments.
- Each workflow has an explicit tool allowlist. Arguments are schema-validated and authorization is checked on every call.
- Every workflow has a maximum number of steps.

### Supply chain and operations

- No long-lived secrets in source control, logs, or telemetry.
- Use workload identity and least-privilege service accounts in CI/CD and at runtime.
- Pin third-party GitHub Actions by commit SHA.
- Run dependency vulnerability checks, static analysis, and type checking in CI.

## Testing strategy

`nl_ai.testing` is a public module. It supplies:

- **A scripted chat model** that supports tools, structured output, and injected failures. LangChain's `GenericFakeChatModel` and `FakeListChatModel` raise `NotImplementedError` for tools and structured output, so they cannot run the planned workflows.
- Fakes for identity, state store, and clock.
- **Conformance suites** for model, identity, and state-store adapters. Every adapter must pass the same suite, including adapters written by applications.

| Level | Covers | Runs |
|---|---|---|
| Unit | Settings, errors, retries, routing, budgets, authorization, redaction | Every PR |
| Packaging | Install the wheel with each extra alone. Confirm the base import loads no optional dependency | Every PR |
| Conformance | All adapters, using mock transports and emulators. Includes request counts under failure | Every PR |
| Integration | `examples/minimal_app` from HTTP to scripted model, with a full trace | Every PR |
| Minimum versions | Each extra installs and imports at its declared minimums, and no minimum has a known advisory | Every PR |
| Boundaries | No part of the package imports something its extra does not install | Every PR |
| Dependency updates | The latest allowed dependency versions, to catch breaking releases and new advisories early | Weekly |
| Live provider | Synthetic prompts on a low-cost model. Reports model, latency, and cost | Manual or scheduled only |

Prompt evaluations belong to the application, because the prompts do. The library records the prompt version and model needed to compare runs.

## Release and compatibility policy

- A release is a `vX.Y.Z` tag on a commit that passed CI. The release workflow installs that tag in a clean environment, tests it, and publishes a GitHub release with its changelog entry.
- Semantic Versioning. Releases stay on `0.x`, where contracts may change between minor versions, until Phase 4. With one developer this costs nothing and keeps mistakes cheap to fix.
- `1.0` freezes the public API. From then on, removals need a deprecation warning in an earlier minor release.
- Public API means names exported from documented modules. Everything else is private.
- LangChain types are part of the public API, so `langchain-core` and `langgraph` are capped at the current major version. Other dependencies get lower bounds and no routine upper caps, which cause resolver conflicts for consumers.
- Every minimum is tested and free of known advisories, because an application is free to install it.
- The lock file makes this repository's CI reproducible. It does not affect consumers, who keep their own.

## Delivery phases

Each phase delivers a working path through the stack, so contracts are tested by use before they are frozen.

### Phase 0: Foundation

Built. The exit criterion is met once the first tag is released from GitHub.

- ADRs for the decisions below
- `pyproject.toml`, lock file, and a Python `.gitignore` (the current one is for Visual Studio)
- CI with format, lint, type, unit, packaging, and dependency checks
- Release workflow for git tags

Exit: a separate throwaway project installs a tagged test release from GitHub, on the lowest and highest supported Python versions, and importing it loads no optional dependency.

### Phase 1: Walking skeleton (`0.1`)

One thin path: HTTP request, authentication, LangGraph workflow, policy model, model, structured response, with logs and a trace.

- Settings, errors, request context, and model-call record
- Alias factory and policy model with deadlines and retries
- Scripted chat model and Gemini adapter
- Application factory, health endpoints, JSON logs, and OIDC verifier tested with local keys
- `examples/minimal_app`

Exit:

- The example answers an authenticated request offline with the scripted model, and with Gemini in an opt-in live test.
- One trace covers the request, workflow, and model call.
- Tests prove that no call path bypasses the policy model, and that a failing provider receives exactly `max_attempts` requests.

### Phase 2: Safe on Google Cloud (`0.2`)

- Firebase sign-in preset, allowlist, and local-only emulator verifier
- `StateStore` with in-memory and Firestore adapters
- Budgets, the AI off switch, rate limiting, and idempotency keys
- Tool allowlists, authorization, and step limits
- `google` log format and production startup checks

Exit:

- Two instances sharing one store cannot jointly exceed a budget under concurrent load.
- A valid sign-in that is not on the allowlist is refused, and so is an allowed address that is not verified.
- Each unsafe production setting has a test proving that startup fails.

### Phase 3: Proven by the first application (`0.3`)

- Fixes and contract changes found while building the template and the first application
- Removal of anything neither of them used
- API reference and upgrade notes

Exit: the first application completes its AI features using only public APIs and no copied library code.

### Phase 4: Scale up on demand (`1.0`)

Build items from [Scaling up later](#scaling-up-later) one at a time, each when its trigger occurs. Release `1.0` when a second model provider passes the same conformance suite as Gemini, because that is the real test of the neutral contracts.

## Build order

Finish one row before starting the next.

| Step | Work | Result | Needed first |
|---|---|---|---|
| 1 | Library Phase 0 | An installable, tested package | Nothing new |
| 2 | Library Phase 1 | `0.1`, the full path running offline | Nothing new. The live Gemini test needs `gcloud` and a Google Cloud project |
| 3 | Template Phase 1 | A starter application that runs locally | Nothing new |
| 4 | Library Phase 2 | `0.2`, safe to put on the internet | Firebase CLI with Java 25 or later, for the Firestore emulator |
| 5 | Template Phases 2 and 3 | A deployed starter with sign-in, data, and live AI | Google Cloud project with billing, and Terraform |
| 6 | First application, Phases 1 and 2 | Core features, then AI features | Nothing new |
| 7 | First application, Phase 3, and Library Phase 3 | An application you can depend on, and `0.3` corrected by real use | Nothing new |
| 8 | Template Phase 4 and Library Phase 4 | Ready for more applications or more people | A second application, or another trigger below |

## Acceptance criteria

| The library is ready when | Proven by | Release |
|---|---|---|
| An application installs only the extras it needs | Packaging tests | `0.1` |
| No model call escapes timeout, retry, or telemetry policy | Conformance suite | `0.1` |
| A request can be traced through FastAPI, LangGraph, tools, and model calls | Integration test | `0.1` |
| Applications can be fully tested offline | Example application CI, with no credentials | `0.1` |
| Spending limits hold across instances | Concurrency test | `0.2` |
| Only allowed people can use a deployed application | Access tests | `0.2` |
| Production fails to start on missing, unknown, or unsafe settings | Startup tests | `0.2` |
| A new application needs no copied library code | Template and first application repositories | `0.3` |
| The model provider can be swapped without changing domain code | Example application on a second provider | `1.0` |

## Scaling up later

| Trigger | Add |
|---|---|
| An integration needs an API key | `SecretProvider` with a Secret Manager adapter |
| Gemini lacks something an application needs, or its outages matter | A second model provider, explicit fallback, and a circuit breaker |
| Responses are too slow to wait for | Streaming, with a server-sent events helper |
| A second developer, or the repository becomes private | Artifact Registry Python repository, version ranges, and a compatibility matrix |
| Other people depend on the library | A license, an SBOM, and a security disclosure process |
| A shared counter is written more than about once a second | Sharded counters or a Redis state store |
| An application needs retrieval | Embeddings |
| Tool-calling output proves unreliable in a real workflow | Native JSON-schema structured output |
| An application deploys to Azure | Azure Key Vault adapter |
| A consumer cannot use async | Synchronous API |

## Explicit non-goals

- A specific application's domain model or prompts
- A replacement for LangChain, LangGraph, or OpenTelemetry interfaces
- A universal database or cloud abstraction
- A choice of frontend framework
- Infrastructure deployment for a specific application
- A permanent INT/TST/PRD environment stack
- Live model calls in pull-request CI

## Decisions

These are accepted. Each is recorded in [docs/adr](../docs/adr/README.md).

| # | Decision | Choice | Reason |
|---|---|---|---|
| 1 | Python versions | 3.12 to 3.15, with CI on the lowest and highest | Python 3.10 is past end of life and 3.11 ends in October 2027. All dependencies install on 3.15, released in October 2026 |
| 2 | LangChain types in the public API | Yes, in the `llm` layer only | A second abstraction adds upkeep without adding neutrality |
| 3 | Configuration | `pydantic-settings`, a file per environment, and our own unknown-variable check | Reviewable settings, and misspelled variables are caught |
| 4 | Logging | `structlog`, with standard-library logs routed through it, in a part named `observability` | One consistent JSON format. A part named `logging` would share a standard-library module's name |
| 5 | First model provider | Gemini through Google Cloud | Same project, identity, and bill as everything else, with no API key to protect |
| 6 | Second model provider | Chosen when needed | OpenAI needs an account and API key. Other vendors' models on Google's Agent Platform would reuse the same identity and bill |
| 7 | Shared state store | Firestore | Both consumers already use it, and it has a daily free quota |
| 8 | Secrets interface | Not until something needs an API key | The first applications have no secrets |
| 9 | Error and model-call schemas | As defined in this plan | |
| 10 | Release policy | `0.x` until a second provider proves the contracts | Freezing early would only slow down a single developer |
| 11 | Distribution | Git tags on GitHub | Nothing to set up or pay for. Version ranges are not needed while one person upgrades each application |
| 12 | License | None for now | Default copyright applies. A license can be added at any time but is hard to take back |
| 13 | Build and quality tooling | `uv`, `hatchling`, `ruff`, `mypy`, `pytest`, and Make | CI runs the same Make targets you do |
