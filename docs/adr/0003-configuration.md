# 0003. Typed settings from a file per environment

- Status: Accepted
- Date: 2026-12-27

## Context

Settings must be reviewable, typed, and safe to get wrong. Model aliases are structured and named by applications, which does not fit environment variable names. `pydantic-settings` silently ignores a misspelled environment variable, even with `extra="forbid"`.

## Decision

Use `pydantic-settings`. Each environment has a YAML file, and environment variables override single values. The library rejects unknown `NL_AI_*` variables itself and fails in production. `NL_AI_ENVIRONMENT` is required and has no default.

## Consequences

- Configuration changes are visible in code review.
- A typo stops a production start instead of being silently ignored.
- The unknown-variable check is our own code and needs its own tests.
