# 0001. Support Python 3.12 to 3.15

- Status: Accepted
- Date: 2026-12-27

## Context

Python 3.10 is past end of life, the current LangChain releases require 3.11, and 3.11 reaches end of life in October 2027. Python 3.15 was released in October 2026, and every dependency ships ready-built packages for it.

## Decision

- `requires-python` is `>=3.12` with no upper bound. An upper bound makes resolvers reject the library for applications that do not set one themselves.
- Develop on 3.12, the oldest supported version (`.python-version`), so newer language features cannot slip in unnoticed.
- CI runs the tests on 3.12 and 3.15, the two ends of the range.

## Consequences

- 3.13 and 3.14 are supported but not tested separately.
- Add each new Python release to CI when the dependencies support it. Drop 3.12 before it reaches end of life in October 2028.
