# 0002. Use LangChain types instead of wrapping them

- Status: Accepted
- Date: 2026-12-27

## Context

An earlier draft of the plan defined its own model, tool, and workflow interfaces. LangChain and LangGraph already provide provider-neutral ones, and applications will use their ecosystems.

## Decision

The `llm` layer accepts and returns LangChain and LangGraph types. `nl-ai` adds only what they leave to each application: alias routing, deadlines, retries, budgets, error normalization, and model-call records. The base package does not import LangChain.

## Consequences

- No adapter layer to maintain, and nothing for applications to translate.
- A LangChain major release is a major release of `nl-ai`, so `langchain-core` and `langgraph` are capped at the current major version.
- Replacing LangChain would change the public API. Applications limit the reach of that by keeping LangChain types inside their `workflows/` package.
