# Tasks — Spec 018 Chat v2

One step = one PR, merged to main without review (owner's standing rule), pre-prod redeployed after each step that
touches `src`, then a live replay of the owner's chats when the step touches a turn. Gate per PR: `scripts/check.sh`
green; structure ratchet does not grow (new packages at 0 entries); behaviour diff "differs 0" or only the outcomes
the PR lists; `check_checkpoints.py` 0 module paths; `specs/012-refactoring/checklists/pr-self-check.md` answered in
the body. Every migration: the owner's yes at its PR and a backup first. `acquisition/**` is never edited (spec §A).
Paths: `backend/src/automind/` unless stated; "src §N" = `source-spec.md` section N.

Order: F0 → F1 → F2 → F4a → F3 → F4b → F5. **Amended 2026-11-30 (spec §G):** F0 → F1 → G0 → S0 → S1 → S2 → S3 →
S4 → S5; the F2–F5 sections below are the content the slices carry (mapping in spec §G4), not an order of work.

## F0 — Safety net and critical bugs

- [x] T300 ADR-044 (src ADR-12, test strategy): levels of src §18 mapped onto today's harness (V1); mutation testing
  with `mutmut` nightly on new domain packages (`scripts/mutation.sh`, host crontab like `eval_understanding.sh`);
  N-run LLM evals; where golden files live (`backend/tests/golden/<area>/`).
- [x] T301 Golden files of today's text helpers and guard, each bug of src §19 as a strict xfail with its example:
  `dialog/phrases.yes_or_no/go_ahead/choose_for_me`, `domain/understanding/{amounts,distance,condition,
  energy_figures,cars_in_text,region}`, `replaces_a_car`, `dialog/guard.{numbers_in,_token_ok,sentences,_aliases,
  _subject}` (B1, B3–B5, B7, B8, B15–B17). One PR, tests only.
- [x] T302 **B1**: on a question that spends money (cost card, intake card with research, research limit) a typed
  reply is `UNKNOWN` unless it is an exact whole-phrase yes/no from the locale lexicon; `UNKNOWN` → one clarifying
  question with buttons, never a silent yes. Negation-aware ("давайте остановимся", "ok but stop" → no; "данные
  устарели" → UNKNOWN; "no problem, go on" → yes). Golden ≥ 18 phrases × 3 languages, 0 false yes. xfails of B1 removed.
  Done: `chat/domain/understanding/typed_answer.py` (YES / NO = a whole lexicon phrase, NO also after a contrast
  ending on a stop; UNCLEAR = a yes/no word but no phrase; OTHER = a new message). Limit: UNCLEAR → the limit asked
  once more with buttons (`route="clarify"` → `wait_limit`, payload `clarify: true`), a second UNCLEAR → stop. Cost
  card: a whole yes/no = the button, the rest → interpreter (never approves). Intake card unchanged: only a button
  confirms (spec 013 T012, G16 — its "stop" button confirms the cars, so a typed "нет" must not map to it).
- [x] T303 **B2**: approval is `Approval(plan_key, max_eur)` in the case's dialog state, not `cost_approved` of the
  turn: `plan_key` = hash of the planned jobs (variant × area); a policy pass confirms the cost again when the plan
  key differs or the estimate exceeds `max_eur`. Absorbs 015 PL5 (`research_declined` vs done split). Test: approve
  €X → limit → "добавь X5" → a new confirmation.
  Done: `chat/domain/case/approval.py` `Approval` on `CaseFile.approval` (no migration: case JSON, default None); a
  plan is covered when its jobs ⊆ the approved ones (a round's remainder, a removed car) and its estimate ≤ `max_eur`;
  `after_research` uses the approval up. `chat/domain/decision/research.py` `ResearchStatus` + `research_status`
  (015 T240/T241): `Situation.research` replaces `cost_approved` + `research_declined`; `StaleData`/`IntakeCard`
  match with `assert_never`; `research_declined` has one owner (assess, from `declined_plan`). Today "добавь X5"
  already re-shows the intake card (a new car resets it), so the graph test drives the live gap instead: yes at
  €0.40 → limit → typed message → the plan left costs €0.90 → cost card again (`tests/graph/
  test_approval_bound_to_plan.py`; on the old code it researched without asking). Limit: `plan_key` ignores depth
  and rounds, so a deeper plan of the same jobs within the approved sum is covered. 015 T242 (legacy regression
  removal) stays open: `decide` changed no outcome, the old flags map 1:1 onto the status in the test builder.
- [x] T304 **B3 + B4**: guard fail-closed — a number token the reader cannot read is a violation; the allowed pool is
  built from the report's typed numbers only (no JSON dump: ids, UUIDs, dates, URLs, fingerprints excluded). xfails
  of B3/B4 removed. (The guard is deleted at F4b; this keeps pre-prod safe until then.) Done (#182): `numbers_in`
  walks typed facts (keys never count; service keys and UUID/ISO-date/URL/hex tokens skipped); a written date such
  as "31.12.2026" is now dropped (fail-closed).
- [x] T305 **B10**: `dialog/runner.py` keeps follow-up tasks in a set cleaned by `add_done_callback`; no overwrite of
  `_follow_up`; test with many chats. **B21**: delete `dialog/agents.py` scopes, `scoped_tools`, `graph.MCP_TOOLS` if
  no caller (verify `delivery/mcp`). Done (#184): also `_tasks` cleaned on done, `build_graph(tools=)` and
  `ChatRunner.task()` removed.
- [x] T306 F0 acceptance: B1–B4 tests green; next-session updated; pre-prod replay of a cost card answered "давайте
  остановимся" → no research.
  Done 2026-11-30: golden + graph + dialog tests 639 passed, 35 strict xfails, 0 failed. Replay 2 on pre-prod
  (chat a815e28b, `COST_CONFIRM_THRESHOLD_EUR=0.05` for the run, ≈ €0.13): "Найди подробнее цены б/у, обслуживание
  и потерю стоимости по всем трём" → `CONFIRM_COST` €0.15 → typed "давайте остановимся" → 0 new `research_jobs`;
  the bot answered from the data it had (REPORT, €0.03). Threshold restored to €0.30 (default).

## F1 — Kernel, extractors, locales

- [x] T310 ADR-033 (src ADR-01, deterministic core and the LLM boundary), ADR-043 (src ADR-11, contexts and
  ownership, with spec §A frozen interface), ADR-046 (src ADR-14, extractors in code; Duckling / price-parser /
  dateparser evaluated against our golden set).
  Done: `docs/adr/ADR-033-deterministic-core.md`, `ADR-043-contexts-and-ownership.md`, `ADR-046-extractors-in-code.md`.
  Measured on `amounts_in.yaml` (17): today 11, price-parser 0.5.1 6, Duckling 8 (ru thousands and "тыс/к/млн"
  unread, no yearly rate on distances) → no external parser in F1; dateparser has no extractor to serve.
- [x] T311 Package skeleton: `conversation/`, `vehicle_identity/`, `evidence/`, `assessment/`, `reporting/`,
  `bootstrap/` each with `api.py`, `api_types.py`, `domain/`, `application/`, `infrastructure/`, README (purpose,
  API, invariants, owned data); import-linter contracts of src §4 rules 1–5, blocking for the new packages; mypy
  strict for them; structure ratchet at 0. Contract test of the frozen interface (spec §A): every module and name
  acquisition imports from outside its package still resolves.
  Done: `conversation`, `vehicle_identity`, `evidence`, `assessment`, `reporting` (+ `bootstrap/composition.py`, no
  layers: it is only the composition root). Contracts in `backend/.importlinter` (26 kept): `contexts-direction`,
  `context-layers` (api_types ← domain ← application ← api | infrastructure), `<context>-through-api` ×5 (delivery
  included), `context-domain-pure`, `contexts-not-on-old-chat`, `contexts-acquisition-via-evidence`,
  `evidence-acquisition-api-only`; each checked against a planted violation. Rule 4 (graph → own application) is
  added with `conversation/graph` at F3. mypy strict + `disallow_any_explicit` for domain/application/api/api_types.
  `tests/contract/test_frozen_interface.py`: the 116 names acquisition imports from outside resolve (lazy ones too).
  Behaviour diff 0, ratchet 1370 → 1370 (new 0).
- [x] T312 `shared/kernel`: ids (`CarKey`, `VariantId`, `FactId`, `ClaimId`, `SourceId`, `ChatId`, `TurnId`,
  `DecisionId`), `Money` (Decimal), `Lang` (ru/en/es), `Interval`, `Known[T] | Unknown(reason)`, outcome unions,
  `ExtractionConfidence`, `EvidenceQuality`, `ValueSpread`, `DecisionUncertainty`, `EvidenceCitation`, `OptionId`
  union (`PickVariant`, `RemoveCar`, `ChooseForMe`, `Yes`, `No`) with the parser of today's chip ids. Property tests.
  Done: `shared/kernel/{ids,money,lang,interval,known,uncertainty,citation,outcome,option_id}.py`, stdlib only
  (frozen dataclasses, StrEnum; new contract `shared-kernel-pure`, checked against a planted `import pydantic`), mypy
  strict + no explicit Any. Additions to the list: `MessageId` (anchor of `EvidenceCitation`), `UnknownReason`,
  `Robustness` + `DecisionUncertainty.flipped_by: tuple[FactId, …]` (ROBUST names none, SENSITIVE ≥ 1),
  `evidence_quality(source, extraction)` (never raises; INTERPRETED caps at C), explicit `rank` on every scale (enum
  text never compared), `CallLimitReached | SpendLimitReached` = `LimitReached`, `InsufficientData`. `OptionId` also
  has `PickGearbox` and `PickCondition` (today's `gb:` / `condition:` chips); the money/intake/limit card ids `yes`,
  `run`, `continue` / `no`, `stop`, `skip` read as `Yes()` / `No()`, and `option_id_text` writes canonical ids
  (`yes`/`no`) — the old chat keeps its own ids until F3 switches the chips. 61 tests (hypothesis: money exact and
  associative, cents within ½ cent, interval order, quality never raised, citation holds, every today's chip id read,
  parse ∘ write = identity, any text → None or a round-tripping option). No caller yet: behaviour diff 0, ratchet
  1370 → 1370. `ApplicabilityKey` and `Fingerprint` (source §5) come with their owners (F2/F4a).
- [x] T313 `shared/extract`: `Span`, `Extractor` protocol, `numbers.py` (word/digit boundaries, locale decimals and
  thousands), `NegationScope` (clause), lexicon loader from `locales/<lang>.yaml`; regex linter (no nested
  quantifiers without anchors) + 10 k-char performance test ≤ 5 ms per extractor.
  Done: `shared/extract/{span,extractor,numbers,patterns,lexicon,negation}.py` + `automind/locales/{ru,en,es}.yaml`
  (section `lexicon`: `clause.breaks`, `negation.cues`, `negation.whole_clause`, `negation.not_negating`; same keys in
  every language, checked by test). `Span` refuses bad offsets and `INTERPRETED`; `extract` returns a tuple;
  `contract_problems` checks spans against the source (each T315 extractor runs it). Numbers: one reading for ru/en/es
  (people mix formats), a single 3-digit group read as thousands with `alt_decimal` kept for multipliers ("1,500
  млн"); "31.12.2026" / "1.2.3" → `UnreadableNumber`, never a guess; no number glued to a letter on the left ("X5").
  Word boundaries are `patterns.whole_words` (012 code shape: run-time pattern builders live in `patterns.py`), not in
  `numbers.py` as ADR-046 put it. Negation: a cue negates to the clause end, a whole-clause cue ("дизель не нужен")
  the whole clause, `not_negating` phrases ("нет проблем", "why not") nothing; `fold` keeps offsets (ё→е, Latin
  accents, ’). New contract `shared-extract-pure` (kernel, stdlib, PyYAML); kernel forbidden to import extract.
  `scripts/lint_regex.py` in `check.sh` (module-level patterns of `shared/extract`, `conversation/domain/extractors`,
  `vehicle_identity/domain`; anchor = a mandatory element no other element matches). Performance: 8 adversarial
  10 k-char inputs, best of 5 ≤ 5 ms (worst today 2.9 ms, numbers on "1 23 1 23 …"). Mutation: mutmut 3.9,
  `scripts/mutation.sh` → `eval-runs/mutation/` (+ `mutation_report.py`), hypothesis profiles `ci` / `nightly` in
  `tests/conftest.py`; first run: `shared.extract` 99.7 % (2 equivalent marks), `shared.kernel` 82.3 % (36
  survivors + 9 unreached, left for F1 acceptance). 156 extract tests. No caller yet: behaviour diff 0, ratchet
  1370 → 1370.
- [x] T314 `locales/{ru,en,es}.yaml`: every user-visible string of `dialog/phrases.py`, `report_text.py`,
  `report_wording.py`, statuses and notices moved to keys; CI check: every key has all languages and parameters;
  AST linter: no literals in `status()` / `notice()` (B18 groundwork). `phrases.t()` reads the locales (wrapper).
  Done: `messages:` beside `lexicon:` in each locale file, 275 keys × 3 in groups `chat.*` (old PHRASES), `market.*`,
  `energy_input.*`, `report.*` (verdict, `label.*`, `suggestion.*`, `focus.*`, `area.*`, `electric.*`),
  `plan_warning.*`, `status.*`, `notice.*`. Moved texts are byte-identical (generated from the dicts, round-trip
  checked); dead `report_text.UNITS` deleted. `shared/messages`: `say(key, lang, **params)` (no params → the template
  as written; unknown language → English; unknown key / missing parameter → error), `has(key)`; `catalogs()` reads all
  languages once and refuses any disagreement (missing key, different parameters, `{x:.2f}` / `{}` / `{x!r}`), so a
  gap stops the app at start; test `tests/unit/shared/messages`. Contract `shared-messages-pure` (kernel, stdlib,
  PyYAML); kernel and context domains may not import it (they name keys, ADR-033). `phrases.t/has/market_name/
  energy_input`, `report_text.tr/label/area_label`, `DialogWording.plan_warning` are wrappers. `scripts/lint_user_text.py`
  in check.sh (AST: a string constant with a letter, f-string, concatenation, `.format` in the text of `status()` /
  `notice()`; all of `src/automind` but `acquisition`). Behaviour changes (all said in the person's language now):
  every progress line (was English in every chat: "Done", "Understanding your message", …; "Researching N car(s):"
  lists areas by their names, "specs" → "specifications"), the plan's warnings (old car, not sold in Spain), the
  resolver's "please tell me the generation or year" notice, "Not assessable with data", the implausible ownership
  cost notice (now "an ownership cost of €X a year looks wrong", the range dropped; `checked_costs` returns the
  rejected estimates instead of writing notices). Node inputs gained `language` (load_case: the previous turn's,
  read before the reset; assess, plan_research, collect_round, select_candidates); contract table regenerated. Still
  English (outside T314): the research engine's own progress lines (acquisition's callback texts; F4a evidence
  adapter), the v1 fallback questions, "now" in a generation's years ("2019–now"). Ratchet 1370 → 1369
  (`phrases.py` 637 → 111 lines).
- [ ] T315 Extractors (one PR each or two per PR, each ≥ 50 golden examples per language incl. negations, mutation
  ≥ 80 %, old function becomes a wrapper): `YesNo` (replaces T302's lexicon match), `Amount` (B5), `Distance`,
  `Condition` (B15), `EnergyFigure` (B8), `CarMentions` (B7), `ReplacesOwnCar` (B15), `Region`, `EngineSpec`
  (`engine_hints`, `ladder.engine_code`, `parse_engine`).
- [ ] T316 Callers moved onto the extractors; the wrappers and the old modules deleted (`domain/understanding/{amounts,
  distance,condition,energy_figures,cars_in_text,region,yes_no}`, `phrases.yes_or_no/go_ahead/choose_for_me`);
  F1 acceptance numbers in the PR.

## G0 and the slices (amendment 2026-11-30, spec §G)

Gate per slice PR, in addition to the gate above: `scripts/check_core.sh` green (first step of `scripts/check.sh`
once G0 is merged); the DoD of `docs/architecture/SPEC.md` §9; no file of `guard/PROTECTED` changed (if one has
to, stop and write which rule blocks, for the owner's `architecture-change` PR).

- [ ] G0 **The owner's PR**: the etalon and its guard (`docs/architecture/SPEC.md`, `backend/src/automind/core`,
  `backend/tests/core`, `guard/`, `tools/etalon_lock.py`, `scripts/check_core.sh`, `.claude/settings.json`,
  `.github/`, `AGENTS.md`, `CLAUDE.md`, `zen-engine` dependency), label `architecture-change`, committed by the owner
  from the agent's patch (checked 2026-11-30: `scripts/check.sh` green, 3230 passed incl. 491 of the core; Docker
  `check` stage green). After the merge, on GitHub (owner): branch protection, the label, an agent account without
  admin; SPEC.md paths (`backend/…`, `scripts/check.sh`, P5 scope, the per-slice flag) updated by the architect.
- [x] T400 ADR-034 (ZEN: tables, outcomes, `Unknown` as a fact value, totality, trace), ADR-043 rewritten for
  `core`, ADR-048 (the per-slice flag); spec §G and this plan (the amendment PR).
- [ ] T401 **S0 `version_confirmation`**, characterization first:
  - [x] the table against the REAL legacy code on its full grid
    (`backend/tests/core/characterization/test_version_confirmation_legacy.py`: `auto_resolve` →
    `needs_confirmation` → `prepare_variants`, resolver and catalogue stubbed): 79 of 80 equal. The one difference
    (`unknown_model`, the catalogue now finds one version of a new car: legacy takes it, the table kept asking) —
    owner 2026-12-01: legacy is right; the row `unknown-now-found` comes in the owner's PR
    (`~/Desktop/s0-table-unknown-now-found.patch`), which also removes the `KNOWN_DIFFERENCES` entry;
  - [x] ids per §G3 (`core.kernel` is the home; the bridge converts from `shared.kernel`);
  - [x] the five context packages of T311 and their import-linter contracts and mypy overrides deleted (in the
    owner's PR `arch/s0-transition-domain`, which drops their paths from `scripts/check.sh`);
  - [x] domain of the transition (owner's PR): `reopen`, `reidentify`, rows `unknown-now-found` and `all-rejected`
    (`AllRejected`), `Case.sync_cars` (`CarIdentity`: named version + rejections, `Aspect.TRIM`; `TooManyCars`),
    `Car.stated_version` from what was named, `Case.confirm_cars`, the grid through the aggregate; B22, B23
    registered (spec §G6).
- [x] T402 S0 adapters (T402a `LegacyCatalogue` #204, T402b `case_v2` + `LegacyCases` #205, T402c reply mapper): `adapters/legacy` (`CaseFile.case_v2` ↔ `Case` behind `CaseRepository`, `sync_cars` on load,
  the projection written only, a differing projection → `ContractError` + metric; flagged chats: the core owns the
  versions, legacy reads the projection), `VersionCatalogue` over `vehicle_variants` + resolver (`Source.RESOLVER`
  always confirmed), the reply mapper (`choice` → `button`/`text`, `edit_field` leaves the subgraph, unknown ids read
  as words).
  The real `VersionCatalogue` adapter excludes rejections on **every** aspect (model, generation, version, trim,
  engine, gearbox, drive — legacy `exclude_rejected` on the variant's facts), one test per aspect; every version
  rejected → `AllRejected`.
- [ ] ~~T403 S0 subgraph in the live graph, in shadow until S1~~ — **replaced 2026-12-04** by T403a/b/c (spec 019
  §3, D11–D13, D18, D20; ADR-049: no flag, no shadow, the slice deletes its legacy code in its PR). Criterion #1
  (019 §1, C1–C9) is part of the gate of every task below; each PR carries the slice checklist "what is configurable
  without code" (C8).
  - [x] T403-owner **owner's patch first** (protected; merged as #210 together with T403c-owner): `board/fragment.py` (`Fragment[E]`, `NodeKind.STEP/WAIT`,
    `NodeSpec`, `entries`, `Route[E]`) + tests; `adapters/langgraph/**` (`WAIT` → interrupt, assembly from
    fragments). The agent prepares it on `~/Desktop` with a README; the owner commits with `architecture-change`.
  - [x] T403a **1a — the graph from fragments, behaviour diff 0** (019 §3.1–§3.3; done 2026-12-04: the live graph
    is built by `core/app/graph.py` — legacy as `Opaque` (`core/adapters/legacy/graph.py`), board channel with
    `merge_board`, `TurnGraph` turn entry; node/edge shape identical; C8 checks in `tests/core/app/test_constitution.py`
    for the owner to move into `architecture/`; seams come with their first user in 1b): `app/graph.py` generic
    `build_graph` + `CONNECTIONS` (no feature names in the builder); assembly checks at start (unique names, routes
    total over the exit enum, every exit connected or a declared turn end, every referenced entry declared, every
    node reachable, one `STEP` after a `WAIT`, board connectivity on every path — C9); `WAIT` idempotent (two resumes
    → one case write); board lifetime: `board: TurnBoard` channel in `TurnState` with a per-section reducer, reset at
    turn entry to `turn` + `guarded_input` (written by the turn entry), no section of a `domain/case` type; legacy
    nodes as a fragment, seams in `core/adapters/legacy/seams.py` (listed in an AST test, the only core nodes that
    write `TurnState` fields); route totality test and AST tests of routes and business modules (C8).
  - [x] T403b **1b — S0 live** (019 §3.4; merged #216 2026-12-18, pre-prod redeployed 2026-12-24, live replay blocked by Gemini 402): fragment `versions` (`prepare` STEP → `wait` WAIT → `apply` STEP) in
    place of the legacy nodes; deleted in the same PR: `needs_confirmation` (`chat/dialog/policy/rules/confirm.py`),
    legacy `prepare_variants` / `apply_variants`, `CaseCar.resolution` writes by legacy code, the version re-check of
    `revalidation`; `LegacyCases` `LIVE` only (`SHADOW` and its metric deleted; `case_v2` + projection stay until
    S5); intake card yes → `Case.confirm_cars()` through `app`; the identification ladder (`open_world`,
    `intake/pick.py`) writes `CarIdentity`, not the version (D20; AST test: `variant_id` / `resolution` written only
    by the bridge); named gearbox, drive, trim level in `CarIdentity`, their change reidentifies through
    `Case.sync_cars` (D21); metric `automind_core_offsale_kept_total` (D23, threshold: owner); card keys in
    `locales/*.yaml`; scenario test on LangGraph with a checkpoint; behaviour diff with the intended changes listed;
    checkpoint reset announced; redeploy + live replay of the owner's chat (paid: owner's yes per run).
  - [x] T403c-owner owner's patch for alternatives (merged as #210) (protected, the agent prepares it, 019 §3.5, §7): fact `lead`
    (`none | single | clear | narrow`) and the facts model links in `domain/case/decisions.py`, `Found.siblings` in
    `variant.py`, `versioning.py`, table `version_alternatives` + golden per row, `version_decision` rows
    `ambiguous` (`lead = narrow`) and `only-fit` (`lead ∈ {single, clear}`), the shared-grid test of both tables,
    `etalon.lock`. Numbers 3 / 5 / 3 (Q3, confirmed).
  - [x] T403c **1c — alternatives live**: the catalogue adapter returns all non-rejected candidates and fills
    `siblings`; `lead` boundaries in `config/versions.yaml` (schema at load, hash in the trace); the domain shows
    `min(alternatives, source size in the circle)`; the comparison with legacy on the grid lists the one intended
    difference (alternatives for a used car with a clear winner and for the resolver).
    Done 2026-12-24: `config/versions.yaml` `lead.clear_margin` (was `UNIQUE_MARGIN`), `VersionsConfig` checked at
    load; one version handed over (`Lead.SINGLE`) carries the model's other versions as `siblings`
    (`assessment.model_versions`, rejections and contradictions left out); the file's hash is logged with every
    lookup (`core.catalogue … versions_yaml=`; `RuleTrace` has no parameter slot — owner, protected);
    `tests/core/adapters/test_alternatives_live.py` compares 1b and 1c on 8 lookup shapes: only `used-one`,
    `resolver-new`, `resolver-used` differ (the used car with a clear winner already got its list in 1b).
- [ ] ~~T404 S0 legacy path deleted 14 days after 100 % of new chats~~ — **cancelled 2026-12-04** (ADR-049): the
  legacy S0 path is deleted in T403b.
- [ ] T410 S1 `clarification` (B23: a clarifying question when every version is
  rejected; `VariantRef` gets the version's attributes and a confirmed version is reset only when a hint contradicts
  it; plan written when S0 is live: `Clarification` in `Case` with attempts, tables
  `clarification_step`, `essential_questions`; replaces `intake/steps.py`, `IntakeStep`, `MissingEssentials`,
  `ask_node`).
- [ ] T420 S2 `research_approval` (approval of a plan and a sum in `Case`; tables `intake_card_needed`,
  `cost_confirmation`; replaces the intake and cost cards).
- [ ] T430 S3 `reading` (uses T315/T316; T351–T353 content; `intent_resolution`; first validation-kind table decides
  `collect` vs one table per check, spec §G2).
- [ ] T440 S4 `next_action` (T323 content, B20; T322 Decision Trace live before it).
- [ ] T450 S5 `assessment` / `research` / `report` — facts and sources behind their own port, the case holds
  references (spec §G3); planned as slices when S4 is done (T340–T344, T360–T364, T370–T374 content).

## Spec 019 steps 2 and 3 (after T403c, before T410; order D18)

Gate: the gate above plus criterion #1 (spec 019 §1, C1–C9): every decision a ZEN table with golden rows,
totality and no dead rows (C4), a trace of table / prompt / parameter hashes (C5), class A data proposed by the agent
and merged by the owner, class H only the owner's (C6, C7).

**Step 2 — guardrails, one module (019 §4, D14).**
- [ ] T460 plan of step 2: exact layout in the etalon's shape (verdicts in the domain, `features/guardrails/rules/`
  with `input_gate`, `output_gate`, `untrusted_gate`, a port for the gateway); the map of model calls G1–G5
  re-checked against the code.
- [ ] T461 `check_input` in the `app` wrapper before the board (019 §4.4): facts `awaiting`, `fits_expected` (T315
  extractors), `lang`, `length`, `junk`, `injection`, `pii`, `topic` (parameters in YAML, decisions in `input_gate`);
  turn entry writes `turn` + `guarded_input`; resume path with `ResumeVerdict` (`Answer`, `Utterance`, `Hold`);
  redaction before the board, checkpoint, prompt, log and trace; the 2000-character cut of `delivery/web/ws.py`
  becomes a `Trimmed` verdict; topic classifier G4 and embeddings G5 (`embed(EmbedRequest) -> Vectors`) counted in
  the turn's budget and trace.
- [ ] T462 `prompt_for` + `check_output` (019 §4.3): `GuardedPrompt`, `Unchecked[T]` built only inside the module
  (AST tests on constructors and on the private value), the gateway accepts only `GuardedPrompt`; `chat/dialog/guard.py`
  becomes `check_output` with its rules as data, then deleted; all 8 G1 calls go through it; import-linter: only
  guardrails and `GuardedLLM` import the gateway.
- [ ] T463 untrusted content (019 §4.5): `check_untrusted` → `CheckedPage | Dropped` for every page before a prompt;
  reader output checked value-by-value against the page; `GuardedLLM` (coarse check) wraps the LLM port handed to
  `acquisition` (G2, test on `live_ports`); G3 kept as a listed exception with its deadline (before S5).
- [ ] T464 class H to `config/owner/` (019 §4.6, C7): deny-list (out of `search.yaml`), money thresholds, token
  budgets, log and retention policy, model ids; CODEOWNERS and the agent's deny-list on `config/owner/**` are the
  owner's PR.

**Step 3 — the search pyramid (019 §5, D15, D16, D22).**
- [ ] T470 golden search set per language (ru, es, en: typos, transliteration, codes, partial names, wishes);
  measure today's rapidfuzz on it (recall@5, false `take`, needless `web`); the agent proposes acceptance thresholds,
  the owner approves (D22).
- [ ] T471 port `VersionSearch` with its own index table in the core: initial load, update in the same call when the
  resolver writes a version, nightly reconciliation by row hash (engine writes visible within a day, accepted);
  `acquisition/**` not edited.
- [ ] T472 `Identify` (019 §5.3): L0a normalisation (`aliases.yaml`, `makes.yaml`, `models.yaml`), L0b exact code
  index, L1 `pg_trgm` with similarity buckets as fact parameters; table `search_escalation` (`take`, `propose`,
  `ask`, `web`); the level switches on only when the golden set passes.
- [ ] T473 web level (019 §5.6): Serper → Gemini reader through `check_untrusted`, cache `search_cache`, deny-list
  (class H), a link per fact; Gemini's built-in search only as the eval reference (D16).
- [ ] T474 `Recommend` (019 §5.4): attribute filter over the catalogue (`unknown` facts for missing attributes, the
  table decides ask / search / drop), `pgvector` ranking of the free part of the wish, embedding model id and index
  version in the trace (class H); constitution Principle X as amended in 2.0.0.

## F2 — Rules engine, Trace, case model

Superseded as an order (spec §G4): T320 is void (ZEN, D6); T321 is the etalon's `DecisionEngine` port + ZEN
adapter; T322 stays (cross-cutting, before S4); T323 → S4; T324 → S0/S1/S2 (`Case` grows per slice; process state
goes to the board); T325 → S5; T326 → any slice; T327's numbers are checked per slice.

- [ ] T320 ADR-034 (CEL, Kleene layer, rule file format, `ExpressionEvaluator` port; spike: `cel-expr-python` on
  Python 3.13 in the app image — if it does not install, the fallback evaluator behind the same port is decided here),
  ADR-037 (Trace + Snapshot, storage, retention, masking), ADR-038 (fail-closed, five outcomes, INSUFFICIENT_DATA /
  REQUIRES_REVIEW).
- [ ] T321 `shared/rules`: `Rule`, `Ruleset` (kinds validation / applicability / policy / routing / claim_check with
  the combination semantics of src §7), `RuleOutcome` (PASS/FAIL/UNKNOWN/NOT_APPLICABLE/ERROR), criticality,
  `on_unknown` fallback, loader compiling expressions against a facts schema at start (unknown field → no start),
  rule tests (positive/negative/boundary/unknown) required, static overlap check per priority; CLI
  `python -m automind.delivery.cli.rules lint | why <decision_id> | diff <old> <new> --on <dataset>`. Property tests
  (Kleene tables, ERROR never PASS).
- [ ] T322 `shared/trace`: `DecisionStep` (src §14 fields), `DecisionSnapshot`, artifact store by hash, `replay`
  mode; migration (owner's yes): `decision_steps`, `decision_snapshots`, `artifacts`; `DecisionRecord` and
  `UnderstandingRecord` written as steps (old tables kept read-only until F3 end). CLI `decision explain <id>`,
  `decision whatif <id> --fact …` (after F5 for scores).
- [ ] T323 The policy as YAML rule sets `conversation/rules/policy/*.yaml` (today's 18 rules incl. stop,
  answer_and_reask, goal rules) evaluated by `shared/rules`; regression: replay of every `policy_decisions` row and
  of the golden fixtures gives the same action, except changes listed in an ADR; `dialog/policy/rules/*.py`,
  `decide.py` deleted. B20 (no silent "compare").
- [ ] T324 Case model in `conversation/domain`: `Case` (with `Provenance` per profile field), `DialogState` (open
  question, asked, language, last report, approvals), `Attempts`; `CaseCar` as the discriminated union
  `Described | Proposed | Confirmed | Unknown` with methods returning domain events (no `Confirmed` without a
  `VariantRef`, no `Confirmed` without the person or evidence: bug 8); `LegacyCaseReader` (old `CaseFile` →
  three aggregates, `legacy_extra`); the case repository stores the event journal. Hypothesis: legacy round trip.
- [ ] T325 `Fingerprint(case_hash, data_versions, lang, depth, rules/config versions)` (B6); typed configs per context
  (`TurnBudgets`, `LlmOperations`, `ScoringConfig`, `TcoRates`, `FreshnessConfig`, `VoiConfig`, `CatalogueConfig`)
  checked at start (budget hierarchy, weights sum 1, monotone utilities); `Reference` split.
- [ ] T326 B14: every `except Exception` in report service and the rest of chat either names its exception or sits
  at the turn boundary with log + metric; linter rule for domain/application. The invented `vehicle_variants` row
  f28fe7f7 removed with its dependents (owner's yes, backup) — 013 T057.
- [ ] T327 F2 acceptance: Trace for every policy decision; replay 100 % on the regression set; domain strict without
  `Any`; mutation domain + rules ≥ 80 %; old `domain/case/*` deleted or reduced to the legacy reader.

## F4a — Fact model (chat side, over acquisition.api)

- [ ] T340 ADR-036 (src ADR-04): applicability table by attribute, independence (origin groups from publisher /
  near-duplicate hash / citation; `Unknown` origin when acquisition does not say), conflict policy, freshness by
  attribute class, quality scale A–D, caps for what acquisition does not give (V4).
- [ ] T341 `evidence/domain`: `Source`, `Observation`, `Claim`, `Evidence`, `Fact`, `Inference`, `Assumption`,
  `Conflict`, `ApplicabilityKey`, `ApplicabilityMatch`, rule sets `evidence/rules/{plausibility,applicability,
  conflict,quality}/*.yaml`; property tests (same origin never raises quality; re-extraction no new Claim).
- [ ] T342 `evidence/infrastructure/acquisition_adapter.py`: maps `acquisition.api.car_data` (`values`, `claims` with
  `EvidenceRow`, `stats`, `issues`, `reviews`, `maintenance`, `retention`, `used_prices`, `manufacturer_facts`),
  `evidence_refs`, `stale_areas`, `acquire` into the fact model; fact store (append-only, `data_version` per variant,
  migration with the owner's yes); `FactsChanged` event. Old data → Claims with `MODEL_LINE`, quality ≤ C.
- [ ] T343 The 25 chat modules (coverage-audit list) read facts through `evidence.api` / the adapter; contract:
  only `automind.evidence.infrastructure` imports `automind.acquisition`; the frozen interface of spec §A kept.
- [ ] T344 F4a acceptance: 0 facts without provenance; report numbers unchanged on the behaviour diff (the adapter
  is a re-reading, not a behaviour change), or the changes listed.

## F3 — LLM contract and the new graph

- [ ] T350 ADR-035 (src ADR-03, operations, limits, degradations, injection), ADR-042 (src ADR-10, automaton,
  `step_key`, outbox, recomputation), ADR-047 (src ADR-15, shadow and old interpreter removal: criteria and date).
- [ ] T351 `conversation/infrastructure/llm_operations.py`: the catalogue `understand`, `interpret_reply`,
  `resolve_version` (vehicle_identity), `phrase_claims` and `answer_general` (reporting) with schema, model +
  fallback model, token/time/price limits, prompt+schema+eval versioned in `prompts/<operation>/v<N>/`; degradations
  of src §9; every call a Trace step; config check of the budget hierarchy at start.
- [ ] T352 Understanding with grounding: `Reading` with `EvidenceCitation` per candidate; `conversation.reading`
  rules (citation found, extractor agrees, not negated, plausible, no conflict); completeness retry once (src §8.5);
  language hysteresis rule; `CaseView` projection with a token budget. Eval: the 148-case set re-labelled to the new
  outputs; ≥ today's numbers (answer 94 %, goals 93 %).
- [ ] T353 Fast path: buttons → `OptionId`; short reply to the open question → `YesNo`/`Choice` extractor, `UNKNOWN`
  → `interpret_reply`, again `UNKNOWN` → clarifying question with buttons (013 T042/T046 done here).
- [ ] T354 Turn automaton `conversation/domain/turn_state_machine.py` (states and transitions of src §10, external
  projection to `TurnStatus`); routing rules `conversation/rules/routing/*.yaml` (exactly one route); property test
  of random event sequences (duplicates, restarts) — no unlisted transition, no repeated side effect, no budget
  overrun.
- [ ] T355 New graph `conversation/graph/`: routes of src §10, thin nodes (5–15 lines, one application scenario
  each), strict `TurnState` (no `SkipValidation`, B13), `ConfirmationCard` (one per comparison), `step_key` + outbox
  for events, case writes and jobs (B12), budget extensions in the checkpoint (B11), a typed reply resets the turn
  (B9), `answer_general` sees the case (B19), statuses and notices from locales (B18); composition root
  `bootstrap/composition.py` + `compose_fakes()`; per-chat flag: new chats on the new graph.
- [ ] T356 Scenario tests per route (LLM calls exactly as src §1, stops, automaton states), failure tests of src §18,
  UX1–UX7; the 017 interaction contracts as scenario rows (every button and answer has a route and a test).
- [ ] T357 Switch all chats; delete the old graph (`dialog/graph.py`, `dialog/nodes/*`, `dialog/contract/*`,
  `dialog/state.py`, `dialog/turn/*` replaced parts, `understanding_shadow.py`, `application/services/
  interpretation/*`, `application/services/understanding/as_interpretation.py`, `request_kind` / `Interpretation`),
  drop `policy_decisions` / `turn_understanding` after their rows moved to steps (owner's yes). F3 acceptance.

## F4b — Report on admissible claims

- [ ] T360 ADR-045 (src ADR-13): candidate construction rules, required claims, the bounds of free text.
- [ ] T361 `reporting/domain`: `ReportFacts` from `Assessment` (facts + `Inference` with derivation rules: difference,
  percent, payback, kW ↔ hp), `claim_candidates.py` (ADVANTAGE only when score intervals are apart by > δ, TIE,
  TRADEOFF, CAVEAT, VERDICT, USER_LINK; required marks), rule set `reporting/rules/claims/*.yaml` (src §13 table).
- [ ] T362 `phrase_claims` operation (one prompt replaces the four `reporter_*`), one repair round, locale template
  fallback; renderer with locale number formatting (precision from the fact, intervals as ranges); `Computed` cache by
  fingerprint ("nothing new" and follow-ups from the cache, UX10); `answer_general` numbers fail-closed.
- [ ] T363 Web client: report blocks for claims, assumptions with "change", excluded criteria (`frontend/src/lib/
  protocol.ts`, components, vitest).
- [ ] T364 Delete `dialog/guard.py`, `phrases.py` (what is left), `report_text.py`, `report_writer.py`,
  `report_followup.py`, `report_wording.py`, `agents.SCOPES`; F4b acceptance (incl. LLM judge vs v1 on the same set;
  the MHEV / LCI wording items of next-session as claims).

## F5 — Assessment and information value

- [ ] T370 ADR-040 (src ADR-08: utility anchor points per segment, persona weights, δ, sensitivity threshold,
  reliability method), ADR-041 (src ADR-09: priors, uniform assumption, violation penalty, θ, baseline areas).
- [ ] T371 `assessment/domain/constraints` (SATISFIED / VIOLATED / AT_RISK / UNKNOWN per car; feasibility moved
  here), `scoring` (monotone piecewise-linear utilities, intervals by endpoints, coverage threshold →
  INSUFFICIENT_DATA), `verdict` (Δ intervals, ROBUST / SENSITIVE / UNDECIDED, three-plus cars), `sensitivity`
  (minimal weight change); property tests (monotonicity, symmetry, VIOLATED never wins).
- [ ] T372 `assessment/domain/reliability`: rates only, comparability conditions, Wilson intervals, `Unknown` when
  no history; TCO and energy moved from `domain/cost` with `Money` and intervals; drag-race simulator calibrated
  against claimed 0–100 (next-session open point).
- [ ] T373 `assessment/domain/voi`: EVR per attribute (exact over breakpoints), job value and priority, round
  algorithm and stopping, profile questions by EVR (≤ 2, the rest visible assumptions); research jobs still run via
  `acquisition.api.acquire` through the evidence adapter. Delete `domain/assessment/ask_value.py`, `QUESTION_ORDER`,
  `policy` intake question order.
- [ ] T374 Expert eval set of comparisons (owner labels winner / tie / depends; size decided in ADR-040), backtest
  "VoI vs all areas" on saved cases; F5 acceptance numbers; UX2, UX10, UX11.

## After 018

The remaining `chat/` package holds only the frozen interface of spec §A (re-exports). The acquisition spec (012
A4c on, the physics rpm check for diesel MHEV, the source pyramid of 017 SP) is the next step after 018.
