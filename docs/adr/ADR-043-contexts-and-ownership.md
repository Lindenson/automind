# ADR-043: Five domain contexts, public APIs, data ownership

- **Status:** Accepted
- **Date:** 2026-11-30
- **Spec:** `specs/018-chat-v2` (T310; source `source-spec.md` ADR-11, §4; spec §A frozen interface, V2)

## Context

The chat package mixes six concerns in one place:
- dialog;
- identification;
- cost of ownership;
- scoring;
- report;
- i18n.

The symptoms (source §2) are:
- application code imports SQLAlchemy;
- 23 application files import `automind.acquisition` directly;
- `CaseFile` holds case data, workflow state, UI cache and attempt history together;
- `Ports` is a service locator of 20+ fields;
- the graph state has 40 flat keys.

Spec 012 added import-linter contracts and a structure ratchet around this layout, but it kept `chat/{domain,
application,dialog}` as one area. So any change to a business rule still touches a pipeline that runs through all
of it.

Constraints from spec 018:
- **Acquisition is not edited (§A).** It still imports some chat and shared modules (the frozen interface).
- **`shared` and `delivery` are used by acquisition and the web API (V2).** They stay where they are.

## Options considered

1. **Technical contexts** (Parsing, Validation, Router, Scoring, Rendering, …), as one review of v1 proposed.
   Rejected: a business change such as "a used car's price" would then cross five or six modules. The deterministic
   pipeline is a shape that repeats inside every capability; it is not a capability of its own.
2. **Keep one `chat` package and tighten layers inside it** (spec 012's target tree). Rejected for the chat: it
   does not give ownership of data. Two places still write the same case fields (014 C1 found double writers).
3. **Five domain contexts split by business capability, with shared libraries for the pipeline mechanics.** Chosen.

## Decision

### Contexts and what they own

| Context | Owns (only it writes) | Public API (`api.py`) | Publishes |
|---|---|---|---|
| `conversation` | `Case`, `DialogState`, `Attempts`, turn state, budget approvals | `run_turn`, `resume` | `CaseChanged`, `TurnCompleted` |
| `vehicle_identity` | catalogue: makes, models, generations, variants, line-ups | `identify`, `variant`, `applicability_of` | `VariantUpserted` |
| `evidence` | Source, Observation, Claim, Evidence, Fact, Conflict; research jobs (chat side) | `facts_for`, `run_research`, `challenge` | `FactsChanged`, `ConflictDetected` |
| `assessment` | nothing persistent; pure computation | `assess`, `information_value` | — |
| `reporting` | `Computed` cache by fingerprint | `compose`, `answer_from` | — |

Shared libraries carry no business meaning. Every context imports them:
- `shared/kernel`: value objects, ids, outcomes, the uncertainty types (T312);
- `shared/rules`: the rule engine (ADR-034);
- `shared/extract`: the extractor contract (ADR-046);
- `shared/trace`: Decision Trace and Snapshot (ADR-037).

### Placement in this repository (spec V2)

- New top-level packages:
  - `automind/conversation`, `vehicle_identity`, `evidence`, `assessment`, `reporting`, `bootstrap`;
  - `automind/locales` (data only).
- `automind/shared` gains `kernel/`, `rules/`, `extract/` and `trace/` beside today's modules.
- `automind/delivery` stays the entry point (web, CLI, MCP) and gets its wiring from `bootstrap.composition`.
- Each context has the same shape:
  - `api.py`, `api_types.py`;
  - `domain/`, `application/`, `infrastructure/`;
  - `rules/` where it owns rules;
  - a README that states purpose, API, invariants and owned data.

### Dependency rules (import-linter, blocking for the new packages from T311)

1. **Direction:** `conversation → reporting → assessment → evidence → vehicle_identity`.
   - A context may call any context to its right, and only through that context's `api.py` / `api_types.py`.
   - No cycles.
2. **Feedback goes back only as events.** Example: `FactsChanged` invalidates the fingerprint in `conversation` and
   the cache in `reporting`.
3. **Inside a context:** `domain ← application ← infrastructure`. Domain imports only `shared.kernel`,
   `shared.rules`, `shared.extract`, `shared.trace` and the stdlib.
4. **The graph** (`conversation/graph`) calls only the use cases of its own application layer.
5. **`bootstrap/composition.py` is the only place that builds adapters and use cases.**
6. **Acquisition** is imported only as `automind.acquisition.api`, and from F4a only by
   `evidence/infrastructure/acquisition_adapter.py`. Today's `chat-uses-acquire-only` contract narrows to that
   module at F4a.

### Public API contract

- Every function in `api.py`:
  - takes and returns frozen types from its own `api_types.py`, never internal entities;
  - lists its expected outcomes as a union type;
  - raises only for failures (infrastructure errors, ADR-038).
- Each API has a contract test in every consumer context (`tests/contract/<context>/`, ADR-044).
- **A change to `api_types.py` is a contract change.**
  - The same PR updates every consumer and its contract tests.
  - A field is never removed or retyped in place. It is added; the old one goes once the last consumer has moved.

### Frozen interface (spec §A)

Acquisition keeps importing these. Each keeps its path and behaviour; when its code moves, it shrinks to a thin
re-export of the new home:
- `chat.domain.identification.used`;
- `chat.infrastructure.persistence.repositories.MarketFactRepo`;
- `chat.infrastructure.adapters.LiveLLM`;
- `observability.metrics.snapshot` and `observability.loop.run_if_due`;
- every `shared.*` module acquisition imports.

A contract test (T311) imports each name acquisition uses from outside its package and fails when one disappears.
The re-exports go away with a later acquisition spec (012 T092).

### Data ownership in the database

- Each table has one owning context, recorded in that context's README.
- Other contexts read through the owner's API, not by SQL. SQL lives only in `infrastructure` (spec 012 storage
  rule).
- Tables shared with acquisition (`vehicle_variants`, market facts, research jobs) keep their schema. The owning
  context reads them through the adapter.

## Consequences

- One business change usually touches one context: its rules, domain and tests.
- Cross-context changes become visible as `api_types.py` diffs.
- Five sets of `api.py` / `api_types.py` cost boilerplate, and calls inside one process go through a facade. We
  accept this; the contexts stay in one process and one deployable.
- `chat/` shrinks phase by phase and is gone after F5, except for the frozen re-exports.
- 012's target tree (`chat/{domain,application,dialog}`) is amended after 018 (next-session, 012 vs 018 map). 012's
  rules apply to the new packages from their first PR:
  - ratchet at 0;
  - mypy strict;
  - contracts;
  - pr-self-check.
- Module names say what they do (`ladder`, `tactic`, `settle`, `shadow`, `endings` and `owners` are renamed as
  their code moves).

## How we verify

| Claim | Check | When |
|---|---|---|
| Direction and layers hold | import-linter contracts for rules 1–6, blocking in `scripts/check.sh` | T311 on |
| New packages stay clean | structure ratchet at 0 entries for them; mypy strict; modules ≤ 300 lines, functions ≤ 40 | T311 on |
| Acquisition still works unchanged | frozen-interface contract test; `git diff --stat main -- backend/src/automind/acquisition` empty in every 018 PR | T311 on |
| APIs are honoured | consumer contract tests per `api.py` | as each API appears |
| One owner per datum | each context README lists owned tables and fields; a test asserts that only the owner's repositories write them | F2 / F4a |

This ADR is wrong if typical changes keep crossing three or more contexts, or if `api_types.py` churns in most PRs.
Both are measured from the PR diffs at F3's end.
