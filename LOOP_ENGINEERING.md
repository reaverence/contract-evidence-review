# Loop Engineering Pilot

## Status

- Status: adopted for project development and evaluation
- Scope: build, test, inspect, improve, and document one bounded slice at a time
- Not scope: autonomous legal decisions, unrestricted agent behavior, or indefinite retries

## What it means here

Loop engineering is the design of the work loop around an AI coding agent. The loop gives the agent
a goal, lets it take a small action, shows it the real result, and decides whether to adjust or stop.

```text
goal
  -> action
  -> observation
  -> adjustment
  -> verification
  -> stop or next bounded iteration
```

The agent is not allowed to declare success based only on its own explanation. Tests, evaluation
results, source checks, and human review provide the stopping evidence.

## Our development loop

For each implementation slice:

1. State one concrete hypothesis and the files allowed to change.
2. Read the relevant architecture, decision, source, and test context.
3. Make the smallest coherent change.
4. Run the narrowest useful test first, then the required broader checks.
5. Inspect the output, failure, diff, and documentation drift.
6. Adjust only when the observation identifies a specific problem.
7. Record the result and evidence in a test report or `DECISIONS.md`.
8. Stop when the acceptance criteria pass, or hand the decision back to Ren.

## Code rules are acceptance criteria

`CODE_STYLE.md` is part of the definition of done for every code change. The loop must check that
the change:

- uses explicit names and straightforward Python;
- keeps one responsibility per module and one obvious service path;
- keeps side effects at visible boundaries;
- returns typed, structured data instead of hidden string protocols;
- keeps retrieval, model calls, evidence checks, and transport ownership separate;
- documents public functions, important failure behavior, and non-obvious decisions;
- adds complexity only when a measured problem, security boundary, or ownership boundary requires
  it.

The loop can run Ruff, tests, and `tools/code_map.py` to provide evidence. The code map is an
explanation aid, not an automatic quality judge. A human still reviews whether the code is easy to
read and defend.

## First project loop

The first loop will prove one end-to-end review using synthetic data:

```text
synthetic contract
  -> retrieve allow-listed authority passages
  -> LLM extraction call
  -> typed and deterministic checks
  -> accepted evidence only
  -> LLM explanation call when evidence exists
  -> citation/status validation
  -> structured review result
```

The loop must show both a supported case and an insufficient-evidence case before we expand the
workflow.

## Verification gates

- Schema validation: model output matches typed contracts.
- Evidence validation: every citation points to retrieved, allowed passages.
- Domain validation: jurisdiction, source kind, version, and effective date match the request.
- Regression evaluation: reviewed cases retain their expected status and citations.
- Security checks: malicious source instructions, unauthorized IDs, secrets, and sensitive logs are
  rejected or absent.
- Human gate: architecture changes, new jurisdictions, new legal sources, deployment, and final
  product claims require review.

## Runtime loop boundary

The legal gateway is a bounded pipeline, not a self-directed legal agent. It uses two named LLM
operations: obligation extraction and review explanation. An invalid structured response may get one
repair attempt. After that, the service returns a clear failure or human-review result.

The model cannot choose its own tools, expand the source scope, change jurisdiction, approve a
contract, or decide that it is finished because its answer sounds confident. Search candidates are
not evidence until the deterministic comparison accepts them; when none pass, the model explanation
call is skipped and the gateway returns a fixed evidence-gap explanation.

## Stop rules

Stop the iteration when:

- the focused tests pass;
- the relevant evaluation cases pass their current threshold;
- the diff is understandable and within scope;
- documentation matches the code;
- no unresolved security or evidence-integrity issue remains.

Stop and ask for a decision when the work needs a new data source, jurisdiction, external service,
material dependency, production deployment, or a changed legal boundary.

## Autonomous build experiment

The first autonomous run targets a local, bounded MVP using synthetic documents and reviewed
fixtures. It may:

- create and edit project files inside this project;
- run tests, linters, code mapping, security checks, and local smoke checks;
- repair failures when the observation identifies a concrete cause;
- update implementation documentation and dated decisions.

It must not:

- commit, push, publish, or deploy;
- add private documents or unreviewed legal sources;
- add a new jurisdiction or silently change an architecture decision;
- weaken tests, hide failures, or treat an LLM response as legal authority;
- retry the same failure indefinitely.

The run proceeds in small stages:

1. scaffold the local project and typed contracts;
2. prove ingestion and evidence retrieval with synthetic fixtures;
3. prove the two-call review workflow with a fake model and deterministic checks;
4. add the read-only API/MCP boundary;
5. run evaluation, security, code-quality, and documentation checks;
6. stop for human review before provider credentials, new sources, or deployment.

Each stage must leave an evidence note containing the goal, changed files, commands, results,
remaining risks, and the next stop condition. Three repeated attempts at the same unresolved failure
are enough to stop and hand the decision back to Ren.

## Git checkpoint rule

Create one local commit after each loop or stage that is complete and verified. A failed attempt is
fixed before it is committed; noisy intermediate retries do not become separate commits. If a loop
changes no files, it needs no commit.

Before each checkpoint commit:

- run the available focused tests and checks;
- inspect the staged file list and diff summary;
- confirm no secrets, private documents, caches, or generated noise are included;
- include the loop evidence note;
- use a message that names the verified stage.

Commits are rollback and learning checkpoints, not proof that the system is legally correct. Never
push or deploy as part of this loop without a separate explicit decision.

## Anti-patterns

- repeating the same prompt without changing the hypothesis;
- treating an HTTP 200 or fluent answer as proof;
- weakening tests to make the loop pass;
- allowing the model to validate its own legal conclusion;
- hiding multiple retries inside a generic agent framework;
- changing unrelated files during a focused iteration;
- committing or publishing without explicit approval.
