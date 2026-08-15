# Legal Source Review Workflow

Real legal material is a separate promotion step, not an automatic consequence of finding a URL.
The current repository contains only synthetic runtime fixtures. The candidate register contains
official Singapore URLs but no copied legal text.

## Candidate register

Run the metadata check:

```powershell
.\.venv\Scripts\python.exe tools\validate_source_candidates.py `
  --input data\source_candidates\singapore.json
```

Current candidates:

- [Personal Data Protection Act 2012 — Singapore Statutes Online](https://sso.agc.gov.sg/Act/PDPA2012)
- [PDPC Advisory Guidelines on Key Concepts in the PDPA](https://www.pdpc.gov.sg/-/media/Files/PDPC/PDF-Files/Advisory-Guidelines/AG-on-Key-Concepts/Advisory-Guidelines-on-Key-Concepts-in-the-PDPA-1-Oct-2021.pdf)

These are candidate sources, not approved corpus entries. Confirm the current version directly on
the official page before using either one.

The first working draft for the PDPC candidate is [SOURCE_REVIEW_DRAFT.md](SOURCE_REVIEW_DRAFT.md).
It is now the approved review record for the public educational demo. The unchanged source artifact,
notice, and generated snapshot are under `data/approved/sources/sg-pdpc-key-concepts-2021/`.

## Promotion checklist

Before a real snapshot enters `tools/ingest_sources.py`, a human reviewer must record:

1. official authority and canonical URL;
2. source kind and jurisdiction;
3. exact version and retrieval date;
4. effective-from and effective-to dates, including amendment timeline;
5. reproduction and local-snapshot usage decision;
6. passage locators and content hash;
7. reviewer identity, review date, and notes;
8. evaluation cases covering the selected provisions.

The snapshot must set `review_status` to `approved` and include a complete `review_record`. The
ingestion command rejects legislation and guidance without those fields. Synthetic fixtures use
the separate `synthetic_fixture` status.

## Boundary

Do not add private legal documents, client material, copied commentary, or a second jurisdiction in
this loop. A source being official does not make every reproduction or use decision automatic, and
the system must still show citations and human-review boundaries.
