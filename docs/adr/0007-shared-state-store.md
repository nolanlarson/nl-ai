# 0007. Firestore for budgets, rate limits, and idempotency

- Status: Accepted
- Date: 2026-12-27

## Context

Cloud Run runs several instances and scales to zero, so counters held in memory are both multiplied and lost. Budgets that reset are not budgets.

## Decision

Define a small `StateStore` contract with an in-memory implementation for tests and local use, and a Firestore adapter for production. Production rejects the in-memory store. Application data does not go through this interface.

## Consequences

- No extra service to run, and a daily free quota covers personal use.
- A single counter document handles about one sustained write per second. Beyond that, shard the counter or move to Redis.
