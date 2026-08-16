# Project Decisions

This is the dated record of why the project is shaped this way. When a better pattern is
proven, add a new entry instead of silently rewriting the old decision.

## 2026-08-14 - Use explicit modules and earned dependencies

### Decision

Start with one Python process and a small set of focused modules:

```text
models -> sources/search -> llm/review -> service -> API or MCP
```

Use SQLite FTS5 for the first retrieval baseline. Keep semantic retrieval, Docker, MLflow,
additional model providers, queues, and managed databases behind explicit evaluation or
operational triggers.

Use `uv`, `pyproject.toml`, and `uv.lock` for the project environment, with Pydantic, FastAPI,
the official MCP SDK, pytest, Ruff, and early dependency/secret checks.

### Why

The project must be easy to read and defend while still demonstrating professional habits:
typed boundaries, reproducible dependencies, tests, security checks, an HTTP boundary, and a
real MCP tool. SQLite is sufficient to prove provenance, filtering, citations, and refusal
behavior before semantic retrieval adds another failure surface.

### Alternatives rejected

- creating one file for every conceptual stage before the code exists;
- installing multiple model and vector-store clients speculatively;
- starting with a generic agent framework or microservice layout;
- using a live model as the only test dependency;
- making Chroma mandatory before an exact-search baseline exists.

### Review trigger

Reconsider this decision only when a test, evaluation result, security boundary, deployment
requirement, or repeated maintenance problem shows that the simpler design is insufficient.

## 2026-08-14 - Add a static comprehension-map pilot

### Decision

Add `tools/code_map.py` as a small standard-library-only tool. It parses Python source with
`ast` and reports modules, imports, classes, functions, annotations, docstrings, tags, and
syntactically detected calls.

### Why

AI-generated code can be locally plausible but difficult to understand as a system. A generated
inventory gives Ren a quick map of the code before reading each function in detail and creates a
repeatable teaching aid.

### Challenge result and limits

The idea passes only as an explanation aid. It does not prove correctness, understand legal
meaning, provide a complete runtime call graph, or replace tests and human review. It must not
become an AI judge, an application dependency, or a mandatory quality score.

### Review trigger

Keep it project-local until it helps on real source code. Promote it to a shared Workshop tool
only after a measured benefit and a clear handling strategy for stale or incomplete reports.

## 2026-08-14 - Keep Philippine legal material jurisdiction-separated

### Decision

Add `LEGAL_DOMAIN_REVIEWER_PHILIPPINES.md` as a separate learning and jurisdiction-isolation
reference. Do not add its material to the Singapore runtime corpus or claim Philippine workflow
support yet.

### Why

Philippine material is useful for domain study and for testing that Singapore retrieval does not
cross jurisdiction boundaries. Mixing it into an unfiltered legal index would create a serious
wrong-jurisdiction failure mode that a fluent model could hide.

### Source boundary

The document uses official or primary-source starting points from the Philippine Supreme Court
E-Library and National Privacy Commission. Each source must still be rechecked for current
status, exact version, scope, and legal effect before ingestion or use.

### Activation trigger

Support Philippine workflow only after a separate source review, explicit product decision,
PH-specific evaluation cases, and a human review boundary are approved.

## 2026-08-14 - Use two bounded LLM calls

### Decision

Use one LLM call to extract candidate obligations and a second LLM call to explain validated
findings. Keep retrieval, comparison, citation checks, status assignment, and refusal behavior in
Python.

### Why

The model is useful for language understanding and clear explanations, but it must not be the
authority for legal support. Two named calls are easier to test, inspect, cost, and explain than a
single prompt that silently performs every stage.

### Boundary

Allow at most one repair attempt for invalid structured output. Do not add an open-ended agent loop
to the legal review runtime.

## 2026-08-14 - Pilot loop engineering for project development

### Decision

Use a repeatable goal -> action -> observation -> adjustment -> verification -> stop loop for
building and evaluating the project. Record the loop rules in `LOOP_ENGINEERING.md`.

### Why

This lets the agent iterate against real tests and evaluation evidence instead of producing a large
unverified change. It also keeps Ren in control through explicit review gates.

### Boundary

Loop engineering is a development workflow here, not permission for the product to make autonomous
legal decisions or run indefinitely.

## 2026-08-14 - Run a bounded autonomous build pilot

### Decision

Allow the agent to implement the local MVP in staged loops, with tests, security checks,
documentation checks, explicit stop conditions, and human gates.

### Boundary

The pilot may edit project files and run local checks, but may not commit, push, deploy, add private
or unreviewed legal material, change jurisdiction scope, weaken checks, or make final legal claims.
Provider credentials, new sources, and deployment remain human decisions.

## 2026-08-14 - Commit verified loop checkpoints

### Decision

Use one local commit for each completed and verified loop or stage. Do not commit failed retries,
cache files, secrets, private documents, or unrelated Workshop changes.

### Why

Checkpoint commits make autonomous progress reviewable and reversible without polluting history with
every intermediate attempt. The project needs its own repository because the Workshop parent contains
unrelated user changes.

### Boundary

Checkpointing never includes pushing, deployment, or a claim that the legal workflow is correct.

## 2026-08-15 - Use structured synthetic snapshots for Stage 2 ingestion

### Decision

Represent the first local corpus as one JSON snapshot per source. Ingestion validates the source,
computes passage and content hashes, enforces the Singapore-only corpus boundary, writes a persistent
SQLite/FTS5 database, and emits a manifest.

### Why

The format is easy to inspect, diff, test, and rebuild. Refusing existing database or manifest paths
prevents an autonomous loop from silently overwriting a runtime artifact.

### Boundary

The fixtures are not legal authority. Real sources require separate authority, usage, version,
effective-date, and evaluation review before ingestion.

## 2026-08-15 - Accept a local-only Chroma exception for the demo

### Decision

Accept Chroma for this local portfolio demo behind a narrow experimental boundary. Do not run a
Chroma server, expose a Chroma HTTP endpoint, or present the semantic index as production-ready
while the current dependency has no patched release in the security audit.

### Mitigations

Use `PersistentClient` only, allow the approved embedding model or an existing local model
directory, and pass `trust_remote_code=False` explicitly. SQLite remains the source registry and
synthetic fixtures remain the only indexed corpus.

### Boundary

Ren reviewed and accepted the residual risk for local development and demonstration. Stage 3 is
complete for the local demo, but the production/deployment gate remains open until we either
upgrade to an audited patched Chroma release or replace the semantic-store dependency.

## 2026-08-15 - Start serving with local stdio MCP

### Decision

Expose the existing `ReviewService` through a local stdio MCP server before adding HTTP serving.
Implement only `search_authorities` and `review_document_against_requirement` in the first serving
loop.

### Why

The MCP boundary demonstrates a real tool call while keeping the transport local, read-only, and
easy to test. A shared service prevents the transport from growing a second retrieval or review
implementation.

### Boundary

The server accepts no uploads, writes, arbitrary paths, or contract sources as authority targets.
The runtime uses an explicit unconfigured-model error until a provider adapter is separately
reviewed. HTTP, authentication, and deployment are later loops.

## 2026-08-15 - Use a small deterministic evaluation gate

### Decision

Use a six-case synthetic seed evaluation and repository security check as the Stage 5 baseline.
Require every seed case to pass before checkpointing, while explicitly withholding production or
legal-accuracy claims until the larger reviewed golden set exists.

### Why

A small executable regression set gives the project a measurable feedback loop without inventing
unreviewed legal expectations. The security check catches accidental secrets and ignored-runtime
drift before changes enter Git.

### Boundary

The seed set is not a substitute for domain review, a 30-case golden set, dependency auditing,
provider testing, or deployment security review.

## 2026-08-15 - Add a thin protected HTTP boundary

### Decision

Expose `/health`, `/review`, and `/sources/{source_id}` through FastAPI. Keep the routes read-only
and route review requests through the same `ReviewService` used by MCP.

### Why

This proves a conventional application boundary without creating a second business-logic path.
An optional API key protects review and source routes, and the executable refuses non-localhost
binding without a key.

### Boundary

This is a local demo interface, not a production security boundary. HTTPS, durable identity,
rate limiting, metrics, and deployment remain separate decisions.

## 2026-08-15 - Add a provider-neutral LLM adapter and source promotion gate

### Decision

Add an environment-backed OpenAI-compatible model adapter with mock transport tests, and require
explicit review metadata before real Singapore legislation or guidance can be ingested.

### Why

This creates a usable provider boundary without choosing a vendor or committing credentials, while
the source gate prevents an official URL from silently becoming an approved legal corpus.

### Boundary

The default runtime remains unconfigured until `--llm-provider openai-compatible` is selected with
local environment settings. Candidate URLs are metadata-only. Real source snapshots, provider
credentials, new jurisdictions, and deployment remain human-gated.

## 2026-08-15 - Start local provider testing with qwen2.5:3b

### Decision

Use the locally available Ollama model `qwen2.5:3b` for the first real provider smoke test. Keep
`qwen3:4b` available for a later measured comparison.

### Why

The adapter successfully received `READY` from `qwen2.5:3b`. The first `qwen3:4b` request did not
finish within the current 30-second timeout, so the smaller model is the only one verified through
our real adapter in this loop.

### Boundary

This does not make qwen2.5:3b the permanently best model. We still need a small quality, latency,
JSON-format, and refusal evaluation before using an LLM with approved legal passages. The provider
remains opt-in and no legal source text was sent during the smoke test.

## 2026-08-15 - Approve one PDPC source for the public educational demo

### Decision

Add the unchanged PDPC Advisory Guidelines on Key Concepts in the PDPA as the first approved real
source. Preserve the official PDF, its SHA-256, page locators, attribution notice, and terms link.

### Why

The PDPC Terms and Conditions permit informational and educational use under stated conditions. The
project is a non-commercial portfolio demo, and the repository now includes the required source
notice and no-endorsement boundary.

### Boundary

This is a source-use decision for this demo, not a claim of legal correctness or PDPC endorsement.
The source remains Singapore-scoped, page-level retrieval is citeable, and the model runs locally.
Any commercial use, hosted source-text processing, or additional jurisdiction needs a separate review.

## 2026-08-15 - Require action-and-object overlap for deterministic support

### Decision

Mark a finding as supported only when a retrieved authority passage contains meaningful terms from
both the obligation action and object. Ignore generic terms such as `customer`, `vendor`, and
`organisation` during this comparison.

### Why

The first real Qwen end-to-end run exposed a false positive: an unrelated records obligation matched
an authority page only through generic or incidental words. The stricter rule prefers `incomplete`
over an unsupported claim and is covered by a regression test.

## 2026-08-15 - Make the local demo reproducible with one safe entry point

### Decision

Use `tools/run_demo.py` to build an ignored runtime from an explicit source allow-list, build the
local Chroma index, and run HTTP/MCP smoke checks with local Qwen. Replacing the default runtime
requires an explicit `--rebuild` flag.

### Why

The portfolio demo should be explainable from a fresh checkout: one command should show ingestion,
semantic retrieval, model extraction, deterministic comparison, explanation, citations, and refusal
boundaries. An allow-list prevents unrelated files from entering the demo corpus, and the explicit
rebuild flag prevents accidental runtime replacement.

### Boundary

The runtime remains local-only and read-only. The builder does not accept arbitrary corpus paths,
upload documents, expose Chroma, or turn the gateway into an autonomous legal agent.

## 2026-08-15 - Keep qwen2.5:3b as the local demo baseline

### Decision

Keep the installed Ollama model `qwen2.5:3b` as the default for the local demo. Do not switch to a
larger or newer model based on model names alone.

### Evidence

The same two complete review cases passed with `qwen2.5:3b` and `qwen3:1.7b`. Qwen 2.5 was faster
on the supported case. `qwen3:4b` returned empty content to the current adapter, and `phi4-mini`
returned invalid obligation JSON. The detailed measurements are in the Stage 8 loop record.

### Boundary

This is a compatibility and latency decision for a two-case local demo, not a legal-quality or
general model-capability ranking. A future provider-specific output-format loop needs its own
evaluation before revisiting the default.

## 2026-08-15 - Add a thin browser client over the existing API

### Decision

Add a plain HTML, CSS, and JavaScript browser client served by FastAPI. It uses the existing
read-only `/sources` and `/review` endpoints and renders obligations, findings, citations,
accepted authority evidence, explanations, and the raw structured response.

### Why

The backend was usable through JSON, but a person could not easily inspect the evidence and decide
whether the result made sense. A small browser view makes the actual RAG output visible without
adding a frontend framework or duplicating business logic.

### Boundary

The page is local-only for the demo, keeps the API key in browser memory, and supports only
allow-listed synthetic contract selection. It has no uploads, accounts, chat history, writes, or
legal decision automation.

## 2026-08-15 - Keep retrieval candidates separate from accepted evidence

### Decision

Treat FTS and Chroma results as retrieval candidates only. Run the deterministic obligation
comparison first, return only passages referenced by a supported finding, and send only those
passages to the explanation model. If no passage is accepted, skip the explanation model and return
a fixed evidence-gap explanation.

### Why

Semantic similarity is useful for recall but does not prove that a passage supports an obligation.
The local browser exposed that distinction: an unrelated PDPC candidate could otherwise be shown as
retrieved authority and discussed by the model for an incomplete requirement. The new boundary is
document-agnostic and preserves the existing two-call design when real evidence exists.

### Boundary

This is an evidence-integrity guard, not a legal correctness claim. The deterministic comparison is
still intentionally conservative and lexical; it does not establish compliance, validity,
enforceability, breach, or formal admissibility.

## 2026-08-15 - Add a provenance-focused evidence audit panel

### Decision

Return accepted authority passages, their source metadata, and a separate audit record for every
retrieval candidate. Candidate audit records identify whether a candidate became evidence and why,
but omit rejected candidate text from the review response.

### Why

The browser needed to show how the system reached a result without making retrieval similarity look
like legal support. Source authority, URL, version, effective dates, retrieval time, and hashes let
a human inspect provenance; separate candidate metadata makes the deterministic evidence boundary
visible.

### Boundary

This improves inspectability, not legal correctness. It does not add uploads, broader jurisdiction,
automatic legal conclusions, or a general-purpose audit-log service.

## 2026-08-16 - Use one deterministic evaluation report for CLI and browser

### Decision

Move the synthetic evaluator into `legal_gateway.evaluation` and use the same report builder from
the CLI, protected `/evaluation` route, and browser dashboard. Expand the seed set to 20 cases and
report category-level pass/fail counts plus review evidence-boundary counts.

### Why

The project needed measurable regression evidence before adding document uploads. A fresh in-memory
corpus and fake model make failures attributable to retrieval, scope, comparison, or API behavior
instead of provider drift. The shared report prevents the command line and browser from measuring
different cases.

### Boundary

The report is a regression signal over synthetic fixtures, not a legal-quality, model-quality, or
production-readiness score. No LLM judge, provider call, source mutation, or persistent evaluation
history is added.

## 2026-08-16 - Add a bounded ephemeral text upload

### Decision

Allow the local browser to submit one `.txt` or `.md` document as bounded text to a protected
`/review-upload` endpoint. The service creates a temporary in-memory source registry containing the
existing authority records plus the uploaded document, then calls the same `review_document` path.

### Why

The selector-only demo could not show the workflow with a user's own document. A small upload path
makes the result useful to inspect while preserving the project's read-only and local-only scope.

### Boundary

The server accepts no file path and does not persist, log, embed, or expose the uploaded document as
authority. The browser and Pydantic model enforce a 100 KB limit, while the service also validates
UTF-8 size, filename suffix, path characters, and null bytes. PDF/DOCX extraction, accounts,
multi-document history, and public deployment remain separate decisions.

## 2026-08-16 - Tighten evidence matching and make citations inspectable

### Decision

Require an authority passage to contain all normalized object terms plus at least one
action-specific term before accepting it as evidence. In the browser, display accepted passages as
numbered citations with a short preview and collapsible full text; display retrieval candidates as
candidate metadata with an explicit distinction between retrieved-only and accepted evidence.

### Why

The first upload review showed the same broad semantic candidates being cited for multiple different
obligations. Raw passage IDs and full PDF-page chunks also made the citation section difficult to
inspect. A visual cleanup alone would hide an evidence-selection problem, so the deterministic gate
and the presentation were corrected together.

### Boundary

This remains a conservative lexical guardrail, not legal reasoning or a relevance guarantee. A
semantic candidate is still only a candidate; the numbered citation is the accepted stored passage.

## 2026-08-16 - Make extraction requirement-aware for realistic documents

### Decision

Pass the user's requirement text into the LLM extraction call and ask it to return only contract
obligations relevant to that requirement. The local smoke and benchmark checks now handle multiple
findings instead of assuming a one-clause document, and the browser shows an incomplete overall
status when any extracted obligation still lacks accepted evidence. Before the call, select at most
12 contract passages with meaningful requirement-term overlap, preserving their original order.

### Why

The original one-clause fixture hid a workflow problem: the model extracted the first obligations
from a multi-section contract even when the user asked about a later security clause. A realistic
contract made that failure visible. Requirement-aware extraction keeps the workflow focused while
leaving the deterministic evidence gate responsible for support decisions.

### Boundary

The requirement is a relevance hint, not legal interpretation. The model may still miss or
misclassify an obligation, so a deterministic action/object term-overlap gate marks an obviously
unrelated model result incomplete while preserving it in the audit trail. The review remains
evidence-grounded, conservative, and subject to human review. A passage outside the bounded
extraction set is not cited by the extraction call in this first implementation.
