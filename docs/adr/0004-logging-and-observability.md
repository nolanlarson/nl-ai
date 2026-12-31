# 0004. structlog for logs, OpenTelemetry for traces

- Status: Accepted
- Date: 2026-12-27

## Context

Logs from the library and its dependencies need one JSON format, and Cloud Run reads JSON from standard output without a logging SDK. A subpackage named `logging` would share its name with a standard library module, which invites confusing imports.

## Decision

- Format logs with `structlog` and route standard library logging through it.
- Instrument with the OpenTelemetry API. Applications configure the SDK.
- The subpackage and extra are named `observability`, not `logging`.

## Consequences

- One log format, and no telemetry interface of our own to maintain.
- OpenTelemetry's generative AI attribute names are still in development, so they are defined in one module.
