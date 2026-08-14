# Loop Run: Stage 1 Local Review Slice

## Status

- Status: completed with one environment prerequisite outstanding
- Date: 2026-08-14
- Scope: typed contracts, SQLite source registry, filtered FTS5 search, two model boundaries, and
  deterministic review tests

## Goal and acceptance criteria

Prove that one synthetic contract can be reviewed against one synthetic authority requirement
without a live model or private data.

Acceptance criteria:

- source metadata and passages are stored with provenance fields;
- search filters by jurisdiction, effective date, and source kind;
- extraction and explanation are separate injectable model operations;
- contract and authority citations remain separate;
- wrong-jurisdiction requests are rejected;
- normal tests do not require provider credentials.

## Changed files

- `pyproject.toml`
- `src/legal_gateway/models.py`
- `src/legal_gateway/sources.py`
- `src/legal_gateway/search.py`
- `src/legal_gateway/llm.py`
- `src/legal_gateway/review.py`
- `src/legal_gateway/service.py`
- `src/legal_gateway/__init__.py`
- `tests/test_review_workflow.py`

## Observations and adjustments

1. The first test run exposed that SQLite rows were tuples while the models expected mappings.
   `SourceStore` now sets `sqlite3.Row` as its row factory.
2. The first retrieval design allowed a synthetic contract passage to appear in authority evidence.
   Search now accepts source-kind filters, and the review service requests legislation/guidance only.
3. A piped code-map command returned a broken-pipe exit because the output consumer stopped early.
   The code map was rerun without truncating its output and completed successfully.

## Verification evidence

| Check | Result |
|---|---|
| `python -m pytest tests\\test_code_map.py tests\\test_review_workflow.py -q` | 5 passed |
| `python -m compileall -q src tests` | passed |
| `python tools\\code_map.py --src src` | passed; static inventory generated |
| Ruff | not run; not installed in the available environment |
| Live LLM provider | intentionally not run; no credentials required for this slice |

## Remaining risks

- The comparison logic is a conservative term-overlap prototype, not legal reasoning or compliance
  determination.
- No Chroma semantic index, HTTP API, MCP transport, live provider adapter, or hosted deployment
  exists yet.
- Ruff and dependency/security scanners must run in the project environment before the stage is
  promoted.

## Next stop condition

Continue only after the project environment can run Ruff and the next stage has an approved design
for the source ingestion fixture. Do not add live legal sources, provider credentials, or deployment
without a separate human review gate.
