# Loop Run: 2026-08-16 — Stage 12

## Goal

Make regression quality visible before expanding the product with document uploads.

## Hypothesis

The simplest trustworthy dashboard is a deterministic report built from a fresh synthetic corpus
and fake model. It should measure expected statuses, citations, refusals, and evidence-boundary
counts without using an LLM judge.

## Changes

- Moved evaluation logic into src/legal_gateway/evaluation.py.
- Expanded the seed set from 6 to 20 cases across support, evidence gaps, scope, retrieval, source
  safety, and input boundaries.
- Added typed case, category, and report contracts.
- Added tools/evaluate.py --report for JSON report output.
- Added protected GET /evaluation using the same report builder.
- Added a browser regression dashboard with category and case results.
- Added API/evaluator tests and updated project documentation.

## Verification

- Full tests: 28 passed, 2 existing dependency warnings.
- Ruff and JavaScript syntax check: passed.
- Deterministic evaluation: 20/20 cases passed across 8 categories.
- JSON report output: written successfully to the ignored runtime report path.
- Isolated local Qwen smoke: supported and incomplete reviews, accepted-source provenance, five
  incomplete-case retrieval candidates, zero incomplete-case citations, evaluation `20/20`, HTTP
  `401` and unknown-document refusal, and MCP scope refusal all passed.
- Repository security scan: passed; 79 tracked files scanned.

## Remaining risk

The 20 cases are synthetic and intentionally narrow. They protect deterministic behavior but do not
measure legal correctness, broad retrieval quality, provider quality, or production readiness.
