# Spec 018 — Chat v2: a deterministic decision core

Status: approved by the owner 2026-11-29 (scope, CEL, strangler with deletion); execution starts with F0.
**Amended 2026-11-30 (§G): the etalon.** The rule engine is GoRules ZEN (D2 replaced); the target structure, the
aggregate and the order of work after F1 follow the owner's etalon (`docs/architecture/SPEC.md`, normative, and the
reference slice in `backend/src/automind/core`). Where this file and `docs/architecture/SPEC.md` disagree, SPEC.md
wins. F0 and F1 are unchanged; F2–F5 are executed as the slices of §G4.
**Amended 2026-12-04 (spec 019, the flexibility constitution):** only the stand — no shadow, no per-chat slice flag,
no 14 days (D11, D12; ADR-049 supersedes ADR-048); one graph assembled from feature fragments (D13); the order after
S0 is step 1 (1a graph fragments → 1b S0 live → 1c alternatives) → step 2 guardrails → step 3 search pyramid (D18).
Criterion #1 of `specs/019-flexibility/spec.md` §1 (C1–C9) stands above the other acceptance criteria of this spec.
Source: `source-spec.md` (the owner's plan "Спецификация переработки automind.chat, v2", @Miguel, 2026-11-29) — the
target architecture, kept verbatim. This file records what is decided **on top of** the source: scope, deviations
forced by the live repository, the order of work and the gates. `coverage-audit.md` checks every source section
against the code of main `daa39d0`; `tasks.md` is the executable plan (one step = one PR).

Owner, 2026-11-29: "это все костыли на костыля. нужен сдвиг архитектуры для повышения качества … не трогаем
acquisition, остальное трогаем. язык CEL, удаляем по мере переноса."

## A. Scope

**In:** everything under `backend/src/automind` except the `acquisition` package: `chat` (replaced by the five
contexts), `shared` (gets `kernel`, `rules`, `extract`, `trace`), `delivery` (web, CLI, composition), `observability`
(only where the turn's metrics move), the web client where the protocol or the report blocks change, migrations,
config, prompts, tests, docs. The evidence context (source §6) and the information value (source §12) are **in**:
they are chat-side models and algorithms over what acquisition already returns.

**Out:** `backend/src/automind/acquisition/**` — not one line changes. It is reached only through
`automind.acquisition.api` (today's contract `chat-uses-acquire-only`), and from F4 on only from
`evidence/infrastructure/acquisition_adapter.py`. New markets or languages (source §1 non-goals).

**Frozen interface (because acquisition stays as it is).** Acquisition imports these modules; they keep their path
and behaviour until a later acquisition spec, as thin re-exports when their code moves (contract test of T311 lists
them and fails when one disappears):
- `automind.chat.domain.identification.used` (`acquisition/pipeline/domain/used_prices.py:13`),
- `automind.chat.infrastructure.persistence.repositories.MarketFactRepo` (`acquisition/infrastructure/wiring.py:25`),
- `automind.chat.infrastructure.adapters.LiveLLM` (`acquisition/infrastructure/wiring.py:67`, `replay/run.py:203`),
- `automind.observability.metrics.snapshot`, `automind.observability.loop.run_if_due` (worker handlers),
- every `automind.shared.*` module acquisition imports (db session/models/errors, contracts json/web/llm/config/
  site_readers, evidence, research_order, vehicle, provenance, metering, infrastructure config/llm/metrics) and the
  DB tables it reads and writes.

So "delete the old code" (decision D3) means: delete it from the chat's paths; a frozen module shrinks to a
re-export of its new home.

## B. Owner's decisions (2026-11-29)

| # | Decision |
|---|---|
| D1 | Scope as §A: everything but `acquisition`. |
| D2 | ~~Rule expressions: **CEL** (`cel-expr-python`) behind the port `ExpressionEvaluator`, our Kleene layer for `Unknown`; rules are edited by developers only (source ADR-02 → ADR-034).~~ **Replaced 2026-11-30 by D6.** |
| D3 | Strangler: the new code is built beside the old; each phase ends with the replaced old code deleted (frozen interface §A excepted). |
| D4 | Specs 013 (S4c on), 014 (C3, C4), 015 (PL4, PL5), 016 (N2–N5) and 017 are **frozen**: their open work is done inside 018 (mapping §E). 012 (acquisition refactoring A4c on) stays parked — acquisition is out of scope. |
| D5 | What is already live stays until its phase replaces it (013 S1–S4b, 014 C1–C2, 015 PL1–PL3, 016 N1). |
| D6 | (2026-11-30) Business decisions are **GoRules ZEN** decision tables (`zen-engine`, in process) behind the port `DecisionEngine`; fail-closed; `RuleTrace` per decision (ADR-034, §G2). |
| D7 | (2026-11-30) The owner's etalon is normative: `docs/architecture/SPEC.md` + the reference slice `version_confirmation`, protected by `guard/PROTECTED` and its lock; changed only by the owner in a PR labelled `architecture-change` (§G1). |
| D8 | (2026-11-30) Structure: one package `automind/core` with **one aggregate `Case`**; features as vertical slices; facts and sources behind their own port, the case holds references (§G3; ADR-043 rewritten). |
| D9 | (2026-11-30) Migration slice by slice (SPEC.md §9), each slice behind a **per-slice flag** set when a chat is created and never switched; the slice's legacy path is deleted 14 days after 100 % of new chats run it, or earlier when no active chat is left on it (ADR-048, §G5). **Flag part superseded 2026-12-04** (spec 019 D11–D12, ADR-049): no flag, no shadow; a slice goes live and deletes its legacy code in one PR. |
| D10 | (2026-11-30) P5: no skip/skipif/xfail under `backend/tests/core` (characterization tests included); elsewhere a ratchet — the count per file only goes down (`guard/core/switched_off.json`). |

## C. Deviations from the source (forced by the repository)

| # | Source says | Here | Why |
|---|---|---|---|
| V1 | "the archive has no tests" (§2), F0 sets up pytest, fakes, CI | F0 keeps the existing harness: 288 test modules (2058 backend tests + 166 frontend), `scripts/check.sh`, import-linter (15 contracts), structure ratchet, behaviour diff, policy regression; F0 only adds the golden files and the bug fixes | the source was written from an old `chat.zip` |
| V2 | package tree `automind/{shared,conversation,…}` with `bootstrap/` | new top-level packages `automind/conversation`, `vehicle_identity`, `evidence`, `assessment`, `reporting`, `locales` (data), `bootstrap`; `automind/shared` gains `kernel/`, `rules/`, `extract/`, `trace/` beside today's modules; `automind/delivery` stays the entry (web, CLI, MCP) and calls `bootstrap.composition` | `shared` and `delivery` are used by acquisition and the web API |
| V3 | ADR-01…ADR-15 | numbered **ADR-033…ADR-047** in `docs/adr/` (ADR-001…032 exist): 01→033, 02→034, … 15→047 | one register |
| V4 | `evidence` owns Source/Claim/Fact and runs research | `evidence` owns the **fact model** (Source, Observation, Claim, Evidence, Fact, Inference, Assumption, Conflict) as chat-side records built by the adapter from `acquisition.api.car_data` (`CarData.claims: (ClaimRow, EvidenceRow)` with quote, url, fetched_at, producer), `values`, `stats`, `maintenance`, …; research is still executed by `acquisition.api.acquire`; what acquisition does not give (locator, published_at, origin group) is `Unknown` and caps quality (C for INTERPRETED/no locator) | acquisition is out of scope |
| V5 | `extract_claims`, `propose_queries` are LLM operations of `evidence` | they stay inside acquisition as they are today (its readers and planners); the catalogue §9 of chat-side operations is `understand`, `interpret_reply`, `resolve_version`, `phrase_claims`, `answer_general` | acquisition is out of scope |
| V6 | Trace + Snapshot as new storage | grown from `policy_decisions` (015 PL3, `DecisionRecord`) and `turn_understanding` (013 S3): new tables `decision_steps`, `decision_snapshots`, `artifacts` (content-addressed); the two old tables are migrated into steps and dropped at F3 end | the prototypes exist and are live |
| V7 | OpenTelemetry traces | Prometheus metrics (existing registry) + Decision Trace + structured logs; an OTel span exporter is optional (ADR-039), not a gate | no OTel in the stack today (015 D1) |
| V8 | migration of v1 data: `LegacyCaseReader` | yes, plus: old chats keep the old graph until their turn ends (per-chat flag, F3), checkpoints of the old graph are never migrated | as the source, made concrete; **2026-12-04:** only the stand, old chats and checkpoints are reset at each slice deploy (spec 019 D11) |
| V9 | B13: "89 SkipValidation" | 100 today | counted 2026-11-29 |
| V10 | §20 phases 3 and 4 in parallel | one executor: F4a (fact model) first, then F3, then F4b (report) — the source's own advice for one executor | |

Every DB migration still needs the owner's yes at its PR (standing rule); the steps that add one say so.

## D. Phases (source §20, as executed here)

Each phase: a list of PRs in `tasks.md`; done only when its code is on pre-prod, its acceptance holds and the
replaced code is deleted. Gate per PR (unchanged rules of the repo): `scripts/check.sh` green; structure ratchet does
not grow; behaviour diff "differs 0" or only the outcomes the PR lists; `check_checkpoints.py` 0 module paths;
pr-self-check answered; merge; redeploy pre-prod; live replay of the owner's chats when the PR touches a turn.

| Phase | Content | Acceptance (summary; full list in tasks.md) |
|---|---|---|
| **F0** Safety net and critical bugs | golden files of today's parsers and guard (bugs as strict xfail); B1 (yes/no on money → `UNKNOWN`), B2 (approval bound to `(plan_key, max_eur)`), B3 (guard fail-closed), B4 (no service numbers in the pool), B10 (runner task registry), B21 (dead code); ADR-044 (test strategy) | B1–B4 tests green; 0 false "yes" on money questions in the golden set |
| **F1** Kernel and extractors | `shared/kernel` (ids, Money, Lang, Interval, Known/Unknown, outcomes, the three uncertainty types), `shared/extract` (Span, Extractor, numbers, NegationScope, lexicons from `locales/`), all nine extractors of source §8; old functions become wrappers, then deleted; locales for every user-visible string; ADR-033, ADR-043, ADR-046 | B5, B7, B8, B15 closed; ≥ 50 golden examples per extractor per language; YesNo ≥ 98 % with the rest UNKNOWN; mutation score of extractors ≥ 80 % |
| **F2** Rules engine, Trace, case model | `shared/rules` (5 outcomes, Kleene, criticality, conflicts, CEL, `rules lint/why/diff`); the policy (today 18 rules after T041) as YAML rule sets; `shared/trace` (steps, Snapshot, `replay`), `DecisionRecord` moved onto it; `Case` / `DialogState` / `Attempts`, `CaseCar` as an automaton, value objects, fingerprint with data/rules versions, `LegacyCaseReader`; typed configs checked at start; ADR-034, 037, 038 | B6, B14, B20 closed; every policy decision has a Trace; replay 100 %; domain strict without Any; mutation score domain + rules ≥ 80 % |
| **F4a** Fact model (chat side) | `evidence` context: the records of source §6, applicability by attribute, independence, conflict policy, freshness; `acquisition_adapter` over `acquisition.api`; the 25 chat modules importing acquisition go through it; old data imported as Claims (MODEL_LINE, ≤ C); ADR-036 | 0 facts without provenance; no chat module but the adapter imports `automind.acquisition` |
| **F3** LLM contract and the new graph | the operation catalogue (V5) with limits and degradations; understand with grounding (extractors + `conversation.reading` rules), `interpret_reply`; the turn automaton, routing by rules, thin nodes, strict `TurnState`, one `ConfirmationCard`, `step_key` + outbox, composition root; per-chat switch; old graph, `contract/owners.py`, shadow, old interpreter deleted; ADR-035, 042, 047 | B9, B11, B12, B13, B18, B19 closed; scenario tests per route with LLM calls exactly as source §1; property test of the automaton; ≤ 1 card per comparison; UX1–UX7 |
| **F4b** Report on admissible claims | `ReportFacts`, claim candidates, `phrase_claims`, `reporting.claims` rules, renderer, `Computed` cache; `guard.py`, `phrases.py`, `report_text.py`, `report_writer.py` deleted; the web client's report blocks; ADR-045 | B16, B17 closed; no number in a report without a Fact/Inference; ≥ 95 % fragments pass first time; LLM judge ≥ v1; UX6, UX8, UX9, UX13 |
| **F5** Assessment and information value | hard constraints, interval scoring, formal tie, weight sensitivity, reliability comparability (source §11); VoI for research jobs and profile questions (source §12; jobs still run by `acquisition.api.acquire`); `ask_value.py`, `QUESTION_ORDER` deleted; ADR-040, 041 | false ROBUST ≤ 5 % on the expert set; verdict = "all areas" ≥ 95 % at lower research cost; verdict stability ≥ 98 %; UX2, UX10, UX11 |

Order: F0 → F1 → F2 → F4a → F3 → F4b → F5 (V10). The pre-prod stays usable after every PR.

**Amended 2026-11-30:** after F1 the order is the slices of §G4 (S0 → S1 → … → S5); the rows F2–F5 above stay as
the content and acceptance that the slices deliver (mapping in §G4). References to F2/F3/F4a/F4b/F5 in §E mean the
slice that carries that content.

## E. What happens to the open work of the frozen specs (D4)

| Open item | Where it is done in 018 |
|---|---|
| 013 S4c T042 (`apply_*` take a ready answer), T043 (`request_kind` readers → Intent), T046 (buttons as `UiAction`) | F3 (fast path, `OptionId`, routing rules; `request_kind` and `Interpretation` deleted) |
| 013 T044/T045 (acceptance numbers, g17) | F3 acceptance (understand eval) |
| 013 S5 identification subgraph, invariants I1–I9, the invented row f28fe7f7 (T057) | F2 (`CaseCar` automaton, `vehicle_identity` outcomes) + F3 (`resolve_version` from a passed list only); the row is deleted at F2 with the owner's yes |
| 013 S6 (complain/quit buttons), S7 (self-diagnosis signals) | F3 (routes, `ConfirmationCard`), F2 (Trace-based signals) |
| 014 C3 sections + `begin_turn`, C4 `goto` | F3 (`TurnState`, automaton) |
| 015 PL4 decision history on the board | F2 (Trace) |
| 015 PL5 `ResearchStatus` (declined vs done) | F0 B2 (approval by plan and sum) + F2 (policy rules) |
| 016 N2–N5 narration guard | F4b (guard deleted; claims rules) |
| 017 IC1–IC2 interaction contracts, SP1–SP4 source pyramid | IC → F3 scenario tests (every button/answer has a route and a test); SP (dealer lists, tiers) → acquisition, out of scope |
| bug 8 (silent settling, CX-60), findings A–D of d170b861 | F2 (`CaseCar`: no `Confirmed` without the person or evidence) + F5 (questions by VoI) |
| known open items of next-session (MHEV text, "2021 рестайлинг", simulator calibration, "320d" twice, diesel MHEV as petrol in physics) | MHEV/LCI wording → F4b claims; diesel MHEV rpm check is in `acquisition/domain/physics.py` → out of scope (noted for the acquisition spec); simulator calibration → F5 |

### E1. What of 013 S3/S4 is reused (not rewritten)

S3/S4a/S4b stay live until F3 (D5); nothing more is built on the old graph (S4c would be deleted at F3). The
nightly understanding eval and `turn_understanding` keep running as the regression net of F0–F2 and the latency data
for ADR-035.

| Built in 013 S3/S4 | Becomes in 018 |
|---|---|
| `Understander` (structured output, prompt v4, gemini-3.6-flash), `validate_understanding` checks | the `understand` operation (T351/T352), plus an `EvidenceCitation` per candidate |
| `IntentResolver` rules (`stale_pending`, `option_from_ui`, `no_goal_with_pending`, `cars_safety_net`, `language_hysteresis`, `complaint_is_not_an_answer`) | `conversation.reading` YAML rules (T352); `cars_safety_net` becomes the completeness retry of src §8.5 |
| `GoalKind`, `AnswerKind`, `Reaction`, `Intent` (`domain/understanding/intent.py`) | the intent types of `conversation/domain` |
| question and option ids (`domain/understanding/open_question.py`, `intake/option_ids.py`) | `OptionId` in `shared/kernel` (T312) |
| the 148-case eval set and the nightly run (`backend/tests/eval/understanding/`, `scripts/eval_understanding.sh`) | the eval of `understand`; cases re-labelled to the new output (T352) |
| `turn_understanding` rows, CLI `turn show` | Decision Trace steps (T322), `decision explain` |
| policy rules `stop`, `answer_and_reask`, goal rules (S4b) | moved to YAML with the whole policy (T323) |

Deleted at F3 (T357): `dialog/understanding_shadow.py`, the old interpreter as the fallback,
`as_interpretation.py`, `request_kind`, `Interpretation`, `policy/goals.intent_of_request`. Open from S3/S4: bug 8
→ F2 (T324), T044/T045 numbers → F3 acceptance, the understander's model vs latency → ADR-035.

## F. Gates that change during 018

- Import-linter: a contract per new context and layer (source §4 rules 1–5) is added **blocking** for the new
  packages in F1; the chat-side `chat-uses-acquire-only` becomes "only `evidence.infrastructure` imports
  `automind.acquisition.api`" at F4a.
- `scripts/check_structure.py`: the ratchet stays; new packages start at 0 entries and must stay at 0; size limit
  300 lines per module, 40 per function (source §18).
- mypy strict for every new package from its first PR.
- Mutation testing (`mutmut`) nightly from F1 on the new domain packages (`scripts/mutation.sh`, crontab like the
  understanding eval).
- `ruff format` without `# fmt: skip` in new packages (they are deleted with the old code).
- Behaviour diff: from F3 the new graph has its own scenario snapshots; the old ones are deleted with the old graph.

## G. The etalon (amendment, 2026-11-30)

The owner's architect (@Miguel) delivered `automind-core-etalon.zip`: a normative spec (`docs/architecture/SPEC.md`)
and a working reference slice (`version_confirmation`: the `Case` aggregate, a ZEN decision table, use cases, a typed
turn board with `@node`, LangGraph adapters, 488 tests, mypy strict, 6 import contracts). Analysis and the owner's
answers: session of 2026-11-30 (ZEN yes; structure, flag, placement of the guard with the architect's corrections).
Ran unchanged on Python 3.13.15 with the packages of `backend/uv.lock`: `make check` green, 488 passed.

### G1. Where it lives and how it is protected

| What | Where |
|---|---|
| the spec (normative, verbatim) | `docs/architecture/SPEC.md` |
| the core and the reference slice | `backend/src/automind/core/**` |
| its tests | `backend/tests/core/**` (`architecture/`, `domain/`, `rules/`, `features/`, `board/`, `app/`, `characterization/`) |
| its gates | `scripts/check_core.sh` (lock, ruff, mypy strict, import contracts, pytest) — first step of `scripts/check.sh` |
| its configs | `guard/core/{mypy.ini,ruff.toml,pytest.ini}` (paths relative to the config folder), `backend/core.importlinter` |
| the protection | `guard/PROTECTED` + `guard/etalon.lock` + `tools/etalon_lock.py`; `.claude/settings.json` (deny list); `.github/CODEOWNERS`; `.github/workflows/architecture.yml` (runs `scripts/check.sh`, label gate `architecture-change`); `AGENTS.md`, `CLAUDE.md` |

These files are brought in by **the owner's PR** (labelled `architecture-change`; the agent prepared the patch, the
owner reviews and commits it — task G0). An agent never edits a protected file and never rewrites the lock. The
GitHub side is the owner's: branch protection on `main` (both workflow jobs required, code-owner review, no direct or
force push), the label, and an agent account without admin rights.

P5 (D10): under `backend/tests/core` no skip/skipif/xfail; the rest of the suite is held by a ratchet
(`guard/core/switched_off.json`: 48 in 23 files on 2026-11-30 — pytest marks and the golden `bug:`/`known_bug:`
keys of ADR-044); a file's count only goes down.

### G2. Rules: GoRules ZEN (D6, ADR-034)

What the source's rule semantics (src §7) become:

| Source / old D2 | With ZEN |
|---|---|
| CEL expression in a YAML rule | a row of a JDM decision table of the feature (`features/<f>/rules/*.json`), `_id` + `_description` |
| `ERROR` | `RuleError`: no row matched, the output does not fit its type, the table does not load — the turn stops |
| `UNKNOWN` via Kleene logic | a fact that can be unknown carries an explicit value (`unknown`) in the facts model and has its rows; the **totality test over the grid** of allowed facts (exactly one decision per fact set) proves it |
| `NOT_APPLICABLE`, `on_unknown`, criticality | columns of the table's typed output; the aggregate or the use case acts on them |
| kinds policy / routing | hit policy `first` |
| kinds validation / claim_check (worst outcome) | decided at the first such table (S3): hit policy `collect` + aggregation in the domain, or one table per check |
| `rules lint / why / diff` | lint = the architecture tests (row ↔ golden, totality, equal to legacy on the grid); why = `RuleTrace` (table, content hash, row id) in the Decision Trace; diff = two versions of a table over the grid or a dataset (CLI with S4) |

Checked 2026-11-30: `zen-engine` 2.1.8, MIT, wheel `cp38-abi3-manylinux_2_28` (x86_64 and aarch64) installs in
`python:3.13-slim`. The CEL spike (T320) is void.

### G3. Structure (D8) — the architect's clarifications

- **One aggregate `Case`** (`core/domain/case`), immutable, its methods return the next case and an outcome and
  record domain events; states are types with transition tables.
- **Facts and sources are not part of `Case`.** They are shared by all chats and outlive a chat. They live behind
  their own port (`EvidenceRepository` / `FactStore`) with their own model; features in `core` orchestrate them; the
  case holds references only. (Putting facts into `Case` would grow it back to 40 fields.) Acquisition is still
  reached only through `automind.acquisition.api`, from one adapter.
- **`Attempts`** (clarification counters) go into `Case` as part of `Clarification` (S1). **Approvals** (plan + sum,
  T303) go into `Case` (S2).
- **The turn's process** (what was read, which card is open, what to answer) is **the board**, never the aggregate.
  The old `DialogState` of T324 is split accordingly: truth about the case → `Case`, process → board.
- **The version catalogue** is the port `VersionCatalogue`; its adapter over `vehicle_variants` and the resolver
  returns a `Lookup`. Versions from the LLM resolver are marked `Source.RESOLVER`, and the table always sends them to
  the person (row `outside-catalogue`).
- `shared/kernel` (T312), `shared/extract` (T313) and `shared/messages` (T314) stay; the core may use them
  (`pure-core` forbids only frameworks, storage and `automind.chat`). Card texts are message keys; the reply layer
  renders them with `shared.messages.say`.
- ADR-043 is rewritten for this structure; the five context packages of T311 (skeletons) are deleted in S0.
- Ids that exist twice (`CarKey`, `VariantId`), decided 2026-12-01 (owner delegated): `core.kernel` is their one
  home for the core and every slice. The `shared.kernel` classes stay for legacy code only; `adapters/legacy`
  converts at the bridge (`CarKey(key.value)`), and each slice's legacy deletion (T404, …) removes the users it
  owns; the `shared.kernel` classes go with the last user. Legacy code never imports `core.kernel`, so the
  protected kernel does not grow a validation the etalon does not have; the ":" rule of a chip id stays in
  `option_id`.

### G4. Slices (D9) — the order after F1

| Slice | Replaces in the old code | Adds to `Case` | ZEN tables | Carries (old plan) |
|---|---|---|---|---|
| **S0** `version_confirmation` (the etalon) | `prepare_variants`, `apply_variants`, `needs_confirmation` | version state, the versions question | `version_decision` | T324 (`CaseCar` automaton, bug 8), part of T355 (thin nodes, strict board), first `RuleTrace` |
| **S1** `clarification` | `intake/steps.py`, `IntakeStep`, `MissingEssentials`, `ask_node` | `Clarification` (gaps, rungs, attempts) | `clarification_step`, `essential_questions` | `Attempts` of T324 |
| **S2** `research_approval` | intake card and cost card (`prepare_intake`, `apply_intake`, `prepare_cost`, `apply_cost`) | approval of a plan and a sum, a declined plan | `intake_card_needed`, `cost_confirmation` | T303 `Approval` moved into `Case`; B1 via the `YesNo` extractor |
| **S3** `reading` | `interpret`, `apply_delta`, the shadow interpreter, word lists | an `Intent` applied to the case; a typed answer to the open question | `intent_resolution`, reading checks | T315/T316 extractors in use, T351–T353 (`understand`, `interpret_reply`, fast path), B9 |
| **S4** `next_action` | the policy rules (`dialog/policy/rules/*`, `decide.py`) | the situation's facts | `next_action` | T323, B20; T322 Decision Trace must be live before S4 |
| **S5** `assessment`, `research`, `report` | assessment, research and report services, `guard.py`, `phrases.py`, `report_*` | references to facts | per src §11–13 | F4a (facts port + acquisition adapter, T340–T344), F4b (T360–T364), F5 (T370–T374); planned as slices when S4 is done |

**Order (spec 019 D18, 2026-12-04).** S0 goes live in three PRs (019 §3): **1a** the graph assembled from fragments
(`board/fragment.py`, generic `build_graph` + `CONNECTIONS`, board lifetime, legacy as a fragment with seams; no
behaviour change) → **1b** S0 in the live graph, the identification ladder through `Case`, gearbox / drive / trim in
`CarIdentity`, S0 legacy deleted → **1c** alternatives (fact `lead`, `Found.siblings`, table `version_alternatives`,
circle). Then **step 2** guardrails, one module (019 §4), then **step 3** the search pyramid (019 §5); S1–S5 follow.
Every decision in all of them is a ZEN table (019 C1).

F1 stays as it is (T315/T316 next). Cross-cutting: T322 Decision Trace (before S4; `RuleTrace` is logged from S0),
T325 fingerprint (S5), T326 B14 (any slice). The old graph is deleted when the last slice is on (content of T357).
Each slice is one PR or a short series; it ends with its legacy code deleted in the same PR (D12) and the
DoD of SPEC.md §9 plus this repository's gate (behaviour diff, live replay of the owner's chats).

### G5. Integrating a slice into the live graph

**Amended 2026-12-04 (spec 019 D11–D13, D20, ADR-049).** There is no per-chat flag and no shadow: a slice owns its
data in every chat from the PR that introduces it, and that PR deletes the legacy writers. The text below is the
amended version; what it replaced is in git history and ADR-048.

The live graph runs on the flat `TurnState`; the core's graph on `TurnBoard`. Each slice needs:

1. **A fragment of the one graph** (D13, spec 019 §3.1–§3.3). A feature declares its fragment (`Fragment[E]`:
   nodes of kind `STEP` / `WAIT`, named entries, routes over its exit enum) in `routes.py`; `app/graph.py` connects
   fragments by data (`CONNECTIONS`) and a generic `build_graph` checks the assembly at start (routes total, every
   exit connected, every node reachable, a `WAIT` followed by one `STEP`, every read board section written on every
   path). The board lives one turn and is reset to the turn-entry sections (`turn`, `guarded_input`) at turn entry;
   during the move it is a `board: TurnBoard` channel of `TurnState` with a per-section reducer. Legacy nodes form
   a fragment; the seams between them and the board are declared adapter nodes in `core/adapters/legacy/seams.py`.
2. **A bridge between the cases.** `adapters/legacy` behind the port `CaseRepository` reads `CaseFile` into `Case`
   and writes back. The core owns the slice's data (for S0: the versions) in every chat and legacy code only reads
   the projection — one writer (G3 of SPEC.md) from the first PR (D20).
   **Storage (decided 2026-12-02):** a chat's `Case` is stored whole in a typed field `case_v2` of
   `CaseFile` (one record, one revision, no DB migration). The projection for legacy code (`resolution`,
   `variant_id`, `label`, `alternatives`, `chosen_for_me`, `pending` of kind `CONFIRM_VARIANTS`) is only written by
   the bridge, never read back into `Case`; a projection that differs from `case_v2` at load is a `ContractError`
   and a metric (a legacy writer left behind). A `Case` is never built from an old `CaseFile`: checkpoints and old
   chats are reset at the slice's deploy (D11), so every chat has `case_v2` from its first turn. `case_v2` and the
   projection stay until S5, then `case_v2` moves to its own table.
   **Who a car is stays legacy's until S3:** the bridge hands make, model, condition, what was named about the
   version and what was rejected (`CarIdentity`) to `Case.sync_cars` on every load. A changed make or model, new ↔
   used (unknown → new or used is not a change), another named version or another rejection reidentifies the car
   (its version reset); more than three cars is `TooManyCars`, nothing changed. `VersionCatalogue` leaves out the
   versions the person rejected on every aspect its adapter can match, VERSION always (the real adapter of T402
   matches all aspects); when every version is rejected the lookup is `AllRejected` and the table keeps the car
   (row `all-rejected`; the clarifying question is B23, S1). Until S1 a new hint or a new rejection resets even a
   confirmed version; in S1 `VariantRef` gets the version's attributes and a confirmed version is
   reset only when a hint contradicts it.
   **The other legacy writers of the version (decided 2026-12-02, amended 2026-12-04):** the version re-check of
   `revalidation` is deleted in 1b; its features (named gearbox, drive, trim level) move into `CarIdentity`, and
   their change reidentifies the car through `Case.sync_cars` (D21). The intake card's yes calls
   `Case.confirm_cars()` through `app` (Proposed and AutoMatched only, never Unresolved); a typed yes / no on the
   versions card goes to `AnswerVersions`. The identification ladder (spec 008: `open_world`, `intake/pick.py`)
   stops writing the version in 1b: its result becomes what the person named (`CarIdentity`) and
   `version_decision` decides (D20; an AST test fails on a write of `variant_id` / `resolution` outside the bridge).
   "Generation no longer on sale" for a confirmed version of a new car is an accepted regression until S1, counted
   by `automind_core_offsale_kept_total` (D23; threshold set by the owner).
3. **A reply mapper on entry.** The client resumes with `{"choice", "text", "request_id"}`
   (`delivery/web/ws.py:257`); `LangGraphWait` expects `{"button"}` or `{"text"}`. The old versions card sends
   `option:<car>:<id>`, `remove:<car>` and `choose` — the same ids as the etalon (`choose` = take the proposal for
   me in both); the etalon's card adds `confirm` and `skip`, which the client renders like any button.
   `choice: "text"` / `"edit"` map to `text`. `{"choice": "edit_field", "car_key", "field"}` (a panel edit,
   `ws.py:255`) is not a card answer: the mapper leaves the subgraph to the existing edit path. Any other id is read
   as words, as the old `CardChoice.OTHER` does (`chat/domain/intake/card_choice.py`), never a `ContractError`
   mid-card. The client is not changed.
4. **No flag (ADR-049, replaces ADR-048).** The slice goes live in every chat and deletes its legacy code in the
   same PR. Checkpoints on the stand are reset at each slice deploy until S5 (no checkpoint migration, V8); the PR
   and the deploy note carry the warning.

### G6. Defects found while moving slices (continues the source register, §19)

| ID | Priority | Where | Defect | Example | Check | Slice |
| --- | --- | --- | --- | --- | --- | --- |
| B22 | medium | `version_decision` row `settled-unknown`; legacy `needs_confirmation` | an unknown model the catalogue now knows with **several** versions stays unknown (only the one-version case is taken, row `unknown-now-found`) | a new model added to the catalogue with 3 versions: the person is still asked "which model?" | by code (grid point `unknown_model-found-2/5-*`) | S0 (owner decides the row) |
| B23 | medium | `version_decision` row `all-rejected` | the person rejected every version of the model: the car is kept with no question; it needs a clarifying question ("which version then?" or another model) | "not the 1.6, not the 2.0" on a model with only these two | by code (grid points `*-all_rejected-*`); legacy's S0 path offers the rejected version again | S1 |
