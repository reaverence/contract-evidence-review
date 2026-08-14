# Loop Run: Stage 2 Source Ingestion

## Status

- Status: completed with environment tooling still outstanding
- Date: 2026-08-15
- Scope: structured synthetic snapshots, provenance hashes, persistent SQLite/FTS5, and manifest

## Goal and acceptance criteria

Make the local corpus rebuildable from inspectable input files without overwriting runtime data.

Acceptance criteria:

- one JSON snapshot contains source metadata and passages;
- source and passage hashes are computed during ingestion;
- only Singapore-labelled sources enter the current corpus;
- duplicate IDs and empty/malformed input are rejected;
- a persistent SQLite/FTS5 database and manifest are produced;
- an existing database or manifest is never silently overwritten;
- tests cover retrieval, scope, refusal, and hash changes.

## Changed files

- `.gitignore`
- `pyproject.toml`
- `DATA_SOURCES.md`
- `DECISIONS.md`
- `tools/__init__.py`
- `tools/ingest_sources.py`
- `data/fixtures/vendor_contract.json`
- `data/fixtures/synthetic_requirement.json`
- `tests/test_ingest_sources.py`

## Verification evidence

| Check | Result |
|---|---|
| `python -m pytest -q` | 9 passed |
| `python -m compileall -q src tests tools` | passed |
| ingestion CLI with two fixtures | ingested 2 sources and wrote manifest |
| second ingestion to existing paths | refused with exit code 2 |
| changed snapshot content | produced a different source hash |
| `python tools\\code_map.py --src src` | passed |
| Ruff | not run; unavailable in the environment |
| dependency and secret scanners | not run; unavailable in the environment |

## Remaining risks

- The current corpus is synthetic and makes no legal claim.
- `uv.lock` is not generated because `uv` is not installed yet.
- Real source licensing, authority, version, and effective-date review remains a human gate.
- Semantic retrieval, live LLM calls, HTTP, MCP, and deployment remain later stages.

## Next stop condition

Set up the project environment and run the declared code-quality/dependency/secret checks before
promoting this stage. Then choose whether the next loop is hybrid Chroma retrieval or the first
read-only API/MCP boundary.
