# HTTP Serving Design — Stage 4B

## Endpoints

| Method | Path | Access | Purpose |
|---|---|---|---|
| `GET` | `/health` | public | Minimal process health only |
| `POST` | `/review` | API key when configured | Shared document review workflow |
| `GET` | `/sources/{source_id}` | API key when configured | One allow-listed source and its passages |

The first HTTP loop intentionally omits uploads, writes, arbitrary paths, metrics, and deployment
configuration. Those features need separate evidence and operational decisions.

## Flow

```text
HTTP request
  -> FastAPI validation and API-key dependency
  -> ReviewService
  -> SourceStore / retrieval / review
  -> typed JSON response
```

The HTTP routes do not implement retrieval, comparison, or model calls. MCP and HTTP both call the
same service methods.

## Security boundary

- `X-API-Key` protects review and source routes when an API key is configured;
- the process refuses to bind off localhost without an API key;
- health returns no source content;
- source IDs and request bodies are bounded by typed contracts;
- review failures return safe status messages rather than raw exception details;
- all endpoints are read-only;
- HTTPS, durable authentication, rate limiting, and deployment remain outside this local loop.

## Verification

The loop must test health, authorized and unauthorized requests, structured review output, source
lookup, unknown-source refusal, and that HTTP calls reach the same `ReviewService` used by MCP.
