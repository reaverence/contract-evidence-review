# Contract Evidence Review

A bounded portfolio prototype for comparing a synthetic contract against versioned, jurisdiction-
scoped evidence. It demonstrates provenance, exact and semantic retrieval, deterministic evidence
checks, a two-operation model boundary, MCP tools, and a thin HTTP API.

This is not legal advice, a legal research product, or a production service. The demo corpus is
Singapore-scoped and contains synthetic fixtures plus one approved public guidance snapshot.

## Current status

- Stages 1–15 complete and checkpointed locally.
- Stage 10 evidence handoff guard is complete: semantic/FTS candidates are not shown or sent to
  the explanation model until deterministic checks accept them as evidence.
- Stage 11 evidence audit panel is complete: the browser separates accepted evidence, source
  provenance, and retrieval-only candidate metadata.
- Stage 12 evaluation dashboard is complete: the CLI and protected browser route use the same
  deterministic 20-case synthetic regression report.
- Stage 13 controlled document input is complete: the browser accepts bounded `.txt`/`.md` text,
  reviews it through the same service path, and discards it after the response.
- Stage 14 evaluation expansion is complete: the deterministic synthetic seed set now covers 30
  cases across support, gaps, scope, source safety, and input boundaries.
- Stage 15 local runbook and operations boundary are complete; hosting remains explicitly gated.
- The local browser demo shows obligations, findings, citations, provenance, retrieval audit,
  explanations, and the human-review boundary through the existing HTTP service.
- Chroma is accepted only for the local demo. It must not be exposed as a public Chroma service.

Historical development-loop records are kept in [docs/loops/](docs/loops/); they are not needed
to run the demo.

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

The evaluation report covers 30 deterministic synthetic cases across support, evidence gaps,
scope refusal, retrieval filtering, source safety, and input boundaries. The browser's
**Regression dashboard** displays the same report by category and case; it does not use an LLM
judge or claim legal accuracy.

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

## Run the complete local demo

The one-command demo copies only the allow-listed fixtures and approved PDPC snapshot into an
ignored runtime directory, ingests four sources, builds Chroma, and runs supported, incomplete,
authentication-refusal, unknown-document, and MCP authority-scope checks through local Qwen:

```powershell
$env:PYTHONPATH = (Resolve-Path -LiteralPath 'src').Path
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.\.venv\Scripts\python.exe tools\run_demo.py
```

Use `--rebuild` only when replacing the disposable default runtime:

```powershell
.\.venv\Scripts\python.exe tools\run_demo.py --rebuild
```

The first run creates ignored files under `data/runtime/demo/`; it does not modify source
snapshots or the repository. The demo sends source text only to the local Ollama endpoint.

## Compare the installed local models

Run the same supported and incomplete reviews through each installed Ollama model:

```powershell
$env:PYTHONPATH = (Resolve-Path -LiteralPath 'src').Path
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.\.venv\Scripts\python.exe tools\benchmark_local_models.py --timeout-seconds 120
```

The benchmark measures latency and gateway contract behavior only. It does not measure legal
quality and does not automatically change the default model. The current result keeps
`qwen2.5:3b`: it passed both cases, while `qwen3:1.7b` also passed but was slower; `qwen3:4b`
returned empty content to the adapter and `phi4-mini` returned invalid obligation JSON.

## Run the local boundaries

Start the stdio MCP server:

```powershell
.\.venv\Scripts\python.exe -m legal_gateway.mcp_server `
  --database data\runtime\demo\sources.sqlite3 `
  --index-dir data\runtime\demo\chroma `
  --model-cache-dir data\runtime\pdpc-embedding-cache `
  --llm-provider openai-compatible
```

Start the local HTTP server:

```powershell
.\.venv\Scripts\python.exe -m legal_gateway.api `
  --database data\runtime\demo\sources.sqlite3 `
  --index-dir data\runtime\demo\chroma `
  --model-cache-dir data\runtime\pdpc-embedding-cache `
  --llm-provider openai-compatible `
  --api-key demo-secret
```

Open the browser demo at [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Enter the local
`demo-secret`, click `Load documents`, choose a synthetic contract, and click `Run evidence review`.
The page displays the extracted obligation, status, reason, cited passage IDs, accepted authority
evidence text, source provenance, retrieval candidates marked as evidence or retrieval-only, model
explanation, and the raw structured response. You can also choose a local `.txt` or `.md` file;
the browser sends its text to `/review-upload`, where it is used only for that request and never
added to the authority registry or Chroma. The **Run evaluation** button displays the protected
deterministic regression report. The API key is kept only in browser memory; there are no accounts,
chat history, or server-side document writes.

The HTTP routes are documented in [HTTP_SERVING_DESIGN.md](HTTP_SERVING_DESIGN.md). The MCP tools
are documented in [SERVING_DESIGN.md](SERVING_DESIGN.md).

The reproducible local walkthrough is [DEMO_RUNBOOK.md](DEMO_RUNBOOK.md), and the local operating
boundary is [OPERATIONS.md](OPERATIONS.md).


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
- `src/legal_gateway/evaluation.py` — shared deterministic synthetic regression report.
- `src/legal_gateway/service.py` — shared application path.
- `src/legal_gateway/mcp_server.py` — local read-only MCP transport.
- `src/legal_gateway/api.py` — thin read-only HTTP transport.
- `web/index.html`, `web/app.js`, `web/styles.css` — thin local browser client.
- `tools/build_demo_runtime.py` — safe allow-listed runtime builder.
- `tools/demo_smoke.py` — HTTP and MCP boundary checks.
- `tools/benchmark_local_models.py` — same-case local model comparison.
- `tools/run_demo.py` — one-command demo entry point.
- `tools/evaluate.py` — deterministic seed evaluation.
- `tools/security_check.py` — tracked-file secret and ignore checks.

## Honest limits

The project does not claim legal correctness, production security, complete evaluation coverage,
provider reliability, rate limiting, HTTPS, durable identity, or deployment readiness. The approved
PDPC snapshot is a reviewed source-use decision for this educational demo, not proof that the
workflow reaches a legal conclusion. Those capabilities remain separate human-reviewed loops.
