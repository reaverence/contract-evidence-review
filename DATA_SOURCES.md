# Data Sources

## Status

- Status: local synthetic corpus only
- Jurisdiction: Singapore-labelled fixtures, not legal authority
- Runtime claim: no real legal source has been ingested yet
- Last reviewed: 2026-08-15

## Source register

| Source ID | Kind | Version | Effective from | Usage |
|---|---|---|---|---|
| `synthetic-vendor-contract-v1` | `synthetic_contract` | `v1` | 2026-01-01 | contract extraction fixture |
| `synthetic-requirement-v1` | `synthetic_policy` | `v1` | 2026-01-01 | requirement/retrieval fixture |

These files are intentionally synthetic. They demonstrate source identity, passage locators,
content hashes, jurisdiction filtering, and effective-date filtering without reproducing a legal
corpus or making a legal claim.

## Ingestion

Build a new local database and manifest with:

```powershell
uv run python tools\ingest_sources.py `
  --input-dir data\fixtures `
  --database data\runtime\sources.sqlite3 `
  --manifest data\runtime\source-manifest.json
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
