# Loop Run — 2026-08-15 — Stage 3

## Goal

Add a simple hybrid retrieval path: exact SQLite FTS5 search first, then optional Chroma semantic
search with deterministic de-duplication and source-scope filters.

## Changed files

- `src/legal_gateway/semantic.py` — Chroma adapter and explicit local embedding function.
- `src/legal_gateway/search.py` — hybrid exact-plus-semantic retrieval.
- `src/legal_gateway/review.py` and `src/legal_gateway/service.py` — optional semantic-index wiring.
- `tools/build_semantic_index.py` — rebuildable index command from SQLite.
- `tests/test_semantic_search.py` — deterministic Chroma-compatible tests.
- `SECURITY.md` — dependency finding and promotion gate.
- `DECISIONS.md` — local-only Chroma boundary.

## Verification

- Project environment created with `uv` and dependencies locked in `uv.lock`.
- Focused tests: 12 passed.
- Ruff: passed for `src`, `tests`, and `tools`.
- Real local index build: indexed 3 synthetic passages.
- Real local hybrid query: returned `synthetic-requirement-v1-p1` for `incident notification`.
- `pip-audit`: found `chromadb 1.5.9`, `CVE-2026-45829` / `GHSA-f4j7-r4q5-qw2c`, with no fixed
  version reported.

## Observation and adjustment

The retrieval implementation works, but the dependency audit is not clean. Model loading was
tightened to reject arbitrary remote model identifiers and explicitly disable remote code.

## Decision and stop condition

Ren accepted the narrowly scoped local-only exception for this portfolio demo. Stage 3 is complete
for local development and is ready for a checkpoint commit. The production/deployment gate remains
blocked until a patched dependency or reviewed replacement is available.
