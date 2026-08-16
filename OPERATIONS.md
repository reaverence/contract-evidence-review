# Local Operations Boundary

This file documents how to operate the portfolio prototype safely. It is intentionally a local
operations note, not a production runbook.

## Runtime boundary

- One local Python process serves the FastAPI browser endpoint and can run the MCP boundary.
- The default bind address is `127.0.0.1`.
- Binding to another host requires an API key, but that is not production authentication.
- Chroma is a local derived index; SQLite is the source registry.
- Runtime databases, indexes, model caches, and reports belong under ignored `data/runtime/`.
- The service is read-only: it does not approve contracts, write legal sources, or maintain user
  accounts or document history.

## Configuration

The provider-neutral adapter reads these values from the environment:

```text
LEGAL_GATEWAY_LLM_PROVIDER=openai-compatible
LEGAL_GATEWAY_LLM_BASE_URL=http://localhost:11434/v1
LEGAL_GATEWAY_LLM_API_KEY=ollama
LEGAL_GATEWAY_LLM_MODEL=qwen2.5:3b
LEGAL_GATEWAY_LLM_TIMEOUT_SECONDS=90
```

The local `ollama` value is a compatibility placeholder. Do not place credentials in source files,
fixtures, prompts, logs, manifests, or screenshots.

## Start, inspect, stop

Use [DEMO_RUNBOOK.md](DEMO_RUNBOOK.md) for the exact commands. Before a demo, run the deterministic
tests, Ruff, evaluation, and repository security check. During a demo, keep the server terminal
visible so provider and startup errors are observable. Stop it with `Ctrl+C` when finished.

`GET /health` only proves that the process is responding. It does not prove that the model, Chroma,
source corpus, or legal evidence is correct. There is no production readiness endpoint.

## Data handling

- Approved public snapshots and synthetic fixtures are the only repository data.
- Uploaded `.txt`/`.md` content is bounded, reviewed through an in-memory temporary store, and
  discarded after the request.
- Uploaded content is not persisted, logged, embedded, added to Chroma, or exposed as authority.
- The ordinary response can contain extracted obligation fields and accepted authority passages;
  do not use the local upload path with sensitive client material.
- Do not copy runtime databases, Chroma directories, model caches, or reports into Git.

## Recovery and rollback

1. Stop the local process.
2. Keep the last verified Git checkpoint as the code rollback point.
3. Rebuild the disposable demo runtime with `tools\run_demo.py --rebuild` when its local index is
   stale or inconsistent.
4. Re-run the deterministic checks before using the browser again.

Do not use a destructive reset or delete an index while another process may be using it. A runtime
rebuild is disposable; source snapshots and Git history are the reviewable records.

## Security and dependency gates

Every loop runs focused tests, the full test suite, Ruff, the deterministic evaluation, and
`tools/security_check.py`. Dependency changes also require `pip-audit`. The current audit reports
the documented Chroma advisory; that is accepted only for this local demonstration and blocks a
production or public deployment claim until reviewed.

Before any hosting decision, add a separate review for patched dependencies, HTTPS, durable
authentication, rate limiting, request/response redaction, secret storage, log retention, image
scanning, shutdown, and cost limits. None of those controls is implied by a successful local demo.

## Observability limits

The prototype does not yet provide durable audit events, request IDs, latency metrics, provider-cost
metrics, rate-limit counters, or production log retention. Its evaluation report measures synthetic
gateway behavior, not service health or legal quality. These omissions are explicit gates, not
hidden features.
