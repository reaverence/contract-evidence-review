# Project Mechanics

- Read `README.md`, `ARCHITECTURE.md`, `SECURITY.md`, and `LOOP_ENGINEERING.md` before changing
  the project boundary.
- Keep modules focused and transports thin. Business logic belongs in `service.py`, `search.py`,
  and `review.py`, not in MCP or HTTP routes.
- Use synthetic or reviewed public fixtures only. Never commit secrets, private documents, runtime
  databases, indexes, model caches, or provider credentials.
- Run tests, Ruff, the deterministic evaluation, and the repository security check before a loop
  checkpoint. Run `pip-audit` when dependencies change.
- Keep Chroma local-only unless a new security decision explicitly changes that boundary.
- All tools and endpoints are read-only until a separate design and authorization review.
