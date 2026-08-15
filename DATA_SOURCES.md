# Data Sources

## Status

- Status: synthetic fixtures plus one approved Singapore guidance snapshot
- Jurisdiction: Singapore (`SG`)
- Runtime claim: the approved snapshot is evidence for a bounded demo, not legal authority or legal advice
- Last reviewed: 2026-08-15

## Source register

| Source ID | Kind | Version | Effective from | Usage |
|---|---|---|---|---|
| `synthetic-vendor-contract-v1` | `synthetic_contract` | `v1` | 2026-01-01 | contract extraction fixture |
| `synthetic-requirement-v1` | `synthetic_policy` | `v1` | 2026-01-01 | requirement/retrieval fixture |
| `sg-pdpc-key-concepts-2021` | `guidance` | Revised 1 October 2021 | 2021-10-01* | approved public demo source |

The synthetic files demonstrate the baseline workflow. The approved PDPC snapshot is preserved in
`data/approved/sources/sg-pdpc-key-concepts-2021/` with its unchanged PDF, structured page passages,
source notice, and artifact SHA-256. The `*` date is the document revision/as-of date; it is not
asserted to be a separate legal effective date.

## Ingestion

Build a new local database and manifest with:

```powershell
uv run python tools\ingest_sources.py `
  --input-dir data\fixtures `
  --database data\runtime\sources.sqlite3 `
  --manifest data\runtime\source-manifest.json
```

Prepare the approved PDPC snapshot from the unchanged PDF:

```powershell
.\.venv\Scripts\python.exe tools\prepare_pdpc_snapshot.py `
  --pdf data\approved\sources\sg-pdpc-key-concepts-2021\source.pdf `
  --output data\approved\sources\sg-pdpc-key-concepts-2021\source.json `
  --retrieved-at 2026-08-15T00:00:00+00:00
```

Ingest the approved snapshot and fixtures together:

```powershell
.\.venv\Scripts\python.exe tools\ingest_sources.py `
  --input-dir data\approved\sources\sg-pdpc-key-concepts-2021 `
  --database data\runtime\pdpc-sources.sqlite3 `
  --manifest data\runtime\pdpc-source-manifest.json
```

The command refuses to overwrite an existing database. Delete or rename a disposable local runtime
directory only after confirming it contains no needed data; do not run ingestion against private or
unreviewed legal documents.

## Promotion rule

Real Singapore sources require a separate source review covering authority, canonical URL, version,
effective dates, reproduction/usage rights, hashes, and evaluation cases before ingestion.

Candidate URLs are recorded separately in `data/source_candidates/singapore.json` and checked with
`tools/validate_source_candidates.py`. A real legislation or guidance snapshot must also contain
`review_status: "approved"` and a complete `review_record`; ingestion rejects it otherwise. See
`SOURCE_REVIEW.md` for the promotion checklist.
