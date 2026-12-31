# 0010. 0.x releases, and minimum versions that are tested and safe

- Status: Accepted
- Date: 2026-12-27

## Context

There is one developer and two planned applications. Freezing the API early would cost more than it protects. An application may install any dependency version from the declared minimum up, while the lock file only tests the newest.

## Decision

- Semantic Versioning, staying on `0.x` until a second model provider proves the contracts.
- Every dependency declares a minimum. CI installs and imports each extra at its minimums, and runs the tests with all of them at their minimums.
- No minimum may have a known advisory. `make audit` checks every declared one.
- Only `langchain-core` and `langgraph` have upper bounds, at the next major version.
- Raise a minimum when the code needs a newer feature or an advisory appears.

## Consequences

- A new advisory can fail CI without any change here. The weekly run finds it.
- Minimums are recent, so an application pinned to old releases may need to upgrade.
