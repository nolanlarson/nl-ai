# 0009. One error hierarchy and one model-call record

- Status: Accepted
- Date: 2026-12-27

## Context

Applications should handle failures the same way whichever provider caused them, and costs can only be tracked if every call is recorded alike.

## Decision

Use the [error model](../../plans/nl-ai-library-plan.md#error-model) and the [model-call record](../../plans/nl-ai-library-plan.md#observability) defined in the library plan. Every error has a stable code, a retryable flag, and an optional retry delay. Vendor messages never reach clients.

## Consequences

- Clients can tell their own limits apart from provider throttling.
- Error codes are public API. Renaming one is a breaking change.
