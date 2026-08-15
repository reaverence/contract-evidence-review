# Loop Run: 2026-08-15 — Stage 11

## Goal

Make the evidence boundary and source provenance visible to a human reviewing the browser result.

## Hypothesis

The next useful portfolio upgrade is inspectability: a user should be able to see which source
supports accepted evidence and which search candidates were rejected without treating rejected text
as authority.

## Changes

- Added typed source provenance to `ReviewResult` for accepted authority evidence.
- Added retrieval-candidate audit records with passage IDs, locators, acceptance status, and reasons.
- Kept rejected candidate text out of the review response.
- Added browser sections for source provenance and retrieval audit.
- Added focused workflow and HTTP contract tests.
- Updated the architecture, serving design, README, and decision log.

## Verification

- Focused workflow and HTTP tests: 6 passed.
- Full tests: 27 passed, 2 existing dependency warnings.
- Ruff and JavaScript syntax check: passed.
- Deterministic evaluation: 6/6 cases passed.
- Repository security scan: passed; 75 tracked files scanned.
- Disposable rebuilt local runtime: 4 sources, 168 passages, local Qwen `qwen2.5:3b`, supported
  source provenance, five incomplete-case retrieval candidates, zero incomplete-case citations,
  HTTP `401` and unknown-document refusal, and MCP scope refusal all passed.

The default demo runtime was not replaced because Windows reported that its Chroma index was locked
by another process. Verification used an isolated Stage 11 runtime instead; no process was stopped.

## Remaining risk

The source metadata is provenance for this demo corpus, not proof that the underlying source is
complete, current, or sufficient for a legal conclusion.
