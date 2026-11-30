# ADR-043: One core with one aggregate; features as slices; data ownership

- **Status:** Accepted — revised 2026-11-30 (the first version, "five domain contexts", is kept below as history)
- **Date:** 2026-11-30
- **Spec:** `specs/018-chat-v2` §G3, D8 (T310, T400); `docs/architecture/SPEC.md` §1–§3; source `source-spec.md`
  ADR-11, §4; spec §A frozen interface, V2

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
4. **(2026-11-30) The owner's etalon: one package `core` with one aggregate `Case`, features as vertical slices,
   ports and adapters.** Chosen; replaces option 3. The five contexts split by capability, but each still needed a
   dialog part, and `Case` / `DialogState` / `Attempts` split one truth into three writers. The etalon puts every
   decision about the case into one aggregate and its rule tables, and everything else around it.

## Decision (revised 2026-11-30)

### Structure

The core lives in `backend/src/automind/core` beside the legacy `chat` and takes the features over one by one
(SPEC.md §2):

| Package | Holds |
|---|---|
| `kernel/` | ids, error families |
| `domain/case/` | **the one aggregate `Case`**: cars, version states, the open question, the facts the tables decide on, outcomes, domain events; seen from outside only through the package |
| `ports/` | `Protocol`s: `CaseRepository`, `VersionCatalogue`, `DecisionEngine`; later the facts port |
| `board/` | the typed turn board, `@node`, `Pipeline`, `AnswerWait` |
| `features/<f>/` | one slice: `rules/`, `dto`, `usecases`, `answers`, `view`, `nodes`, `routes` |
| `adapters/` | ZEN, LangGraph, memory; later legacy (`CaseFile` ↔ `Case`), the catalogue, acquisition, storage |
| `app/` | the composition root: the board, the wiring, the graph |

Dependencies point inward only: `app → adapters → features → board | ports → domain → kernel` (import-linter
contracts of `backend/core.importlinter`, protected). Features never import each other; what two features share
goes to `domain/case` (meaning) or `board` (shape).

### Ownership

- **The truth about a case** — cars, versions, clarifications and their attempts, approvals of a plan and a sum —
  is `Case`, written only through its methods (one writer per datum, SPEC.md G3).
- **The process of a turn** — what was read, which card is open, what to answer — is the board, never the aggregate.
- **Facts and sources** are not part of `Case`. They are shared by all chats and outlive a chat. They sit behind
  their own port (`EvidenceRepository` / `FactStore`) with their own model, owned by the core's facts adapter; the
  case holds references only. Their model (source §6, ADR-036) is designed in slice S5.
- **The version catalogue** is the port `VersionCatalogue`; its adapter reads `vehicle_variants` and the resolver.
  Versions from the LLM resolver are marked `Source.RESOLVER` and always go to the person.
- **Tables shared with acquisition** (`vehicle_variants`, market facts, research jobs) keep their schema and are
  read through adapters. SQL lives only in adapters (spec 012 storage rule).

### Shared libraries

`shared/kernel` (T312), `shared/extract` (T313) and `shared/messages` (T314) stay and carry no business meaning. The
core may import them: contract `pure-core` forbids only frameworks, storage and `automind.chat`. Which `kernel` owns
the ids that exist in both (`CarKey`, `VariantId`) is decided by the owner at S0, because `core/kernel` is protected.

### Acquisition and the frozen interface (unchanged)

- Acquisition is imported only as `automind.acquisition.api`, and only from one adapter of the core.
- The frozen interface of spec §A stays: `chat.domain.identification.used`,
  `chat.infrastructure.persistence.repositories.MarketFactRepo`, `chat.infrastructure.adapters.LiveLLM`,
  `observability.metrics.snapshot` / `observability.loop.run_if_due`, every `shared.*` module acquisition imports.
  The T311 contract test keeps guarding it.

### What goes away

The five context packages of T311 (`conversation`, `vehicle_identity`, `evidence`, `assessment`, `reporting`:
skeletons of 48 lines) and their import-linter contracts are deleted in slice S0. `bootstrap/` is replaced by
`core/app`.

## Consequences (revised)

- A business change touches one feature and, when it changes the truth, `Case` and its tests. The aggregate grows
  with every slice. SPEC.md caps its modules at 250 lines and keeps each concern in its own module of the package.
- The etalon's shape is enforced by protected tests. A feature that needs a different shape stops and goes to the
  owner (`architecture-change`).
- 012's rules still apply to the core from its first PR: mypy strict, contracts, pr-self-check. The structure
  ratchet carries 33 entries of the etalon (docstrings) until the architect adds them.

## How we verify (revised)

| Claim | Check | When |
|---|---|---|
| direction and layers hold | `backend/core.importlinter` (6 contracts, new features and aggregate modules added automatically) | G0 on |
| the aggregate owns its state | `test_aggregate_owns_its_state.py`, `test_states_are_types_not_strings` | G0 on |
| acquisition still works unchanged | frozen-interface contract test; `git diff --stat main -- backend/src/automind/acquisition` empty | every PR |
| one writer per datum | flagged chats: the core writes the slice's data, legacy only reads it (ADR-048) | per slice |

This ADR is wrong if most slices need a second aggregate, or if `Case` cannot stay under the module limits without
splitting one truth across modules that write each other's fields.

---

## History: the first version (2026-11-30, superseded the same day)

### Decision

#### Contexts and what they own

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

#### Placement in this repository (spec V2)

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

#### Dependency rules (import-linter, blocking for the new packages from T311)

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

#### Public API contract

- Every function in `api.py`:
  - takes and returns frozen types from its own `api_types.py`, never internal entities;
  - lists its expected outcomes as a union type;
  - raises only for failures (infrastructure errors, ADR-038).
- Each API has a contract test in every consumer context (`tests/contract/<context>/`, ADR-044).
- **A change to `api_types.py` is a contract change.**
  - The same PR updates every consumer and its contract tests.
  - A field is never removed or retyped in place. It is added; the old one goes once the last consumer has moved.

#### Frozen interface (spec §A)

Acquisition keeps importing these. Each keeps its path and behaviour; when its code moves, it shrinks to a thin
re-export of the new home:
- `chat.domain.identification.used`;
- `chat.infrastructure.persistence.repositories.MarketFactRepo`;
- `chat.infrastructure.adapters.LiveLLM`;
- `observability.metrics.snapshot` and `observability.loop.run_if_due`;
- every `shared.*` module acquisition imports.

A contract test (T311) imports each name acquisition uses from outside its package and fails when one disappears.
The re-exports go away with a later acquisition spec (012 T092).

#### Data ownership in the database

- Each table has one owning context, recorded in that context's README.
- Other contexts read through the owner's API, not by SQL. SQL lives only in `infrastructure` (spec 012 storage
  rule).
- Tables shared with acquisition (`vehicle_variants`, market facts, research jobs) keep their schema. The owning
  context reads them through the adapter.

### Consequences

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

### How we verify

| Claim | Check | When |
|---|---|---|
| Direction and layers hold | import-linter contracts for rules 1–6, blocking in `scripts/check.sh` | T311 on |
| New packages stay clean | structure ratchet at 0 entries for them; mypy strict; modules ≤ 300 lines, functions ≤ 40 | T311 on |
| Acquisition still works unchanged | frozen-interface contract test; `git diff --stat main -- backend/src/automind/acquisition` empty in every 018 PR | T311 on |
| APIs are honoured | consumer contract tests per `api.py` | as each API appears |
| One owner per datum | each context README lists owned tables and fields; a test asserts that only the owner's repositories write them | F2 / F4a |

This ADR is wrong if typical changes keep crossing three or more contexts, or if `api_types.py` churns in most PRs.
Both are measured from the PR diffs at F3's end.
