# Loop Run: Stage 6D

## Goal

Promote one official PDPC guidance source into the public educational demo, build its retrieval
index, and verify the real local Qwen workflow.

## Completed

- Downloaded the official PDPC PDF without modifying it.
- Recorded its 1,606,477-byte artifact hash:
  `676e27b4b2b3b19403fb195aac170386e2def5093b192719f26e5d3730a270d3`.
- Added `SOURCE_NOTICES.md` and a source-folder `NOTICE.txt` with attribution, terms, and no-endorsement boundaries.
- Added `tools/prepare_pdpc_snapshot.py` using `pdfplumber` for page-level extraction.
- Generated 164 citeable passages and ingested the approved source into SQLite.
- Added `snapshot_sha256` to the typed source record and runtime manifest.
- Built the Chroma index using the existing `all-MiniLM-L6-v2` embedding model.
- Added `tools/evaluate_approved_source.py` with two retrieval cases.
- Retrieval evaluation passed 2/2: personal-data definition begins at PDF page 12; Protection Obligation begins at PDF page 113.
- Verified Qwen `qwen2.5:3b` through the real adapter with obligation extraction and explanation calls.
- Made the adapter accept the bare JSON list returned by Qwen while still validating typed obligations and source passage IDs.
- Tightened deterministic comparison after a real false-positive run; unrelated obligations now remain `incomplete`.

## Verification

- 26 tests passed
- Ruff passed
- Seed evaluation passed 6/6
- Approved-source retrieval evaluation passed 2/2
- Source candidate validation passed
- Security scan passed before final staging
- `uv lock --check` resolved 152 packages

The test suite still reports the two documented dependency warnings from the prior loops.

## Boundaries

- The public PDF copy is used for this non-commercial educational demo under the PDPC Terms and Conditions.
- The project is independent and does not claim PDPC sponsorship or endorsement.
- No hosted LLM received the source text; Qwen ran locally through Ollama.
- The result is evidence-linked retrieval and comparison, not legal advice or a legal conclusion.
