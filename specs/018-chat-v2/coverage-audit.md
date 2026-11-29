# Spec 018 — coverage audit (source vs main `daa39d0`, 2026-11-29)

What of the source already exists, what is missing, and what the source got wrong about the code. Counts are
from `backend/src/automind/chat` unless stated.

## Measurements

| Item | Source | Today |
|---|---|---|
| chat lines | ≈ 26 k | 26 253 (acquisition 25 175, shared 6 500) |
| `Any` / `dict[str, Any]` | 283 / 126 | 284 / 127 |
| `# fmt: skip` | 576 | 584 |
| `SkipValidation` | 89 | 100 |
| `except Exception` | 22 | 22 |
| chat files importing `automind.acquisition` | 23 (application) | 25 (all through `acquisition.api`; list below) |
| spec / FR references in chat code | 528 + 66 | 641 |
| tests | "none in the archive" | 288 test modules, 2058 backend + 166 frontend tests, all green |

Chat files importing acquisition (all via `acquisition.api`, F4a moves them behind the adapter):
`infrastructure/adapters.py`, `application/ports.py`, `infrastructure/research_history.py`,
`application/maintenance/repair.py`, `application/usecases/challenge.py`, identification: `resolver.py`,
`assessment.py`, `versions.py`, `lineup.py`, `catalogue.py`, `stages/verify_proposal.py`, `stages/ask_stale_version.py`,
`strategies/sourced_versions.py`; research: `service.py`, `rounds.py`; report: `service.py`, `contracts.py`,
`stages/verdict.py`, `stages/used_cars.py`, `facts/display.py`, `facts/car.py`, `blocks/data_panel.py`,
`blocks/tco.py`, `blocks/car_view.py`, `blocks/intake_card.py`.

## Critical bugs (source §19) checked on main

| Bug | State | How checked |
|---|---|---|
| B1 `yes_or_no` | **present**: "давайте остановимся" → yes, "данные устарели" → yes, "ok but stop" → yes, "no problem, go on" → no | run |
| B2 approval per turn | **present** (`cost_approved` in the turn state; 015 PL5 not done) | code |
| B3 guard fail-open | **present**: `guard._token_ok` returns True when `written()` reads nothing | code |
| B4 service numbers in the pool | **present**: `guard.numbers_in` dumps the whole object to JSON (ids, dates, URLs included) | code; F0 adds the run |
| B5–B21 | not re-checked one by one; F0 writes a golden/xfail test per bug before its phase fixes it | — |

## Source sections

| § | Topic | Exists | Missing / note |
|---|---|---|---|
| 1 | budgets per route, success metrics | per-turn money budget (`TurnBudget`), research limits | LLM-call budgets per route, `LimitReached` outcome, the metrics → F2/F3 |
| 2 | diagnosis | confirmed; structural table holds (numbers above) | "no tests" is wrong (V1) |
| 3 | invariants | 015: policy pure, decisions recorded; guard checks numbers (fail-open) | no Trace-gated status, no fail-closed → F0/F2/F4b |
| 4 | contexts | one package `chat` with `domain/application/dialog/infrastructure`; 15 import contracts | five contexts, `api.py` per context → F1 skeleton, filled by phase |
| 5 | case model, uncertainty | `CaseFile` (case + dialog + attempts mixed), `CaseCar.resolution` string; `Intent` enums (013) | three aggregates, automaton, value objects, `Known/Unknown` → F1/F2 |
| 6 | facts and provenance | acquisition keeps claims with evidence rows (quote, url, fetched_at, producer, source_type); `shared/evidence`, `shared/provenance` | chat-side Fact model, applicability by attribute, independence, conflicts → F4a over the adapter (V4) |
| 7 | rules engine | 015: rules as classes, `Decision.trail`, `decide`, `ROUTES`, regression, golden fixtures, `policy why/export` CLI | YAML + CEL, five outcomes, Kleene, criticality, `rules lint/diff` → F2 |
| 8 | understanding, extractors | 013: `Understander` (structured output), `validate_understanding`, `IntentResolver` with named rules, `Intent`; old interpreter as fallback; regex helpers in `domain/understanding/*` (amounts, distance, condition, energy_figures, cars_in_text, region, yes_no) | citations + grounding rules, extractor contract with golden sets, NegationScope, `interpret_reply` → F1/F3 |
| 9 | LLM operations | roles in `config/models.yaml`, prompts in `dialog/prompts`, usage metering | closed catalogue with limits, fallbacks, degradations, versioned prompt+schema+eval → F3 |
| 10 | graph, turn automaton | `TurnStatus` + transition table (`domain/turn.py`), `@node` contracts, owners registry, `ROUTES`, checkpoints, one running turn per chat (DB index) | automaton of source §10, routing by rules, `step_key` + outbox, strict `TurnState`, one card → F3 |
| 11 | assessment | criteria scores, weights by persona, TCO, drag race, feasibility, reliability, tie as fixed 3 points | constraints first, interval scoring, formal tie, sensitivity, reliability comparability → F5 |
| 12 | information value | `ask_value.py`, `QUESTION_ORDER`, research plan by "car × area" | VoI → F5 |
| 13 | report | report service computes numbers; writer + guard (016 N1) | admissible claims, `phrase_claims`, renderer → F4b |
| 14 | Trace, Snapshot | `policy_decisions` + `policy_configs` (PL3), `turn_understanding` (S3), CLI `turn show`, `policy why --replay` | steps for every node/op, Snapshot, `replay`/`re-evaluate`, `decision explain/whatif` → F2 (V6) |
| 15 | live dialogue UX1–UX13 | ANSWER_AND_REASK, STOP (S4b); language hysteresis | the rest → F3/F4b/F5 |
| 16 | ports, errors, configs | `Ports` (20+ fields), `Reference`, `Settings`, `provider_failure` classifier | narrow ports, composition root, typed configs per context, locales → F1–F3 |
| 17 | observability | Prometheus metrics for policy, understanding, turns; alerts | the metric set of source §17, cardinality test → F2/F3 |
| 18 | testing | unit, graph (fakes), golden policy, Hypothesis regression, understanding eval (nightly), behaviour diff | mutation score, extractor goldens, failure tests, replay regression, N-run LLM evals → F0–F5 |
| 19 | bugs | see above | — |
| 20 | phases | — | adapted in spec §D |
| 21 | ADRs | ADR-001…032 | ADR-033…047 (V3) |

## State of spec 013 at the freeze (S3, S4)

- **S3** (shadow understanding, done 2026-11-27): `Understander` + `validate_understanding` + `IntentResolver` ran
  beside the old interpreter; `turn_understanding` rows (migration 0027), metrics, CLI `turn show`. Eval on prompt
  v4: flash-lite answer 94 %, goals 89 %, all but action 72 %; gemini-3.6-flash goals 93 %, ≈ 77 %.
- **S4a** (done 2026-11-28, #165–#167): the understanding (gemini-3.6-flash) decides typed words; the old interpreter
  is the fallback; buttons keep the S3 shadow; CHECK re-read when a named make is missed; 25 s timeout, one retry.
- **S4b** (done 2026-11-29, #173): the policy reads `Situation.intent`; rules `stop`, `answer_and_reask`, goal rules;
  nodes `stop`, `answer_and_reask`; the web client accepts every action kind.
- **S4c** (T042, T043, T046) and T044/T045: not started → F3 (spec §E).
- Pre-prod since S3 (2026-11-27 … 29): 33 understanding rows (30 text, 3 buttons), 0 refused, 0 questions repeated,
  overrides: `cars_safety_net` 2, `option_from_ui` 2; dropped: `heard_rejections` 2. Goals since S4a: compare 17,
  stop 1, ask_general 1. Turn actions since S4a: ASK 23, REPORT 3, CONFIRM_INTAKE 1, STOP 1, ANSWER_AND_REASK 1.
  p95 latency of the understanding: 3.8 s (11-28, 22 rows), 8.3 s (11-29, 4 rows) — above the G4 bound; too few rows
  to judge. Known live misses still open: bug 8 (CX-60 settled silently).
