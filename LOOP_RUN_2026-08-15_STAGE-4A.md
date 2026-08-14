# Loop Run — 2026-08-15 — Stage 4A

## Goal

Expose the existing review service through a small, local, read-only stdio MCP boundary.

## Changed files

- `SERVING_DESIGN.md` — transport, tools, validation, and security boundary.
- `src/legal_gateway/mcp_server.py` — thin FastMCP server and local runtime entry point.
- `src/legal_gateway/service.py` — shared authority-search service method.
- `src/legal_gateway/models.py` — bounded search/review request contracts.
- `src/legal_gateway/llm.py` — explicit unconfigured-provider failure.
- `tests/test_mcp_server.py` — real MCP client session and refusal checks.
- `pyproject.toml` and `uv.lock` — official MCP SDK dependency.

## Verification

- MCP SDK installed: `mcp 1.29.0`.
- Full tests: 14 passed.
- Ruff: passed for `src`, `tests`, and `tools`.
- Real `ClientSession` initialized against the in-memory FastMCP server.
- A real `stdio_client` launched `python -m legal_gateway.mcp_server` and called the search tool.
- Tool list contained exactly `search_authorities` and
  `review_document_against_requirement`.
- Search returned source metadata and `not_legal_advice: true`.
- Review returned a structured result and `not_legal_advice: true`.
- Unknown document and contract-as-authority requests returned MCP tool errors.

## Observation

The MCP dependency emitted one non-fatal Pydantic warning during the in-memory client test. It is
from the dependency stack, not the project code, and remains visible rather than suppressed.

## Stop condition

Stage 4A is complete and ready for a checkpoint commit. HTTP serving, authentication, and a real
LLM provider remain separate loops.
