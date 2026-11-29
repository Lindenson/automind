# Spec 018 — Chat v2: a deterministic decision core

Status: approved by the owner 2026-11-29 (scope, CEL, strangler with deletion); execution starts with F0.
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
| D2 | Rule expressions: **CEL** (`cel-expr-python`) behind the port `ExpressionEvaluator`, our Kleene layer for `Unknown`; rules are edited by developers only (source ADR-02 → ADR-034). |
| D3 | Strangler: the new code is built beside the old; each phase ends with the replaced old code deleted (frozen interface §A excepted). |
| D4 | Specs 013 (S4c on), 014 (C3, C4), 015 (PL4, PL5), 016 (N2–N5) and 017 are **frozen**: their open work is done inside 018 (mapping §E). 012 (acquisition refactoring A4c on) stays parked — acquisition is out of scope. |
| D5 | What is already live stays until its phase replaces it (013 S1–S4b, 014 C1–C2, 015 PL1–PL3, 016 N1). |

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
| V8 | migration of v1 data: `LegacyCaseReader` | yes, plus: old chats keep the old graph until their turn ends (per-chat flag, F3), checkpoints of the old graph are never migrated | as the source, made concrete |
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
