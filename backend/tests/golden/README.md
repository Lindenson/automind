# Golden dialogues (FR-046, SC-001, SC-002)

Scripted conversations with expected actions, case-file fields and resolved variants per turn
(not prose). Format: `schema.py`; runner: `runner.py`.

| ID | What it checks |
|---|---|
| G1 `g1_bigster_prado` | Asks the used Prado's age → J150 (never J250) → confirm → buyer report from cache → "status" from context → "I meant the used 150" changes nothing |
| G2 `g2_bmw_vs_golf_age20` | Russian in/out; age 20, city + mountains → performance persona; years → F30 and Mk7.5 |
| G3 `g3_persona_expert` | "the same, but I'm a car engineer" → expert order (engineering first), no research |
| G4 `g4_buyer_followup` | "and for a smart buyer?" → buyer order, nothing researched, no repeated report |
| G5 `g5_add_third_car` | Adding the Tesla researches only the Tesla; a 4th car → "which 3?" |
| G6 `g6_no_repeat` | Same request twice → "nothing new", no repeated report |
| G7 `g7_cost_confirmation` | Deep research of 3 uncached cars asks for cost confirmation first; skip → no research; cap €1.00 |
| G8 `g8_byd_vs_ateca` | Spec 006 incident: energy line for the plug-in and the petrol car, weighted 0.9 l never priced, ZERO vs C, break-even with the active subsidy named, BYD resale "insufficient data", FR-022 metric |
| G9 `g9_model3_vs_320d` | BEV vs diesel on one €/100 km scale; only the Tesla in the electric section |
| G10 `g10_mg4_vs_id3` | Two BEVs, the same electric rows; MG resale "insufficient data for this brand" |
| G11 `g11_rav4_vs_sportage_phev` | The HEV has no electric share; the plug-in splits electricity and petrol; ECO vs ZERO; no range check for a plug-in |
| G12 `g12_used_leaf` | Used BEV: energy line, ZERO, no invented battery health |
| G13 `g13_clase_c_cx60` | Spec 013, chat d170b861: "Clase C" stays C-Class (not E-Class); "ты не нашел … отменяй поиск" stops; CX-60 not settled silently |
| G14 `g14_mx30_rev_url` | Spec 013, chat 4bb83866: MX-30 R-EV + the person's page never settles the BEV; a complaint changes tactic |
| G15 `g15_i10_manual` | Spec 013 bugs 6–8: a complaint is not an answer, no repeated question, no silent "manual" |
| G16 `g16_no_on_card` | Spec 013 B3: a typed "нет" on the intake card never confirms the cars |
| G17 `g17_question_during_question` | Spec 013 B4: "а что такое DSG?" / "давай сравним с BMW" while a version question is open |

G13–G17 start red: a turn marked `known_bug` must fail (strict — once a fix makes it pass, the marker has to be
removed); the dialogue is reported xfail while every marked turn fails. A turn fixed over several steps keeps the
checks of a later step in `later:` blocks (each with its own `known_bug`, strict the same way) while its `expect`
gates now (g13 turn 2 since S2: the rejection is heard; the stop and the CX-60 settle wait for S4/S5). They seed the caches the chat saw
(`lineups:`, `model_versions:`, catalogue rows), which wires the line-up look-up and the versions store
(`seeding.py`); the spec 013 checks (`cars:`, `reply_kind`, `not_repeated`, `stopped`, `reply_not_contains`) live in
`quality.py`.

G8 also found two real bugs: in a two-car message the engine words of one car went to the other ("BYD Seal U
DM-i or SEAT Ateca 1.5 TSI" gave the Ateca a DM-i engine), and G11 found the feasibility range check applied to
a plug-in hybrid. Both are fixed.

## Text helpers and guard (spec 018 T301, ADR-044 §4)

`text_helpers/<function>.yaml` and `guard/<function>.yaml`: one file per function, cases
`{<inputs>, expect, tags, lang?, bug?}` (loader `cases.py`, runners `text_helpers/test_text_helpers.py`,
`guard/test_guard_golden.py`). A case with `bug:` is a strict xfail (`xfail_strict = true`, `raises=AssertionError`):
the fix that makes it pass must remove the key. `B<n>` = the bug register of `specs/018-chat-v2/source-spec.md` §19;
`N<n>` = defects these goldens found that the register lacks:

| ID | Function | Defect | Example | Fixed by |
|---|---|---|---|---|
| N1 | `phrases.go_ahead` | no negation: a "go" word anywhere moves on | "не надо дальше", "don't continue" → true | F1 `YesNo` / T353 fast path |
| N2 | `phrases.choose_for_me` | no negation | "мне не всё равно", "не любой" → true | F1 T315 |
| N3 | `understanding.region_of` | inflected Russian names not read | "живу в Мадриде" → null | F1 `Region` |
| N4 | `understanding.amounts_in` | a range applies the multiplier to its upper end only | "25-30 тыс" → {25, 30000} | F1 `Amount` |
| N5 | `understanding.parse_distance` | a daily distance is not read | "50 км в день" → null | F1 `Distance` |

A key name such as `l100` putting 100 into the guard's pool is filed under B4 (a service number).

`text_helpers/typed_answer.yaml` (spec 018 T302) is the money question's set: a typed reply on the research limit
or the cost card → `yes | no | unclear | other` (`chat.domain.understanding.typed_answer`), 99 cases, ≥ 18 per
language; `test_typed_answer_never_a_false_yes` is the F0 acceptance (0 false "yes"). B1 is fixed: its cases in
`yes_or_no.yaml` are plain cases now.

## Running

```bash
uv run pytest tests/golden                       # replay: scripted model outputs + fixture search (free)
GOLDEN_VERBOSE=1 uv run pytest -s tests/golden   # with per-turn action, case, variants, duration
uv run pytest tests/golden -m live               # real models + Tavily (costs money)
uv run pytest tests/golden -m live --record      # also rewrite the cassettes from the live outputs
```

The cassettes in `cassettes/` are hand-written to match the live model behaviour; the live run validates
them against the real models (see below).

## Live run — 2026-11-02

All 7 dialogues **passed** with `openai:gpt-5.4` (interpreter, reporter, answerer) and
`openai:gpt-5.4-mini` (asker, resolver, extractor, validator), real Tavily search.

- Total: 20 turns, 2 min 13 s, **≈ €0.45** (estimate: `config/prices.yaml` holds placeholder prices).
- Earlier live runs found and fixed two real problems: a correction without the age reset a confirmed
  car (now the known context is kept), and `model: "Golf GTI"` duplicated a catalog entry (now model
  lines are matched by prefix).

| Measure | Target | Live result |
|---|---|---|
| Answers from cache (REPORT / ANSWER_FROM_CONTEXT, no research) | ≤ 15 s p90 (SC-004) | 3.8–8.6 s (max 8.6 s) ✅ |
| Weight change via chat ("if I prefer status") | ≤ 5 s (SC-009) | 5.8 s ❌ — two model calls (understand + answer); the recompute itself takes milliseconds. Via the case panel the weights apply instantly and the next message recomputes. |
| Research of one new car at Standard depth (G5, Tesla) | — | 24.5 s, 16 model calls, 7 searches, €0.14 |
| New 2-car comparison at Standard depth | ≤ 3 min p90 over ≥ 5 runs (SC-005) | **not measured yet** — needs ≈ €1–2 of live research; run on request |

Durations are stored per turn in `turns.duration_ms`.
