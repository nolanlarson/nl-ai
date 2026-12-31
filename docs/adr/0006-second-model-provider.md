# 0006. Choose the second provider when something needs it

- Status: Accepted
- Date: 2026-12-27

## Context

Provider neutrality is only proven by a second provider, but each one adds an account, a bill, and code to maintain.

## Decision

Do not pick or build a second provider yet. Add one when an application needs something Gemini lacks, or when its outages matter. Release `1.0` only after a second provider passes the same conformance suite as Gemini.

## Consequences

- Less to build and maintain now.
- Neutrality stays unproven until then, so releases stay on `0.x`.
