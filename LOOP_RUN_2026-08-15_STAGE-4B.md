# Loop Run — 2026-08-15 — Stage 4B

## Goal

Add a thin FastAPI HTTP boundary that reuses the existing service and remains read-only.

## Changed files

- `HTTP_SERVING_DESIGN.md` — endpoint, API-key, and network-binding boundary.
- `src/legal_gateway/api.py` — FastAPI app, health, review, source routes, and CLI guard.
- `src/legal_gateway/runtime.py` — shared local runtime construction for MCP and HTTP.
- `src/legal_gateway/models.py` — read-only source-details response model.
- `tests/test_http_api.py` — health, authentication, review, source, and 404 checks.

## Verification

- Full tests: 15 passed.
- Ruff: passed for `src`, `tests`, and `tools`.
- `python -m legal_gateway.api --help`: passed.
- Authorized review returned structured JSON with `not_legal_advice: true`.
- Missing API key returned `401`.
- Known source returned metadata and passages; unknown source returned `404`.
- A test first exposed SQLite's cross-thread default under FastAPI. Runtime connections now use
  `check_same_thread=False` for the read-only service, and the regression test preserves that
  boundary.

## Observations

The dependency stack emits two visible non-fatal warnings: Starlette's current `TestClient`
compatibility deprecation and an MCP/Pydantic settings forward-reference warning. They are not
suppressed. A future dependency-maintenance loop should address them deliberately.

## Stop condition

Stage 4B is complete and ready for a checkpoint commit. Durable authentication, rate limiting,
metrics, HTTPS, and deployment remain outside this local loop.
