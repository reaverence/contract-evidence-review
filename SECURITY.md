# Security Notes

This project is a local portfolio prototype for evidence-grounded document review. It is not a
production legal service and it must not be used to make an unsupervised legal decision.

## Current Stage 3 boundary

- Chroma is used only through `PersistentClient` in a local process.
- The project does not start or expose a Chroma HTTP server.
- The embedding model is the approved `all-MiniLM-L6-v2` model or an existing local model
  directory. Arbitrary remote model identifiers are rejected.
- `trust_remote_code=False` is passed explicitly to the sentence-transformers embedding adapter.
- SQLite remains the authoritative source registry; Chroma is a derived retrieval index.
- Only reviewed synthetic fixtures and the approved public snapshot are indexed as authority.
- Runtime databases, indexes, model caches, and audit caches are ignored by Git.
- Provider credentials are read from environment variables only and are never included in prompts,
  logs, source snapshots, or manifests.

## Dependency finding

On 2026-08-15, `pip-audit` reported `chromadb 1.5.9` for `CVE-2026-45829` /
`GHSA-f4j7-r4q5-qw2c`. The audit reported no fixed version. The advisory describes a critical
pre-authentication code-injection path involving a malicious model repository and
`trust_remote_code=true` in a Chroma API endpoint.

This local prototype does not expose that endpoint and explicitly disables remote code execution,
but the dependency remains flagged. These mitigations reduce the current local exposure; they do
not make the dependency clean or suitable for deployment.

## Current risk acceptance

Ren accepts this residual dependency risk for the local portfolio demo only. This acceptance does
not authorize a public Chroma server, real sensitive data, production deployment, or a claim that
the dependency audit is clean.

## Promotion gate

Do not deploy or advertise the Chroma path as production-ready. Before that boundary changes, one
of these decisions must be recorded in `DECISIONS.md`:

1. upgrade to a patched and re-audited Chroma release;
2. replace Chroma with a reviewed alternative; or
3. explicitly accept the residual risk for a narrowly scoped local demo after human review.

## Checks for each loop

Run the focused tests, Ruff, and `pip-audit`. A passing test suite does not override a dependency
vulnerability. New sources, real personal data, provider credentials, network exposure, and
deployment require a separate human review.

The repository also provides `tools/security_check.py`, which scans tracked files for common secret
patterns and verifies that `.env` files and runtime artifacts are ignored. It does not replace a
secret scanner, dependency audit, or deployment review.

## Logging status

The current MVP does not log full request bodies, prompts, contract text, secrets, or generated
content. Uploaded text is held only in an in-memory review store for the request and is not written
to the source registry or Chroma. MCP stdout remains reserved for protocol messages. Request IDs, latency metrics, durable
audit events, and production log retention are not implemented yet; they belong to the operations
and deployment loops.
