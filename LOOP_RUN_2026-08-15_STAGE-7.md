# Loop Run: 2026-08-15 — Stage 7

## Goal

Make the approved local demo reproducible from one command and verify the HTTP and MCP boundaries
with local Qwen, including success, incomplete evidence, authentication refusal, and scope refusal.

## Changes

- `tools/build_demo_runtime.py` copies an explicit allow-list of three synthetic snapshots and the
  approved PDPC snapshot, then builds a fresh SQLite registry and Chroma index under ignored
  `data/runtime/demo/`.
- `tools/run_demo.py` is the single build-and-smoke entry point.
- `tools/demo_smoke.py` checks HTTP health, supported and incomplete review cases, API-key refusal,
  unknown-document refusal, MCP retrieval, and rejection of synthetic contracts as authority.
- `src/legal_gateway/llm.py` now states the exact flat obligation JSON shape required by the local
  model. The first smoke attempt correctly rejected Qwen output that used nested `source_passages`
  and omitted `source_passage_ids`; the stronger prompt produced a valid typed obligation without
  weakening validation.
- `src/legal_gateway/sources.py` persists `snapshot_sha256` in SQLite, including a small migration
  for older local databases, so the source API does not lose artifact provenance.
- `tests/test_ingest_sources.py` covers snapshot-hash persistence.
- `README.md` documents the complete local workflow and boundary commands.

## Verified demo output

Command:

```powershell
$env:PYTHONPATH = (Resolve-Path -LiteralPath 'src').Path
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.\.venv\Scripts\python.exe tools\run_demo.py --rebuild
```

Results:

- 4 sources and 168 passages built.
- Supported review: `supported`, with PDPC passage citations.
- Insufficient-evidence review: `incomplete`, with no authority citations.
- HTTP authentication refusal: `401`.
- HTTP unknown-document refusal: `400`.
- MCP authority-scope refusal: tool error for `synthetic_contract`.
- MCP retrieval returned the expected PDPC personal-data passage.
- `not_legal_advice` remained `true`.
- Model: local Ollama `qwen2.5:3b`.

## Verification gates

- Full tests: passed after the Stage 7 changes.
- Ruff: passed for `src`, `tests`, and `tools`.
- Deterministic seed evaluation: 6/6.
- Approved-source retrieval evaluation: 2/2.
- Source-candidate validation: passed.
- Repository security scan: passed.
- Dependency lock check: passed.

The existing Chroma dependency advisory remains accepted for local demonstration only. The two
existing test warnings remain non-fatal and are documented in the project history.

## Stop condition

The reproducible local demo is complete. The next project decision is optional quality evaluation
of alternative local models; do not expand jurisdiction, add sources, expose Chroma, or deploy
without a separate review.
