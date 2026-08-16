# Loop Run: 2026-08-15 — Stage 10

## Goal

Prevent semantically similar but unsupported authority candidates from being presented or explained
as evidence in an incomplete review.

## Hypothesis

The problem is the handoff after retrieval, not ingestion or chunking: `hybrid_search` returns
candidates, while `review.py` must decide which candidates are evidence before the explanation call.

## Changes

- Added a document-agnostic evidence filter in `review.py` based on deterministic finding citation
  IDs.
- Skipped the explanation model when no passage is accepted as evidence and returned a fixed,
  conservative evidence-gap explanation.
- Tightened the provider prompt so incomplete findings without evidence cannot trigger discussion of
  unrelated passages or topics.
- Updated the browser label and empty state from “retrieved” to “evidence used.”
- Added a regression test with an irrelevant semantic candidate and updated architecture/decision
  documentation.

## Verification

- Focused review tests: 5 passed.
- Full tests: 27 passed, 2 existing dependency warnings.
- Ruff: passed.
- JavaScript syntax check: passed.
- Deterministic evaluation: 6/6 cases passed; the incomplete case returned no authority passage IDs.
- Repository security scan: passed; 74 tracked files scanned.
- Rebuilt local demo: 4 sources, 168 passages, local Qwen `qwen2.5:3b`, supported and incomplete
  HTTP reviews, `401` authentication refusal, unknown-document refusal, and MCP scope refusal all
  passed. The incomplete review returned no authority citations.

## Remaining risk

The comparison remains a conservative lexical overlap check. A supported status still means only
that the required terms were found in an in-scope passage; human review remains required.
