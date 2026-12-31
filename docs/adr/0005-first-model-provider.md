# 0005. Gemini through Google Cloud, using the service's identity

- Status: Accepted
- Date: 2026-12-27

## Context

The applications run on Google Cloud. Gemini is available through an API key or through Google Cloud's Agent Platform, which authenticates with the service's own identity.

## Decision

Gemini through Agent Platform is the first provider. The adapter selects that backend explicitly, because `langchain-google-genai` otherwise chooses one from whatever environment variables exist.

## Consequences

- No model API key to store, rotate, or leak. One project and one bill.
- Running live calls locally needs `gcloud` sign-in.
- Google retires models on a schedule, so applications check their pinned model weekly.
