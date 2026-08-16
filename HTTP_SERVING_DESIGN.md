# HTTP Serving Design — Stage 4B

## Endpoints

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/` and `/ui/` | local page | Browser client for the read-only demo |
| `GET` | `/health` | public | Minimal process health only |
| `POST` | `/review` | API key when configured | Shared document review workflow |
| `POST` | `/review-upload` | API key when configured | Review one bounded `.txt`/`.md` upload in memory |
| `GET` | `/evaluation` | API key when configured | Deterministic synthetic regression report |
| `GET` | `/sources` | API key when configured | Metadata for the synthetic-document selector |
| `GET` | `/sources/{source_id}` | API key when configured | One allow-listed source and its passages |

The controlled upload path accepts only text/Markdown content in a bounded JSON request. It does
not save the file, add it to Chroma, expose it as authority, or permit arbitrary server paths.
Writes, arbitrary paths, metrics, and deployment configuration remain outside this local loop.

## Flow

```text
HTTP request
  -> FastAPI validation and API-key dependency
  -> ReviewService
  -> SourceStore / retrieval / review
  -> typed JSON response
```

The browser client is a static view over these endpoints. It does not implement retrieval,
obligation extraction, comparison, or legal reasoning in JavaScript. It keeps the API key in
browser memory, sends it in `X-API-Key`, and renders source text with text-safe DOM operations.
The review response separates accepted authority passages, accepted-source provenance, and
retrieval-only candidate metadata. Rejected candidate text is not included in the review response.
The browser renders accepted passages as numbered citations with source/locator metadata and
collapsible full text; candidate metadata remains separate from citation text.
The evaluation response is built from a fresh in-memory synthetic corpus and a fake model; it does
not call the configured provider or judge legal quality.

The HTTP routes do not implement retrieval, comparison, or model calls. MCP and HTTP both call the
same service methods.

## Security boundary

- `X-API-Key` protects review and source routes when an API key is configured;
- `/sources` returns metadata only; the browser uses it to populate the synthetic-document selector;
- the process refuses to bind off localhost without an API key;
- the browser client has only a bounded text/Markdown upload; it has no server-side file write,
  account, or chat-history feature;
- health returns no source content;
- source IDs and request bodies are bounded by typed contracts;
- review failures return safe status messages rather than raw exception details;
- all endpoints are read-only;
- uploaded content is copied into an in-memory review store and discarded after the response;
- uploaded content is never added to the authority source registry or Chroma index;
- HTTPS, durable authentication, rate limiting, and deployment remain outside this local loop.

## Verification

The loop must test health, authorized and unauthorized requests, structured review output, source
lookup, unknown-source refusal, and that HTTP calls reach the same `ReviewService` used by MCP.
