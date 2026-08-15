# Loop Run: 2026-08-15 — Stage 9

## Goal

Make the completed RAG workflow usable by a person who needs to inspect the result and its
evidence, not only by a developer reading raw JSON.

## Changes

- Added a plain HTML/CSS/JavaScript browser client under `web/`.
- Added `GET /` and `/ui/` for the local browser page.
- Added protected `GET /sources` so the page can load allow-listed synthetic contracts without
  hardcoding the registry.
- Kept `/review` as the only review workflow; the browser does not duplicate retrieval, model
  calls, comparison, or legal logic.
- The page renders the selected document, extracted obligations, finding statuses and reasons,
  authority passage IDs, retrieved passage text, explanation, human-review notice, and raw JSON.
- The API key is held in browser memory only. There are no uploads, accounts, chat history, writes,
  or deployment changes.
- Updated the architecture, HTTP serving design, README, and decision log.

## User workflow

1. Start the local HTTP server with the demo runtime and `--api-key demo-secret`.
2. Open `http://127.0.0.1:8000/`.
3. Enter `demo-secret` and click `Load documents`.
4. Select a synthetic contract, enter a requirement, and click `Run evidence review`.
5. Inspect the status together with the obligation, exact passage IDs, passage text, and
   explanation before making a human decision.

## Verification

- Browser routes: root redirect `307`, UI page `200`, JavaScript and CSS assets `200`.
- Protected source list: unauthorized `401`; authorized list returned 4 demo sources.
- Real rebuilt demo: 4 sources, 168 passages, supported and incomplete cases, HTTP `401`/`400`,
  and MCP scope refusal all passed through local Qwen `qwen2.5:3b`.
- Full tests: 26 passed.
- Ruff: passed.
- Deterministic evaluation: 6/6.
- Repository security scan: passed.
- JavaScript syntax check: passed with the bundled Node runtime.

The browser is a local presentation layer for the portfolio demo. It does not make the system a
legal service or provide a final legal conclusion.
