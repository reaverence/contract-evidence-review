# Loop Run — Stage 14 Evaluation Expansion

## Goal

Raise the deterministic synthetic regression baseline from 20 to 30 cases without claiming legal
accuracy the current implementation cannot measure.

## Hypothesis

The existing search and evidence boundaries can be tested more thoroughly with date, jurisdiction,
source-kind, punctuation, case-normalization, and conservative evidence-gap cases.

## Changed boundary

- Added optional `source_kinds` handling to the shared evaluator's search cases.
- Added 10 cases covering stale/current scope, Philippines-versus-Singapore isolation, extra query
  terms, punctuation/case normalization, guidance-versus-legislation filtering, and explicit
  refusal to search synthetic contracts as authorities.
- Updated the CLI, API dashboard, tests, and evaluation documentation to the 30-case baseline.

## Verification

- Deterministic evaluation: 30/30, 100% pass rate.
- Evaluation categories: supported, evidence gap, scope refusal, retrieval scope, source safety,
  retrieval support, retrieval gap, and input boundary.
- Focused evaluation/API/review tests: passed after updating the HTTP baseline to 30 cases.
- Ruff: passed.

## Remaining risk

These remain synthetic regression cases, not a reviewed legal golden set. Condition/deadline field
accuracy, conflict handling, latency, provider cost, and real-source quality are still unmeasured.

## Stop condition

Document the repeatable local demo and the operational limits before considering any hosting or new
jurisdiction decision.
