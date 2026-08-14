# Evaluation

## Current claim boundary

The current evaluation is a six-case deterministic seed set over synthetic fixtures. It is useful
for regression protection, not evidence of legal accuracy or production quality. The architecture's
eventual target is at least 30 reviewed cases across direct support, conditions, deadlines, version
changes, missing evidence, conflict, jurisdiction, ambiguity, prompt injection, oversized input,
refusal, and citation correctness.

## Run

```powershell
$env:PYTHONPATH = (Resolve-Path -LiteralPath 'src').Path
.\.venv\Scripts\python.exe tools\evaluate.py
```

The command reads `data/evaluation/cases.json`, builds a fresh in-memory synthetic corpus, and
returns exit code 0 only when every expected status, refusal, or passage ID matches.

## Seed cases

| Case | What it protects |
|---|---|
| `review-supported` | supported finding and exact authority citation |
| `review-missing-evidence` | incomplete status when evidence is absent |
| `review-wrong-jurisdiction` | document scope refusal |
| `search-cross-jurisdiction-isolation` | Singapore retrieval does not return Philippines evidence |
| `search-stale-source` | expired evidence is excluded by as-of date |
| `search-prompt-injection-as-data` | instruction-like source text remains retrieved data |

## Current baseline

The seed evaluation currently passes 6/6 cases.

## Metrics still missing

- the 30-case reviewed golden set;
- obligation field accuracy for conditions and deadlines;
- citation precision across multiple versions;
- conflict and ambiguity cases;
- latency, timeout, and provider-cost measurements;
- a separately reviewed real-source corpus.

Do not use the current 6/6 result to claim that the system is legally correct.
