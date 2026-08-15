# Legal Evidence Obligations Gateway

A bounded portfolio prototype for comparing a synthetic contract against versioned, jurisdiction-
scoped evidence. It demonstrates provenance, exact and semantic retrieval, deterministic evidence
checks, a two-operation model boundary, MCP tools, and a thin HTTP API.

This is not legal advice, a legal research product, or a production service. The current corpus is
synthetic and Singapore-scoped.

## Current status

- Stages 1–4B complete and checkpointed locally.
- Stage 5 baseline evaluation and security regression loop complete.
- MCP and HTTP review routes require a deliberately configured model provider for real extraction.
  The local runtime fails clearly until that provider loop is reviewed.
- Chroma is accepted only for the local demo. It must not be exposed as a public Chroma service.

## Setup

```powershell
uv sync
$env:PYTHONPATH = (Resolve-Path -LiteralPath 'src').Path
```

Ingest the reviewed synthetic fixtures:

```powershell
.\.venv\Scripts\python.exe tools\ingest_sources.py `
  --input-dir data\fixtures `
  --database data\runtime\sources.sqlite3 `
  --manifest data\runtime\source-manifest.json
```

Build the optional local semantic index:

```powershell
.\.venv\Scripts\python.exe tools\build_semantic_index.py `
  --database data\runtime\sources.sqlite3 `
  --index-dir data\runtime\chroma `
  --model-cache-dir data\runtime\embedding-cache
```

The approved PDPC snapshot has a reproducible preparation and ingestion workflow in
[DATA_SOURCES.md](DATA_SOURCES.md). Its retrieval gate can be run with:

```powershell
.\.venv\Scripts\python.exe tools\evaluate_approved_source.py `
  --database data\runtime\pdpc-sources.sqlite3 `
  --index data\runtime\pdpc-chroma `
  --model-cache-dir data\runtime\pdpc-embedding-cache
```

## Run the checks

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check src tests tools
.\.venv\Scripts\python.exe tools\evaluate.py
.\.venv\Scripts\python.exe tools\security_check.py
.\.venv\Scripts\pip-audit.exe
```

The dependency audit currently reports the documented Chroma advisory. That finding is accepted
for local demonstration only; a clean audit is required before deployment.

To enable the provider-neutral adapter after setting credentials locally, add
`--llm-provider openai-compatible` and set `LEGAL_GATEWAY_LLM_BASE_URL`,
`LEGAL_GATEWAY_LLM_API_KEY`, and `LEGAL_GATEWAY_LLM_MODEL`. The adapter is mock-tested and does
not store credentials in the repository.

For the first local Ollama smoke test, the verified model is `qwen2.5:3b`:

```powershell
$env:LEGAL_GATEWAY_LLM_PROVIDER = 'openai-compatible'
$env:LEGAL_GATEWAY_LLM_BASE_URL = 'http://localhost:11434/v1'
$env:LEGAL_GATEWAY_LLM_API_KEY = 'ollama'
$env:LEGAL_GATEWAY_LLM_MODEL = 'qwen2.5:3b'
$env:LEGAL_GATEWAY_LLM_TIMEOUT_SECONDS = '90'
```

The longer local timeout allows for a cold model start. The `ollama` value is only the local
compatibility placeholder, not a repository credential.
`qwen3:4b` remains available for a later quality and latency comparison.

## Run the local boundaries

Start the stdio MCP server:

```powershell
.\.venv\Scripts\python.exe -m legal_gateway.mcp_server `
  --database data\runtime\sources.sqlite3
```

Start the local HTTP server:

```powershell
.\.venv\Scripts\python.exe -m legal_gateway.api `
  --database data\runtime\sources.sqlite3 `
  --api-key demo-secret
```

The HTTP routes are documented in [HTTP_SERVING_DESIGN.md](HTTP_SERVING_DESIGN.md). The MCP tools
are documented in [SERVING_DESIGN.md](SERVING_DESIGN.md).

Real-source candidates and their approval gate are documented in [SOURCE_REVIEW.md](SOURCE_REVIEW.md).
The approved PDPC review record is [SOURCE_REVIEW_DRAFT.md](SOURCE_REVIEW_DRAFT.md), and public
attribution is recorded in [SOURCE_NOTICES.md](SOURCE_NOTICES.md).

## Project map

```text
models -> sources/search -> llm/review -> service -> MCP or HTTP
```

- `src/legal_gateway/models.py` — typed contracts and bounds.
- `src/legal_gateway/sources.py` — authoritative SQLite registry.
- `src/legal_gateway/search.py` — filtered FTS5 and hybrid retrieval.
- `src/legal_gateway/review.py` — deterministic evidence comparison.
- `src/legal_gateway/service.py` — shared application path.
- `src/legal_gateway/mcp_server.py` — local read-only MCP transport.
- `src/legal_gateway/api.py` — thin read-only HTTP transport.
- `tools/evaluate.py` — deterministic seed evaluation.
- `tools/security_check.py` — tracked-file secret and ignore checks.

## Honest limits

The project does not yet claim legal correctness, production security, complete evaluation coverage,
real-source authority, provider reliability, rate limiting, HTTPS, durable identity, or deployment
readiness. Those are separate human-reviewed loops.
