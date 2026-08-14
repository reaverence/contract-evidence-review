# Code Style and Implementation Guide

## Status

This is a living project rule. Update it when a better pattern is proven by a real test,
failure, review, or maintenance problem. Do not update it only because a pattern is popular.

The goal is code that a developer can read from the request to the result without learning a
framework-specific architecture first.

## Core rule

Write boring, explicit Python:

- prefer a clear function over a clever abstraction;
- prefer full names such as `document_id` and `source_passage` over abbreviations;
- keep one responsibility per module;
- keep one obvious service path for CLI, HTTP, MCP, and evaluation;
- keep side effects at visible boundaries;
- return structured data instead of loosely formatted strings;
- make unsupported, missing, stale, or conflicting evidence visible;
- add complexity only when a measured problem or security boundary requires it.

The code should be easy to explain in this order:

```text
request
  -> validation
  -> document loading
  -> evidence search
  -> obligation extraction
  -> evidence validation
  -> structured result
```

## Initial file shape

Start with these focused modules. Do not split them further until a file becomes difficult to
read, test, or own.

```text
src/legal_gateway/
  config.py       # settings and environment parsing
  models.py       # Pydantic request/result models only
  sources.py      # load allow-listed documents and passages
  search.py       # filtered SQLite/FTS5 search; semantic search may live here later
  llm.py          # one model-provider adapter; no legal workflow logic
  review.py       # obligation extraction, comparison, citations, and refusal checks
  service.py      # the main application workflow
  api.py          # thin HTTP boundary
  mcp_server.py   # thin MCP boundary

tools/
  ingest_sources.py  # offline source preparation and SQLite index creation
```

Future files such as `semantic.py`, `guardrails.py`, or `retrieval.py` must earn their place
through a real readability, testing, or ownership problem. The architecture document may
describe future boundaries, but the first implementation should not create empty layers.

## Module rules

### `models.py`

Own the data contracts that cross module boundaries:

- `ReviewRequest`;
- `SourceDocument`;
- `Passage`;
- `Obligation`;
- `Finding`;
- `ReviewResult`.

Use Pydantic models at API, MCP, and persistence boundaries. Use normal typed values for small
internal calculations. Do not put database queries, prompts, or business decisions here.

### `sources.py`

Load only allow-listed document IDs and source IDs. Preserve source metadata with every
passage. This module may read SQLite, but it must not call the model or decide whether a legal
finding is supported.

### `search.py`

Own search and ranking only. Apply jurisdiction, source, version, and date filters before
ranking. Every returned passage must keep its source ID, passage ID, locator, and metadata.

Start with SQLite FTS5. Add semantic retrieval behind this same module only when evaluation
shows that exact search misses important paraphrases.

### `llm.py`

Keep one small adapter around the selected model client. It should accept a prepared prompt and
return model text or a clear provider error. It must not load documents, choose citations, or
decide that a finding is legally supported.

Use a fake model client in normal tests. Do not make the test suite depend on a live model.

Keep the first workflow to two explicit operations:

1. `extract_obligations`: candidate contract obligations plus contract passage IDs;
2. `explain_review`: evidence-bounded wording and human-review questions.

Do not hide these calls inside a generic agent framework. `review.py` must validate the first
result before preparing the second prompt. Python owns comparison, citation validation, dates,
jurisdiction, final statuses, and refusal behavior. A failed structured response gets at most one
repair attempt before the service returns a clear failure or human-review result.

### `review.py`

Own the legal-workflow reasoning boundary:

1. prepare the evidence-bounded prompt;
2. extract structured obligations and findings;
3. check that citations point to retrieved passages;
4. preserve conditions, exceptions, dates, and scope;
5. downgrade or refuse unsupported results;
6. mark the result as human review support, not legal advice.

This module may call `llm.py`, but deterministic checks must remain in Python code rather than
being left entirely to the prompt.

### `service.py`

Own orchestration, not detailed business rules:

```python
def review_document(request, *, database_path, model_client):
    validate_request(request)
    document = sources.load_document(database_path, request.document_id)
    evidence = search.find_evidence(
        database_path,
        request.requirement,
        request.jurisdiction,
        request.as_of_date,
    )
    draft = review.create_review(document, evidence, model_client)
    return review.validate_result(draft, evidence)
```

The important teaching path is caller -> callee -> returned value -> receiving variable ->
final result. Keep that path visible.

### `api.py` and `mcp_server.py`

These files translate transport input into `ReviewRequest`, call `service.py`, and serialize
`ReviewResult`. They must not contain a second retrieval path, prompt, legal rule, or source
loader.

The MCP server exposes read-only tools. Its stdout must remain protocol-only; diagnostic logs
go to stderr.

### `tools/ingest_sources.py`

Ingestion is offline and explicit. It creates source snapshots, metadata, hashes, passages,
and the SQLite FTS5 index. Runtime requests must not silently fetch or rebuild legal sources.

## Syntax and naming

- Use standard Python formatting and type annotations on public functions.
- Keep functions short enough that their input, main action, and output are visible together.
- Use guard clauses for invalid input and refusal conditions.
- Prefer one return shape per function.
- Use keyword-only arguments when a function has several same-type values.
- Avoid nested functions unless they make a small local transformation clearer.
- Avoid module-level mutable state except for intentionally shared read-only settings or a
  clearly documented process-local metric.
- Use comments to explain why a rule exists, not what the next line obviously does.
- Keep prompts in named functions or small template constants, not scattered across routes.

Good names:

```python
evidence = search.find_evidence(request.requirement, request.jurisdiction)
result = review.validate_result(draft, evidence)
```

Poor names:

```python
x = get_stuff(q, scope)
y = check(x, z)
```

## Side effects and errors

Make side effects obvious:

- SQLite reads belong in `sources.py` and `search.py`;
- model calls belong in `llm.py`;
- logs belong at the service or transport boundary;
- writes belong in the offline ingestion tool;
- API/MCP serialization belongs at the transport boundary.

Use simple, meaningful error categories at first:

- `ValueError` for invalid request values;
- `LookupError` for unknown or disallowed IDs;
- `TimeoutError` for provider or dependency timeouts;
- a small project-specific exception only when the API must map a repeated error category to
  a stable response.

Do not catch `Exception` deep inside the workflow. Catch expected errors where they can be
handled; catch unexpected errors once at the outer boundary for safe logging and a generic
response.

## Comprehension map

`tools/code_map.py` is a small static inventory tool for reducing AI-generated code opacity.
It parses Python with the standard-library `ast` module and does not import or execute the
target code.

Run it against a source tree:

```powershell
uv run python tools\code_map.py --src src --output CODE_MAP.md
```

The report shows detected modules, imports, classes, functions, line spans, annotations,
docstrings, tags, and syntactically detected calls. It must always state that it is incomplete.

Rules for this tool:

- use it as an explanation aid, not as a correctness score;
- let syntax identify functions and classes automatically;
- use docstring tags only for intent or role, such as `[SERVICE]` or `[SEARCH]`;
- do not tag every local variable;
- do not execute imports, model calls, or application code while inspecting;
- do not make the application depend on the map at runtime;
- do not commit a generated map as proof unless it is regenerated and reviewed with the code.

This is a project-local pilot. Promote it to a shared Workshop tool only after it proves useful
on a real project and its limitations are understood.

## Day-one tool standard

Use the following from the beginning because each one protects a real project need:

| Tool | Why it is included | What it must not become |
|---|---|---|
| Python 3.12 | clear, supported implementation baseline | an excuse for clever language features |
| `uv` + `pyproject.toml` + `uv.lock` | reproducible environments and simple commands | application architecture |
| Pydantic | typed request and result validation | a model layer full of business logic |
| SQLite + FTS5 | durable provenance registry and explainable exact search | a fake distributed database |
| FastAPI + Uvicorn | small protected HTTP boundary and health endpoint | business logic inside routes |
| Official MCP Python SDK | real agent/tool integration | a replacement for the service layer |
| One OpenAI-compatible model client | one provider boundary for generation | several provider SDKs installed speculatively |
| pytest | readable unit, integration, security, and regression tests | proof that live model output is correct |
| Ruff | one formatter/linter with a small, consistent configuration | a wall of style rules nobody understands |
| GitHub Actions | repeatable checks on every change | a deployment system before the app works |
| `pip-audit` and secret scanning | catch dependency and secret mistakes early | a substitute for threat modeling |

Use these only when their trigger appears:

- Chroma and `sentence-transformers`: after an evaluation baseline proves an exact-search
  recall gap;
- Docker: once the local service and smoke checks work;
- Trivy: when Docker images exist;
- Ollama or a second provider SDK: only if local/offline testing is an actual requirement;
- MLflow: only when experiment comparison becomes difficult to track with simple retained
  evaluation artifacts;
- queues, workers, managed databases, authentication accounts, and microservices: only after
  a concrete scale, isolation, or operational requirement is measured.

## Testing shape

Tests should mirror the code path:

```text
test_sources.py   -> IDs, metadata, versions, allow-listing
test_search.py    -> filters, exact matches, ranking, no cross-jurisdiction leakage
test_review.py    -> fields, conditions, citations, refusal rules
test_service.py   -> one end-to-end workflow with a fake model
test_api.py       -> validation, auth, status codes, safe errors
test_mcp.py       -> real initialize plus real tool call
```

The normal test suite must be deterministic. Live provider calls belong in a separately named
smoke or evaluation command with explicit cost and network behavior.

## Change rule

When a better way is found, update this file and record the reason in `DECISIONS.md`:

1. describe the problem or evidence;
2. show the simpler pattern that was tried;
3. explain why the new pattern is better;
4. add or update a test or operational check;
5. update the architecture diagram or module table if ownership changed.

The code, tests, architecture, and this guide should describe the same system. If they disagree,
the implementation is not finished until the disagreement is resolved.
