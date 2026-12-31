# 0008. No secrets interface until something needs one

- Status: Accepted
- Date: 2026-12-27

## Context

Gemini, Firestore, and Cloud Run authenticate with the service's own identity. The first applications have no secrets to store.

## Decision

Do not build `SecretProvider` or a Secret Manager adapter yet. Add both with the first integration that needs an API key.

## Consequences

- Less code, and no secrets to protect.
- The first integration that needs a key must add the interface before it can ship.
