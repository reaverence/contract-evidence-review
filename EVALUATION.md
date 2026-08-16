# Evaluation

## Current claim boundary

The current evaluation is a 30-case deterministic seed set over synthetic fixtures. It is useful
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
returns exit code 0 only when every expected status, refusal, or passage ID matches. To save the
same report used by the browser dashboard:

```powershell
.\.venv\Scripts\python.exe tools\evaluate.py `
  --report data\runtime\evaluation-report.json
```

## Case categories

| Category | What it protects |
|---|---|
| `supported` | supported findings, query order, and shorter exact queries |
| `evidence_gap` | incomplete findings when evidence is absent or irrelevant |
| `scope_refusal` | wrong jurisdiction, unknown document, and date boundaries |
| `retrieval_scope` | jurisdiction isolation and effective-date filtering |
| `retrieval_support` | expected current authority retrieval |
| `source_safety` | instruction-like source text remains retrieved data |
| `retrieval_gap` | clean empty results for unmatched terms |
| `input_boundary` | non-searchable input returns no results |

## Current baseline

The seed evaluation currently passes 30/30 cases.

The local browser's **Regression dashboard** calls the protected `GET /evaluation` route and
renders the same deterministic report by category and case. It does not run the provider LLM or
use an LLM judge.

## Metrics still missing

- the 30-case reviewed golden set;
- obligation field accuracy for conditions and deadlines;
- citation precision across multiple versions;
- conflict and ambiguity cases;
- latency, timeout, and provider-cost measurements;
- a separately reviewed real-source corpus.

Do not use the current 20/20 result to claim that the system is legally correct.
