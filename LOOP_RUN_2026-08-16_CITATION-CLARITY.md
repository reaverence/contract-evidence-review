# Loop Run — Citation Clarity and Evidence Precision

## Goal

Make citations understandable to a human reviewer and prevent broad retrieval candidates from being
accepted for unrelated obligations.

## Observation

The upload demo displayed long authority passage text and raw IDs in one flat section. It also
accepted the same five semantic candidates for two different obligations because the old comparison
only required any overlap in action and object terms.

## Changed files

- `src/legal_gateway/review.py` now requires all object terms and an action-specific term.
- `web/index.html`, `web/app.js`, and `web/styles.css` show numbered citations, source/locator
  metadata, obligation references, short previews, and collapsed full passage text.
- Retrieval audit wording now explains that candidates are retrieved passage chunks, not every chunk
  in the corpus.
- Added a regression test for partial-object and action-only false matches.
- Added the synthetic upload sample under `data/demo/`.

## Verification

- Full suite: 31 passed, 2 warnings.
- Ruff: passed.
- JavaScript syntax: passed.
- Deterministic evaluation: 30/30 passed.
- Running HTTP server on port 8001 served the updated JavaScript and evaluation endpoint.

## Remaining risk

The matcher is intentionally lexical and conservative. Better semantic relevance would require a
measured retrieval/reranking stage and reviewed cases, not a looser acceptance rule.
