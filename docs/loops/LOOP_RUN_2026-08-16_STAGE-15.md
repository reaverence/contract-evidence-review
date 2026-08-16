# Loop Run — Stage 15 Local Demo and Operations Documentation

## Goal

Make the local demo reproducible and explain its operating, data, recovery, security, and promotion
boundaries to another developer.

## Hypothesis

A focused runbook and local operations note remove more onboarding risk than adding deployment
infrastructure before the dependency and security gates are clean.

## Changed files

- Added `DEMO_RUNBOOK.md` for prerequisites, checks, startup, browser flow, uploads, smoke checks,
  and common failures.
- Added `OPERATIONS.md` for runtime/data boundaries, configuration, recovery, dependency gates,
  and observability limits.
- Linked both documents from `README.md` and corrected the architecture documentation map.

## Verification

- Documentation links and boundary wording reviewed against the current routes and code.
- The runbook uses the same local commands as the README and does not claim hosting readiness.
- Full tests, Ruff, evaluation, security scan, and JavaScript syntax check belong to the final
  Stage 16 gate.

## Remaining risk

There is no durable audit log, request ID, rate limit, production authentication, HTTPS, image
scan, cost monitor, or clean dependency audit. The Chroma advisory remains accepted only for local
demonstration.

## Stop condition

Finish the full verification gate, inspect the staged file list, and create one local checkpoint.
Do not deploy or add another jurisdiction in this loop.
