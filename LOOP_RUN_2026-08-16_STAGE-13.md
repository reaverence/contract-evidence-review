# Loop Run — Stage 13 Controlled Ephemeral Upload

## Goal

Let a local user review one own `.txt` or `.md` document while keeping the project read-only,
local-only, and evidence-bounded.

## Hypothesis

A browser-side text read plus a protected JSON endpoint can make the demo useful without adding
multipart parsing, server file paths, persistence, or a second review workflow.

## Changed boundary

- Added `UploadedReviewRequest` with a 100 KB text limit.
- Added `ReviewService.review_uploaded`, which copies the existing registry into an in-memory
  SQLite store, adds one temporary contract source, calls the existing `review_document` path, and
  closes the temporary connection.
- Added filename suffix/path/control-character/null-byte checks.
- Added `/review-upload` and a browser file picker for `.txt`/`.md`.
- Added tests for supported upload review, authentication, rejection, and registry immutability.
- Updated architecture, security, decision, README, and HTTP boundary documentation.

## Verification

- Focused upload/API tests: passed.
- Full suite after the upload change: 30 passed, 2 warnings.
- Ruff: passed after correcting one test line-length finding.
- Browser JavaScript syntax check: run with the bundled Node runtime in the final gate.

## Remaining risk

The endpoint receives document text in the response-producing request, so the local demo must not
be used for confidential client material. PDF/DOCX parsing, malware scanning, accounts, history,
and public deployment are intentionally not included.

## Stop condition

Move to evaluation expansion only after uploaded text is proven not to appear in the persistent
source registry or Chroma index. The ephemeral-store test is the current proof.
