# Loop Run — 2026-08-15 — Stage 6A

## Goal

Add a provider-neutral real-LLM boundary and a reviewed legal-source promotion gate without storing
credentials or automatically ingesting real legal text.

## Changed files

- `src/legal_gateway/llm.py` — environment-backed OpenAI-compatible adapter with bounded JSON calls.
- `src/legal_gateway/runtime.py`, `api.py`, and `mcp_server.py` — explicit provider selection.
- `tests/test_llm_provider.py` — mock transport, typed output, missing configuration, and safe
  provider-error tests.
- `tools/ingest_sources.py` — approval metadata gate for legislation and guidance.
- `tools/validate_source_candidates.py` — official-host and candidate-only metadata check.
- `data/source_candidates/singapore.json` — two official URL candidates, no legal text.
- `SOURCE_REVIEW.md` and `DATA_SOURCES.md` — promotion workflow and boundaries.
- `README.md`, `SECURITY.md`, and `DECISIONS.md` — runtime and security documentation.

## Verification

- Full tests: 24 passed.
- Ruff: passed for `src`, `tests`, and `tools`.
- Deterministic evaluation: 6/6 cases passed.
- Candidate metadata validation: passed.
- Repository security check: passed.
- Provider adapter made no network calls in tests; all calls used `httpx.MockTransport`.
- Lockfile/environment sync: 148 packages resolved.

## Stop condition

The adapter and promotion gate are complete. Do not set provider credentials, approve a real source,
download legal text, or deploy until Ren selects the provider settings and reviews the candidate's
current version, usage, effective dates, and evaluation cases.
