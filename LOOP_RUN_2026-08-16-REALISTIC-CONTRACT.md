# Loop run: realistic contract fixture

## Goal

Replace the one-clause smoke-test document with a believable synthetic contract that can be
uploaded and inspected through the local browser demo.

## Changes

- Replaced `data/demo/sample-upload-contract.txt` with a fictional Data Protection Addendum.
- Expanded `data/demo/demo_protection_contract.json` into 12 citeable contract passages.
- Added parties, definitions, scope, security safeguards, incident response, subprocessors,
  requests, locations, retention, deletion, audit, confidentiality, termination, Schedule A, and
  fictional signature blocks.
- Kept all parties and terms synthetic; no private or copyrighted contract was added.
- Passed the selected requirement into the LLM extraction call.
- Added bounded contract-side retrieval: at most 12 requirement-relevant passages are sent to the
  extraction call, preserving original passage order and IDs.
- Added a conservative requirement-overlap check so an unrelated model obligation remains visible
  but cannot become supported evidence.
- Updated smoke and benchmark checks for multi-obligation documents.
- The browser now shows `INCOMPLETE` unless every extracted obligation is supported.

## Verification

- `33 passed, 2 warnings`
- Ruff: passed
- Deterministic evaluation: `30/30`, pass rate `1.0`
- Local Qwen `qwen2.5:3b` HTTP/MCP smoke: passed
- Live realistic upload through `/review-upload`: HTTP 200, two findings, one supported and one
  incomplete, five accepted authority citations, ephemeral upload confirmed
- Live server: `http://127.0.0.1:8001/ui/`

## Known boundary

The upload path currently accepts `.txt` and `.md`, not PDF or DOCX. The realistic text fixture is
intentional for this loop so the extraction and evidence workflow can be verified before adding a
document-extraction dependency.
