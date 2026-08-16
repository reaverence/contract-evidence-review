# Local Demo Runbook

This runbook is for the bounded local portfolio demo. It is not a deployment guide and it does
not authorize real client documents, public access, or legal decisions.

## 1. Prerequisites

- Windows PowerShell opened in the project directory.
- The project environment already created by `uv sync`.
- Ollama running locally with the verified `qwen2.5:3b` model for the complete demo.
- No private documents, credentials, or unreviewed legal sources in the project directory.

If only the deterministic path is needed, Ollama is not required. The test suite and evaluation
use a fake model and do not make provider calls.

## 2. Deterministic checks first

```powershell
$env:PYTHONPATH = (Resolve-Path -LiteralPath 'src').Path
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check src tests tools
.\.venv\Scripts\python.exe tools\evaluate.py
.\.venv\Scripts\python.exe tools\security_check.py
```

The expected evaluation result is 30/30. The dependency audit is a separate gate and currently
reports the documented local-only Chroma advisory.

## 3. Start the complete local demo

```powershell
$env:PYTHONPATH = (Resolve-Path -LiteralPath 'src').Path
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.\.venv\Scripts\python.exe tools\run_demo.py
```

The command prepares an ignored runtime under `data/runtime/demo/`, builds the SQLite registry and
local Chroma index, starts the HTTP and MCP checks, and runs supported, incomplete, authentication,
unknown-document, evaluation, and authority-scope cases through local Qwen.

Use `--rebuild` only when intentionally replacing the disposable runtime:

```powershell
.\.venv\Scripts\python.exe tools\run_demo.py --rebuild
```

## 4. Use the browser

1. Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/).
2. Enter `demo-secret` when the server was started with that API key.
3. Click **Load documents**, choose a synthetic contract, and run a review.
4. Inspect obligations, findings, accepted citations, provenance, and retrieval-only candidates.
5. Choose a local `.txt` or `.md` file to review your own text through `/review-upload`.
6. Use **Run evaluation** to display the deterministic 30-case regression dashboard.

The upload is limited to 100 KB, is held only for the current request, and is not added to the
authority registry or Chroma. PDF/DOCX, file paths, accounts, chat history, and server-side file
writes are not part of this demo.

## 5. Manual server start

When the one-command demo is not appropriate, build or reuse a runtime and start the API from the
repository directory:

```powershell
$env:PYTHONPATH = (Resolve-Path -LiteralPath 'src').Path
$env:HF_HUB_OFFLINE = '1'
$env:TRANSFORMERS_OFFLINE = '1'
.\.venv\Scripts\python.exe -m legal_gateway.api `
  --database data\runtime\demo\sources.sqlite3 `
  --index-dir data\runtime\demo\chroma `
  --model-cache-dir data\runtime\pdpc-embedding-cache `
  --llm-provider openai-compatible `
  --api-key demo-secret
```

Keep this PowerShell window running. Open the browser in a second window. Stop the server with
`Ctrl+C` in the server window.

## 6. Common failures

| Symptom | First check | Safe response |
|---|---|---|
| `src` or `.venv` not found | `Get-Location` | Change directory to the project root before setting `PYTHONPATH`. |
| `127.0.0.1 refused to connect` | Read the API window | Start the server and wait for Uvicorn to report that it is running. |
| `401 invalid or missing API key` | Browser key and server `--api-key` | Use the exact local key; it is not a provider key. |
| `review provider is unavailable` | Ollama process, model name, and endpoint variables | Start Ollama, confirm `qwen2.5:3b`, then retry. |
| Chroma `WinError 32` during rebuild | Another process owns the runtime index | Stop the old demo process or choose a separate disposable runtime; do not delete an active index. |
| upload rejected | filename and size | Use a `.txt`/`.md` file below 100 KB; no folder path is sent to the server. |

## 7. What to show a reviewer

Show one supported review, one incomplete evidence case, the provenance panel, the retrieval audit,
the uploaded-document flow, and the 30-case dashboard. Explain that the system demonstrates bounded
retrieval and evidence handling; it does not prove legal correctness or replace a lawyer.
