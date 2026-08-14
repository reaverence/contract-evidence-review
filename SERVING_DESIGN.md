# Serving Design — Stage 4A

## Purpose

Expose the existing evidence workflow through a small local MCP boundary. Transport code must
validate inputs, call `ReviewService`, serialize typed results, and remain read-only.

The first serving loop implements stdio MCP only. HTTP serving, authentication, and deployment are
separate loops because they add network and operational risk.

## Tools

### `search_authorities`

Inputs:

- `query`: non-empty text, maximum 1,000 characters;
- `jurisdiction`: two-letter jurisdiction code;
- `as_of`: ISO date;
- `limit`: 1–20, default 5;
- optional authority `source_kinds`.

The service rejects synthetic contract sources as authority search targets. Results include passage
text, locator, source metadata, and the fixed `not_legal_advice` boundary.

### `review_document_against_requirement`

Inputs:

- allow-listed `document_id`;
- non-empty requirement text, maximum 2,000 characters;
- jurisdiction;
- ISO as-of date.

The tool calls the existing two-operation review service and returns the typed `ReviewResult`.
Unknown documents, wrong jurisdictions, invalid dates, out-of-scope citations, and unconfigured
model providers become tool errors. The tool never writes sources or documents.

## Runtime boundary

```text
MCP client
  -> stdio JSON-RPC
  -> mcp_server.py
  -> ReviewService
  -> SourceStore / retrieval / review
  -> typed result
```

The MCP module must not contain retrieval ranking, legal comparison, or model-prompt logic. A
future HTTP wrapper must call the same `ReviewService` methods.

## Security rules

- stdout is reserved for MCP protocol messages; diagnostics go to stderr;
- no write tools, uploads, arbitrary file paths, or arbitrary source IDs;
- request lengths and result limits are bounded;
- source kinds are scope-checked before retrieval;
- the local command uses an explicit unconfigured-model failure until a provider adapter is
  separately reviewed;
- Chroma remains local-only under the decision in `SECURITY.md`.

## Verification and stop condition

Stage 4A is complete when a real MCP `ClientSession` initializes, lists both tools, successfully
calls search, receives a structured review result with `not_legal_advice`, and observes tool errors
for unknown documents and invalid authority scope. Do not add HTTP or deployment in this loop.
