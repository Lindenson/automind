# Next session: start here (2026-12-24: parked — 1b merged and deployed, live chat blocked by Gemini credits)

**State.** Main = `03962a6` (#216 1b merged 2026-12-18). Nothing open of ours: no PR, every branch merged
(`owner-019-seams`, `origin/arch/s0-transition-domain` are the owner's). `scripts/check.sh` green on main.
Pre-prod redeployed 2026-12-24 on main (backup `backups/automind-20261224-113958.sql.gz`, no new migrations),
app + worker healthy, monitoring up. **But every model call fails:** the paid Gemini key returns
`402 Your prepayment credits are depleted` (checked 2026-12-24 with a 5-token call). Until it is topped up in
AI Studio (or models switched in `backend/config/models.yaml`), pre-prod accepts a chat but cannot answer it.

**Do next (when resumed):**
1. Owner tops up Gemini → a live replay of the owner's chats on pre-prod (paid: owner's yes per run).
2. 1c — alternatives live (T403c agent part, spec 019 §3.5): the catalogue adapter returns all non-rejected
   candidates, `siblings`, `UNIQUE_MARGIN` → `config/versions.yaml`.
3. Step 2 — guardrails as one module (spec 019 §4; T460–T464).
4. Step 3 — search pyramid (spec 019 §5; T470–T474).
5. Then T410+ (S1 and further slices of spec 018).

Still open: D23 threshold (owner); `tests/core/app/test_constitution.py` → `tests/core/architecture/` (owner);
known bug 10 (a complaint re-asks the intake questions, S4).


# Next session: start here (2026-12-18: 1b cut-over done on `019-1b-cutover`, PR open, pre-prod needs Gemini credits)

**State.** Main = `d3d6637` (#215 seams + their lock). Branch `019-1b-cutover` (pushed): plan-1b items 1–7 done —
`a6b66fc` per-turn ports (`TurnCases` / `TurnCatalogue` / `TurnWait` from the LangGraph runtime's `TurnContext`,
`LegacyCases(..., Agreeing)` built per turn) and the core `Card` → client `confirm_request` (locales `versions.*`);
`893c966` seams live (`versions_action`, `typed_answer`, `reread_answer`), policy `Versions` replaces `Variants`
(`versions_done` loop guard), legacy prepare/apply/wait_variants, `version_writes`, `auto_resolve`, revalidation
drops, `drop_wrong_variant`, `SHADOW` deleted; `identify` first syncs the core's cars (`turn.sync_cars`);
counters `automind_core_offsale_kept_total` / `automind_core_level_kept_total`; `fe58298` **one card**: while
legacy's intake card is open (`Case.cars_card_open`), a proposed version is shown and confirmed on it
(`confirm_cars`), no versions card beside it; g14's two known bugs pass now.
- 2026-12-10: `backend/tests/graph/test_versions_live.py` — plan §5 end to end (LangGraph + Postgres checkpointer):
  §5.1/5.3/5.4/5.5/5.6/5.7/5.8/5.10 through the intake card; §5.2 (skip) and §5.9 (loop) only reachable on the
  versions card alone, pinned below the graph (`test_case_sync.py`, `test_versions_done.py`, `test_legacy_catalogue.py`).

**Gate (2026-12-18): green.** g13 re-recorded live with a free Gemini key (the paid project's prepayment is
depleted; the key file `~/.config/automind/gemini-free.key` is read by a one-off wrapper, never by `.env.docker`).
Turn 2 now reads "отменяй поиск. пошел в жопу" as a complaint without a change; the CX-60 stays unsettled (bug 8
moved into `expect`); the bot asks the intake questions again — a new `later` known bug (owner, option "а"):
"a complaint re-asks the intake questions (S4, bug 10)", hidden by bug 8 before the cut-over.

**Do next:**
1. PR 1b review and merge (the list of intended differences is in the PR); then redeploy pre-prod — **the paid Gemini
   project has no credits: pre-prod's every turn fails with 402 until it is topped up** (or models switched).
2. Replay the owner's chats on pre-prod (paid = ask).
3. Then 1c (alternatives, T403c agent part).

Still open: D23 threshold; `tests/core/app/test_constitution.py` → `tests/core/architecture/` (owner); T403c agent part.


# Next session: start here (2026-12-04 late: S0 decisions merged (#214); 1b in progress on `019-1b-cutover`)

**State.** Main = `32ab5d9` (#213 version writes behind `version_writes` + plan-1b v2; #214 owner patch, decisions
3a–3d: typed answer `versions_typed`, `ConfirmCars`, `Stated(said, variant)` on `Car`/`CarIdentity`, `Declined`
replaces `reject`, exit `SKIPPED`, table rows declined/picked/delegated/named-version). Plan:
`specs/019-flexibility/plan-1b.md` v2 (sections 3–7 are the to-do list; 3f has a "Сделано" note).

**Branch `019-1b-cutover`** (pushed, no PR yet, check.sh green, main merged in):
- `b828eda` 3g + 3h: `LadderMemo.found = LadderFound(key, variant_id, sure)`, written only by `settle.remember`;
  `LegacyCatalogue` hands it over while `key == key_of(car)` (CATALOGUE if sure, else RESOLVER);
  `adapters/legacy/fitting.py` leaves out rejected *and* contradicted rows (all left out → `AllRejected`).
- `8421b52` 3f: `CarIdentity.resets` (another car) / `renames` (named changed, now with `year`; assumed year not
  named); `Case.sync_cars(identities, agrees)` — inverted vs the plan text: `agrees` = cars whose held version fits
  the new words, empty = reidentify as before. Bridge judgement `adapters/legacy/agreeing.py` (`Agreeing`: verify +
  gearbox + drive via `fitting.fits`; trim / named version never judged → always reidentify). `LegacyCases` takes it
  as a 5th constructor argument; **nothing in src builds `LegacyCases` yet** (wired with per-turn deps).

**Do next (1b, in this order, same branch → one PR):**
1. Seams `core/adapters/legacy/seams.py`: legacy → `action`, legacy → `versions_typed`; confirm entry from
   `apply_intake`; exits ASSESS → `assess`, REREAD → `interpret`, END → turn end; `VersionsSkipped` phrase only when
   the message holds nothing else (decision 2 of the review).
2. `stated` from the ladder (picked / delegated) and the version chip (`version`) into `CarIdentity`.
3. `TurnState.versions_done` (loop guard, plan 3d: key = car, CarIdentity fingerprint, ladder memo key).
4. Per-turn deps: `CaseRepository` / `VersionCatalogue` proxies through `TurnContext` from the LangGraph runtime;
   build `LegacyCases(..., Agreeing(variant_by_id))` there.
5. `Card` → client `confirm_request`, texts from `locales/{ru,en,es}.yaml`; reply → `UserAnswer` via `replies.reply`.
6. Delete: `prepare_variants` / `apply_variants` / `wait_variants`, `needs_confirmation`, `SHADOW` + metric,
   `version_writes.py` (and legacy `delta._forget_variant`'s version write — the core decides via 3f now),
   `revalidation` (except what D21 took), `drop_wrong_variant`. AST check stays: only the projection writes.
7. Metrics `automind_core_offsale_kept_total`, `automind_core_level_kept_total`; tests of plan §5 (LangGraph +
   Postgres checkpointer); golden replay before/after, every difference in the PR's list of intended differences
   (3d, 3e, 3f "automatic" keeps, D23, `drop_wrong_variant`; review: 212 grid points, 49 differ).
8. After merge: redeploy pre-prod, replay the owner's chats (paid replay = ask each time).

**Gate quirk (again bit #214):** `protected-change-gate` reads labels from the `pull_request` event payload and is
not re-run by `labeled`; a re-run reuses the old payload. Fix: `gh pr close N && gh pr reopen N`. Even
`gh pr create --label` failed before (label lands after `opened`). Owner may add `labeled` to the workflow types.

Still open: D23 threshold not given; owner to move `tests/core/app/test_constitution.py` into
`tests/core/architecture/`; T403c agent part (`siblings`, `UNIQUE_MARGIN` → `config/versions.yaml`).


# Next session: start here (2026-12-04 evening: 019 owner patches merged (#210), docs (#209); step 1a = PR #211)

**State.** Main = `be8fa08` (#209 docs: ADR-049, 018 amendments, tasks, constitution 2.0.0; #210 owner patches: graph
fragments + assembly checks + LangGraph assembly/channel, version alternatives: `Lead`, `Found.lead/siblings`,
`version_alternatives`, `version_decision` on `lead`). **PR #211 (step 1a, T403a)**: the live graph is built by
`core/app/graph.py` (legacy = `Opaque`, board channel, `TurnGraph` turn entry), shape identical, behaviour diff 0,
check.sh green. After merge: redeploy pre-prod (no visible change expected).

**Next: 1b (T403b)** — versions fragment live: `LegacyExit` gets the policy's way into `versions.start` (+ entries
`assess`, `interpret` for its exits), seams in `core/adapters/legacy/seams.py` (legacy → `action`; board → legacy
reply/route), legacy S0 deleted, ladder writes `CarIdentity`, gearbox/drive/trim in `CarIdentity`, metric
`automind_core_offsale_kept_total`. Open design points for 1b:
- per-turn dependencies: `LegacyCases` / `LegacyCatalogue` are per chat / per turn, but `Pipeline` deps are fixed at
  build time — resolve through the run's context (`TurnContext`) or build the pipeline per turn;
- a second pass of the versions fragment in one turn (legacy loop assess → policy → confirm) breaks the board's
  `_reply_answers_the_open_card` validator: decide (new sections per pass, or forbid the loop at assembly);
- `guarded_input` joins `TURN_ENTRY_WRITES` in step 2.
Also: T403c agent part (`siblings` in `LegacyCatalogue`, `UNIQUE_MARGIN` → `config/versions.yaml`); owner to move
`tests/core/app/test_constitution.py` into `tests/core/architecture/`; D23 metric threshold still not given.


# Next session: start here (2026-12-04: spec 019 accepted — flexibility constitution; T403 replaced by steps 1a/1b/1c)

**State 2026-12-04 (handoff after the architecture discussion).** Main = `6b0714b` (#204–#206 merged, T402 done).
No code changed this session. Owner accepted **`specs/019-flexibility/spec.md` v4** ("да согласен. делай все. в новой
сессии"), reviewed in three rounds by the owner's reviewer. Read it first; it supersedes parts of 018 §G5 and ADR-048.
- **Criterion #1 (constitution, C1–C9):** behaviour is data (ZEN tables, prompts, guardrail params, locales); the
  domain owns concepts; the one graph never reads settings. C9: one mechanism per layer (types, signature
  reflection in `Pipeline`, one writer, + new build-time check: every read section written on every path). No icontract.
- **D11/D12:** stand only — no shadow, no per-chat slice flag, no 14 days; a slice goes live and deletes its legacy
  code in the same PR; checkpoints reset on each slice deploy until S5.
- **Order (D18):** 1a graph fragments (no behaviour change) → 1b S0 live + identification ladder through `Case` +
  gearbox/drive/trim into `CarIdentity` → 1c alternatives (fact `lead`, `Found.siblings`, table
  `version_alternatives`, circle) → step 2 guardrails module → step 3 search pyramid (trigram/codes for naming,
  pgvector + attribute filter for wishes, ZEN `search_escalation`, web = Serper → Gemini reader).
- **Confirmed:** D23 (off-sale regression accepted until S1, metric `automind_core_offsale_kept_total`; **threshold
  not given — ask**); Q3 numbers (3 used, 5 narrow winner, 3 resolver); paid replays: ask for each one.

**Do next (in this order):**
1. **Done (branch `docs-019-amendments`, PR pending merge):** spec 019 §6 doc changes in one docs PR: 018 §G4/§G5 (no shadow/flag, order D18, link to 019), new
   `docs/adr/ADR-049-no-rollout-flags-on-stand.md` (ADR-048 superseded), `tasks.md` (T403 → 1a/1b/1c, T404
   cancelled, tasks for steps 2–3), constitution Principle 0 + Principle X redefined → 2.0.0 with Sync Impact Report.
2. **Prepared, waiting for the owner:** `~/Desktop/owner-019-fragments.patch` + `-README.md` (applies on `1600f57`;
   core gate green except the lock: 868 passed). README lists six deviations from 019 §3.1 to confirm (Fragment[B, E],
   nodes by name, per-route enums, `then`, checks in protected `board/assembly.py`, `Opaque`). Owner patch **first**: `board/fragment.py` (`Fragment[E]`, `NodeKind.STEP/WAIT`, `entries`) + tests +
   `adapters/langgraph` (WAIT → interrupt, assembly from fragments) — protected, put on `~/Desktop` with a README
   like the T401 one; the owner commits with label `architecture-change`.
3. Then 1a (agent): `app/graph.py` generic `build_graph` + `CONNECTIONS`, build checks (019 §3.1, C9 path check),
   board lifetime (turn + guarded_input reset at turn entry, §3.2), seams in `core/adapters/legacy/seams.py` (§3.3);
   behaviour diff 0.
4. **Prepared, waiting for the owner:** `~/Desktop/owner-019-alternatives.patch` + `-README.md` (T403c-owner:
   `Lead` + `Found.lead/siblings`, facts model with the grid's refusals in `VersionFacts`, table
   `version_alternatives`, `version_decision` on `lead`, alternatives in the domain; core 939 passed, backend 3679;
   applies on `1600f57` together with the fragments patch: 979 passed). Three points to confirm in its README.
   After it: T403c agent part = `siblings` in `LegacyCatalogue`, `UNIQUE_MARGIN` → `config/versions.yaml`.
- Desktop copy of the spec: `~/Desktop/automind-019-flexibility-constitution.md` (repo copy is the source now).
- Untracked leftovers `backend/src/automind/{conversation,vehicle_identity}/` (only `__pycache__`, empty `domain/`)
  can be deleted.


# Next session: start here (2026-12-02: S0 domain merged (#203); T402 done as #204 → #205 → #206, waiting for merge)

**State 2026-12-02 (handoff after T402).**
- Owner's S0 domain PR #203 merged (`1418af6`): transition domain in `core/domain/case`, T311 packages deleted.
- **T402 done**, three stacked PRs, CI green, `scripts/check.sh` green (core 829 passed; backend 3569 passed, 35
  xfailed; import-linter 6 + 18 kept; structure 1402 = baseline). No protected file touched.
  - #204 (`018-t402a-legacy-catalogue`): `core/adapters/legacy/{catalogue,rejections}.py` — `LegacyCatalogue` over
    `assess_car` + `resolve_with_llm` (`Source.RESOLVER`), rejections on all seven aspects, `AllRejected`.
  - #205 (`018-t402b-case-bridge`): `CaseFile.case_v2`, `chat/domain/case/core_projection.py`,
    `core/adapters/legacy/{cases,identities}.py` — `LegacyCases` (LIVE/SHADOW, metric
    `automind_core_projection_differs_total{mode}`, LIVE difference = `ContractError`).
  - #206 (`018-t402c-reply-mapper`): `core/adapters/legacy/replies.py` — resume payload → `UserAnswer` | `LeaveCard`.
- **Merge order:** #204 → #205 → #206, normal merge commit; deleting a merged base branch retargets the next PR.
- **Open question to the owner (in #204):** a clear winner (legacy `ambiguous` false) is handed over alone — equals
  legacy, but a used car's card loses its alternatives. One-line change if alternatives matter more.
- **Next: T403** — S0 subgraph in the live graph in SHADOW mode: wire `LegacyCases`, `legacy_catalogue`, `reply`;
  metrics; revalidation off in flagged chats; intake card → `confirm_cars` through `app`. Needs the owner's yes on
  the flag migration and on the paid pre-prod replay. Do not start before #204–#206 are merged.
- Gate quirk reminder: `gh pr create --label` → `protected-change-gate` fails; close/reopen the PR.


**State (2026-11-30, after the etalon analysis).** The owner's architect delivered `~/Desktop/automind-core-etalon.zip`
(normative `docs/architecture/SPEC.md` + reference slice `version_confirmation` + guard). Owner's decisions:
**ZEN instead of CEL**; structure `backend/src/automind/core` with one aggregate `Case`; migration slice by slice with
a per-slice flag (set at chat creation, never switched; legacy path deleted 14 days after 100 % of new chats on the
slice, or earlier when no active chat is left on it); P5 no skip/xfail in `backend/tests/core` (characterization
included), a ratchet elsewhere. Recorded in spec 018 §G + D6–D10, `tasks.md` (G0, T400–T450), ADR-034 (ZEN),
ADR-043 (revised: one core), ADR-048 (flag).
- The etalon ran unchanged on Python 3.13.15 with `backend/uv.lock` packages: `make check` green, 488 passed.
- **G0 done 2026-12-01** (owner: "делай это"): PR #199 merged (`b740c46`) — core in `backend/src/automind/core`,
  tests `backend/tests/core`, `guard/`, `scripts/check_core.sh` first in `scripts/check.sh`, CI `architecture`
  (`check` + `protected-change-gate`, both green: 3231 passed, 29 + 6 contracts). Label `architecture-change`
  exists. `.claude/settings.json` now denies edits of protected files — a slice that needs one stops and says which
  rule blocks.
- **Branch protection on `main`** (set 2026-12-01): PR required, checks `check` + `protected-change-gate` required,
  admins included, no force push / deletion.
- **The agent's GitHub account is `baba99tanya-web`** (Write, no admin; classic token with `repo`+`workflow` in the
  gh keyring; a fine-grained token cannot write to another user's repo). `Lindenson` is logged out of gh on this
  machine: the agent cannot change protection, settings or the label rules. Owner PRs (protected files) are pushed
  by the owner from his own terminal. **Check:** the owner said code-owner review is on, but PR #201 merged without
  his approval (`mergeStateStatus: CLEAN`) — ask him to re-check Settings → Branches → `main` → "Require review from
  Code Owners".
- Gate quirk: the workflow triggers on `opened/synchronize/reopened`, not `labeled`; a label added after opening is
  seen only after a push or close/reopen. Proposal for the owner (protected file): add
  `types: [opened, synchronize, reopened, labeled, unlabeled]`.
- Ids decided (spec §G3): `core.kernel` is the home of `CarKey`/`VariantId`; `shared.kernel` keeps them for legacy
  only, `adapters/legacy` converts, each slice's deletion removes its users.
- Still for the architect: SPEC.md paths (`backend/…`, `scripts/check.sh`, P5 scope, §9 per-slice flag) and
  docstrings for the 33 etalon entries in `scripts/structure_baseline.txt`.
- **T401 (2026-12-01):** PR #201 merged — `backend/tests/core/characterization/test_version_confirmation_legacy.py`
  runs the version table against the real `auto_resolve` → `needs_confirmation` → `prepare_variants` on the full
  grid (80 points): 79 equal. The one difference (`unknown_model`, the catalogue now finds one version of a new
  car): owner chose "legacy is right" → listed in `KNOWN_DIFFERENCES` until the owner's PR.
- **Waiting for the owner:** `~/Desktop/owner-s0-table.patch` + `~/Desktop/owner-s0-table-README.md` (applies on
  `f2de341`): table row `unknown-now-found` + golden line, the `KNOWN_DIFFERENCES` entry removed, T311 paths dropped
  from `scripts/check.sh` (protected, lines 70–71); the owner runs `tools/etalon_lock.py --write` (denied to the
  agent — the deny rule fired, as it should).
- **Next for the agent:** after the owner's PR — delete the five T311 packages (`conversation`, `vehicle_identity`,
  `evidence`, `assessment`, `reporting`) with their `.importlinter` contracts (contexts-*, *-through-api,
  context-domain-pure, evidence-acquisition-api-only), mypy overrides in `backend/pyproject.toml` and the
  `scripts/lint_regex.py` package entries; `bootstrap/` stays (not in T311's five; its fate with T402/`core/app`).
  Not blocked: **T402** adapters (`adapters/legacy` CaseFile ↔ Case, `VersionCatalogue` over `vehicle_variants` +
  resolver with `Source.RESOLVER`, the reply mapper `choice` → `button`/`text`). Note for the bridge: the table's
  `candidates` fact = legacy `ambiguous` (the fuzzy `rank` margin), not the raw row count.
- T315/T316 extractors (F1) remain valid (slice S3 uses them) and can run while G0 waits.
- Open questions to the owner: install the mutation cron? repo is PUBLIC (with `docs/claude-memory/`) — keep or
  make private? paid pre-prod replay after T403 — yes in advance or ask then?

**Spec 018 — Chat v2: a deterministic decision core** (`specs/018-chat-v2/`: `spec.md` decisions and phases,
`tasks.md` the executable plan T300–T374, `coverage-audit.md` source vs code, `source-spec.md` the owner's plan
verbatim). Owner 2026-11-29: "это все костыли на костыля. нужен сдвиг архитектуры" — the rework replaces the chat;
**`acquisition/**` is never edited** (reached only via `acquisition.api`, from F4a only through
`evidence/infrastructure/acquisition_adapter.py`); rule expressions in **CEL**; strangler — old code deleted as it
moves (the frozen interface of spec §A stays as re-exports: acquisition imports `chat.domain.identification.used`,
`chat.infrastructure.persistence.repositories.MarketFactRepo`, `chat.infrastructure.adapters.LiveLLM`,
`observability.metrics/loop` and many `shared.*` modules).

**Start here (handoff 2026-11-30).**
1. **T306 done** (F0 accepted 2026-11-30): replay 2 reached the cost card (€0.15) with the threshold at €0.05,
   typed "давайте остановимся" → 0 research jobs; threshold back at €0.30. Details below.
2. **F1: T310 done** (ADR-033 core/LLM boundary, ADR-043 contexts/ownership, ADR-046 extractors in code, no external
   parser — measured). **T311 done** (five context packages + `bootstrap`, 8 new import-linter contracts, mypy
   strict, frozen-interface contract test). **T312 done** (`shared/kernel`: typed ids, Money, Lang, Interval,
   Known/Unknown, the three uncertainty measures, EvidenceCitation, LimitReached, `OptionId` reading every chip id of
   today; stdlib only, contract `shared-kernel-pure`). **T313 done** (#193: `shared/extract` — `Span`, `Extractor`,
   numbers, `patterns.whole_words`, lexicon from `automind/locales/<lang>.yaml`, `NegationScope`; `scripts/lint_regex.py`
   in check.sh; 10 k-char test ≤ 5 ms; mutmut via `scripts/mutation.sh` → `eval-runs/mutation/latest.json`:
   extract 99.7 %, kernel 82.3 %; tasks.md has the details). **T314 done** (#195: `messages:`
   beside `lexicon:` in `locales/*.yaml`, 275 keys × 3; `shared/messages.say(key, lang, **params)`, catalogs refuse
   a missing key or differing parameters at load; `phrases`/`report_text`/plan warnings are wrappers;
   `scripts/lint_user_text.py` in check.sh; every progress line and the resolver/plan/cost notices now in the
   person's language — the engine's own progress lines stay English until F4a). Next **T315 extractors** on the kit
   (`YesNo` first: replaces T302's lexicon match; each ≥ 50 goldens per language, mutation ≥ 80 %). Behaviour diff
   of T314: only status texts and the implausible-cost notice wording changed (checked on dumps with status text
   stripped). The assistant's memory is mirrored in `docs/claude-memory/` (README: sync / restore) — sync it at the
   end of every session; the repo is public, so nothing secret goes there. Mutation cron not installed yet (`0 4 * * * <repo>/scripts/mutation.sh >>
   <repo>/eval-runs/mutation/cron.log 2>&1` — ask the owner). Owner
   2026-11-30: "я вижу твою работу по мелочам но главное не меняется" — F0 is patches by design; structural work
   (F1/F2) without more patches of code that 018 deletes (guard.py, phrases.py, report_*). Report progress against
   this plan.
3. **Pre-prod = main `c04f90a`** (T314 #195, redeployed 2026-11-30, healthy, message catalog loads in the image; `COST_CONFIRM_THRESHOLD_EUR` default €0.30,
   `.env.docker` has no override). T312–T314 change no turn: no paid replay needed until T315/T316. Replay chat
   a815e28b: its owner cookie is printed by the old replay runs (`grep -oh "cookie automind_owner=[A-Za-z0-9_-]*"`
   over `~/.claude/projects/-home-wolper-IdeaProjects-automind/*.jsonl`); `hello.last_seq` = the chat's max
   `turn_events.seq`.
4. Estimate given to the owner (daily work): F1 ≈ 1–4.12 (T311 structure first), F2 BRE/CEL rules + Trace
   ≈ 4–8.12, F4a ≈ 8–10.12, F3 new graph ≈ 10–15.12, F4b report on claims + guard.py deleted ≈ 16–19.12. Risks:
   T320 CEL spike, T357 switching all chats.

**Spec 012 vs 018 (explained to the owner 2026-11-30).** 012 = refactoring with behaviour unchanged (`differs 0`);
018 = the chat rework that changes logic; 018's new packages follow 012's rules from the start (ratchet 0, contracts,
mypy strict, pr-self-check), so nothing is redone.

| 012 part | Status |
|---|---|
| S0–S9.3, A1–A4b | done |
| Chat: S9d (`confirm.py`, `ask.py`, `ChallengeValue`), T078–T080 (thin nodes, use cases), T086 (phrases) | absorbed by 018 — never do them on the old chat |
| Acquisition: A4c (snapshots/drift/replay), A5 worker, A6 agents, A7 engine, A8 domain, T055, T056 | parked; may run in parallel with 018 (no overlap, 018 never edits `acquisition/**`) only if the owner asks |
| T057 (split `shared` models.py / repositories per area) | after 018 — conflicts with F2/F4a new models |
| T087–T093 (module order, mypy strict, `docs/architecture.md`, empty ratchet and shims, acceptance) | after 018; first amend 012's target tree (018 contexts replace `chat/{domain,application,dialog}`) |
| Frozen interface of 018 §A (re-exports acquisition imports from chat) | removed by the acquisition step after 018 (012 T092 "shims.md empty") |

- Specs 013 (S4c on), 014 (C3, C4), 015 (PL4, PL5), 016 (N2–N5), 017 are **frozen**; their open items are mapped in
  018 spec §E. 012 stays parked.
- **T300 done**: `docs/adr/ADR-044-test-strategy.md` — source §18 levels on today's harness; golden data in
  `backend/tests/golden/<area>/` (`text_helpers/`, `guard/`, `extract/<x>/<lang>.yaml`), bugs as strict xfail with
  `xfail_strict = true` (set in T301); mutmut nightly via `scripts/mutation.sh` from T313; LLM evals N = 5 on prompt/
  schema/model changes, N = 1 nightly.
- **T301 done**: `backend/tests/golden/{text_helpers,guard}/<function>.yaml` (16 functions, 182 cases, 47 strict
  xfails: B1 ×8, B3 ×3, B4 ×5, B5 ×5, B7, B8 ×3, B15 ×7, B16 ×2, B17 ×4, and N1–N5 — defects the register lacks:
  `go_ahead` / `choose_for_me` without negation, "в Мадриде" not read, "25-30 тыс" range, daily distance; table in
  `tests/golden/README.md`). `xfail_strict = true` in `pyproject.toml`. A fix removes the case's `bug:` key.
- **T302 done** (B1): `chat/domain/understanding/typed_answer.py` — a typed reply on a money question is `YES`/`NO`
  only as a whole lexicon phrase (negation-aware; "ok but stop" → NO), `UNCLEAR` (a yes/no word, no phrase) or
  `OTHER` (a new message); `phrases.yes_or_no` delegates. Limit: UNCLEAR → asked once more with buttons (new edge
  `apply_limit → wait_limit`, payload `clarify: true`), a second UNCLEAR → stop. Cost card: whole yes/no = the button,
  the rest → interpreter (never approves). Intake card unchanged (button only, G16). Golden
  `text_helpers/typed_answer.yaml` 99 cases, 0 false yes; B1 xfails gone. Lexicon moves to `locales/` at T314/T315.
  Open: `word|research.py|apply_limit:choice` and `route_after_limit:route` stay in the ratchet (F2/F3 typed answers).
- **T303 done** (B2): a yes to the research cost is `CaseFile.approval = Approval(plan_key, max_eur)`
  (`chat/domain/case/approval.py`), not the turn flag; a plan is covered when its jobs ⊆ the approved ones and its
  estimate ≤ `max_eur`, else the cost is asked again; `after_research` uses it up. `Situation.research:
  ResearchStatus` (015 PL5 T240/T241) replaces `cost_approved` + `research_declined`. Graph test
  `tests/graph/test_approval_bound_to_plan.py` (yes €0.40 → limit → plan now €0.90 → cost card again). Behaviour
  diff: 89 cases differ only by the new `"approval": null` in `case_file` events; without it 2 differ — `car_edit`
  case versions +1 (the "research approval used" save) and `feasibility_flow` research events in another order.
  Note: "добавь X5" at the limit already re-showed the intake card (a new car resets it) — the live gap was a
  dearer plan of the same jobs. Open: `plan_key` ignores depth/rounds; 015 T242 (legacy regression) stays.
- **T304 done** (B3+B4, #182): `chat/dialog/guard.py` fails closed — a number token no reading parses ("99.99.99",
  "1.2.3", a date "31.12.2026") is a violation; `numbers_in` walks the facts (no JSON dump): typed numbers, text of
  strings, keys never count, values under service keys (`id`, `key`, `url`, `source`, `as_of`, `*_id`, `*_at`, …) and
  UUID / ISO date / URL / hex-hash tokens skipped. B3/B4 xfails gone, +7 goldens. Behaviour diff 0. Trade-off: a
  subsidy deadline (`valid_to`) no longer allows its year/day — such a sentence is removed with the quiet notice.
- **T305 done** (B10+B21, #184): `ChatRunner` holds follow-ups in a set and drops a turn task from `_tasks` when it
  ends (unless a newer turn replaced it); `agents.SCOPES`/`scoped_tools`, `graph.MCP_TOOLS`, `build_graph(tools=)`,
  `ChatRunner.task()` deleted. Pre-prod = main `736369f`.
- **T306 replay 1** (pre-prod `736369f`, chat a815e28b, ≈ €0.55, owner's yes): Tucson 2021 / Sportage 2022 / Qashqai
  2021 → intake card €0.38 → yes → research → feasibility → "show report" → REPORT. Guard (T304) removed **no**
  sentence: every figure (77/61, €2.564/€2.978, 58 %/47 %, 620/504/116 L, 15.000 km, 7 years) was in the typed pool.
  "Найди подробнее цены б/у…" researched at once (estimate €0.13 < threshold €0.30) — **the cost card was not
  reached**: after the intake card a cheaper follow-up never asks. Proposal for the owner: one replay with
  `COST_CONFIRM_THRESHOLD_EUR=0.05` on pre-prod (≈ €0.02), cost card answered "давайте остановимся" → no research.
  Defects seen (no spec yet): (a) "Tucson обычный 1.6 T-GDI 150 без 48V" → "такой двигатель не нашёл" though it
  equals option 1 (negation + exact option, like the choose-for-me defect); (b) English inside a Russian reply
  (feasibility card "The official price was not found…", report "77 score"); (c) Qashqai 2021 identified as J11
  (J12 from 2021); (d) Tucson labelled "manual" though only the Sportage's gearbox was answered; (e) report says
  "для семейного использования" — not stated by the person.
- **T306 replay 2** (pre-prod `736369f`, same chat a815e28b, `COST_CONFIRM_THRESHOLD_EUR=0.05` added to `.env.docker`
  for the run and removed after, ≈ €0.13, owner's yes): "Найди подробнее расходы на обслуживание Kia Sportage 2022 в
  Испании" ran research at once (one job, estimate < €0.05, €0.04); "Найди подробнее цены б/у, обслуживание и потерю
  стоимости по всем трём" → `CONFIRM_COST` €0.15 → typed "давайте остановимся" → **0 new `research_jobs`**, answer
  from the data it had (REPORT `research_more`, €0.03). Still seen: "77 points" / "620 L" / "score" (defect b), "для
  семьи" (defect e); "Tucson — первый вариант. Sportage — передний привод" → "Ничего не изменилось…" (FWD taken).
- T302 live replay (pre-prod `259acef`, chat fbab8a14, €0.03): intake card (≈ €0.24) answered by typed "давайте
  остановимся" → "Хорошо, остановился…", 0 research jobs. Cost card and limit not replayed live yet (a cost card needs
  an estimate ≥ €0.30; below it research runs at once, ≈ €0.3–1) — that is T306, ask the owner before the paid run.
- New defect (no spec yet): "выбери сам" with two open questions (RAV4 engine + CX-5 gearbox, chat a3fb2f17) is not
  taken as choose-for-me — the bot asks again "Такой двигатель … не нашёл". Candidate for F1 `YesNo`/T353 or a
  golden dialogue.
- Order: **F0 → F1 → F2 → F4a → F3 → F4b → F5**. Start: T300 (ADR-044 test strategy), T301 (golden files + strict
  xfails for the bugs of source §19), then T302 B1, T303 B2, T304 B3+B4, T305 B10+B21, T306.
- Checked on main `daa39d0`: B1 present (run: "давайте остановимся" → yes, "ok but stop" → yes, "no problem, go on"
  → no), B2/B3/B4 present by code. The source was written from an old archive: tests, import-linter, ratchet,
  Decision records exist (spec V1, V6).
- ADRs of the source are numbered ADR-033…ADR-047 (spec V3). Every migration still needs the owner's yes at its PR.
- Each phase ends only when its code is live on pre-prod, acceptance holds, the replaced code is deleted.
- Pre-prod = main `daa39d0`+ (S4b live). Working rules below (gate, deploy, replay, parallel agents) stay in force.

---

History before spec 018 (the old header was: "Next session: start here (2026-11-29: S4b = T041 live (#173); next S4c = T042/T043/T046)")

Three approved specs, one PR per step, merged to main without review; after each merged step that touches `src`:
`scripts/deploy.sh up --monitoring`, replay the owner's chat live (cost ≈ €0.01–0.06; script below), show the
result to the owner first. Spec 012 (A4c onward) waits until 013 S7. New code follows the 012 code-shape contract.

- **013 Dialogue quality** — `specs/013-dialogue-quality/` (source: `understanding-spec.md`, audit: `coverage-audit.md`).
  Decisions G1–G11 approved (G4–G11 on 2026-11-27: understander = cheap fast model, ≤ +20 % p95; topic change =
  goal naming other cars or stop; first goal only at S4, full at S4b; weekly misses script, owner confirms; no
  per-chat switch; ANSWER_AND_REASK always; thresholds after baseline; 014 order kept).
- **014 Node contracts** — `specs/014-node-contracts/` (approved 2026-11-26). C3 with 013 S4, C4 with 013 S5.
- **015 Policy rework** — `specs/015-policy-rework/` (source: `source-spec.md`, audit: `coverage-audit.md`), approved
  2026-11-27 with D1–D11 as proposed; cross-references E1–E10 applied to 013/014 (one owner per thing: the policy
  trace is 015 `policy_decisions`, not 013 `policy_trail`; 013 T041 is written on 015's `Rule`/`Situation`).

**Done**
- 013 S0a (T001–T003) g13–g17 red; **T004** (PR #145) understanding eval set, 148 cases ru 55 / es 46 / en 47
  (`backend/tests/eval/understanding/`; stop cases expect `ANSWER_FROM_CONTEXT` until T041 names a stop action).
- 013 S1 (PR #137), **S2** (PR #142): rejection memory on the car, verify before proposing, tactic change; g13 t2 S2
  checks gate, its stop/settle parts stay strict `later:` known bugs.
- **014 C1** (PR #144): `@node` + typed In/Out for all 32 nodes, owners registry, `contract.md`, differs 0.
  `request_kind` single owner is `apply_delta` (not interpret — see tasks.md T103). Double writers pinned by test,
  each with the step that removes it (C2/C3/C4/015 PL5).
- **015 PL1** (PR #147): rules as classes, `decide(situation, config) -> Decision` with the rule trail, `ROUTES`
  (END/SUSPEND/LOOP), contract `policy-pure`; 10 000-case regression vs the frozen old chain: 0 differences;
  `policy_max_passes` setting (8). Structure 1406 → 1401.
- **014 C2** (PR #148): `ctx.case()` / `ctx.save_case()` (`turn/cached.py` `Cached[T]`, reusable for PL2's
  fingerprint), `save_version(expected=)` → `VersionConflict`, report/answer persist after the model call
  (`DeferredIntake`), one conflict retry in `@node`, a second fails the turn. Structure → 1390.
- Remote branches can no longer be deleted (repo rule GH013): `014-c2-case-once`, `015-pl1-policy-skeleton` stay.
- Pre-prod = main `c22dd39` (redeployed 2026-11-27 ~09:05). Live replay (chat b6c108ab, €0.027): t1 finds the
  **W206 C-Class** (S1 holds), asks Mercedes fuel + CX-60 engine + new/used; t2 ("…отменяй поиск. пошел в жопу")
  is again not a stop and not acknowledged — the same fuel question, and the **CX-60 question vanished** (settled
  silently, bug 8; the remove chip already showed "200 CV RWD Exclusive-Line" on t1).
- Review of the owner's d170b861 continued on 11-27 (turns 5–11): C→E fixed; new findings — (A) intake attempt
  counters stay on car#1 after the model changes, so the C-Class engine was auto-picked by the ask limit ("C 200 d",
  with a false "asked twice" note; `ladder/steps.py:154`); (B) "такой же но более нового поколения" became
  `generation_hint="newer"` and an **invented version "C 200 DSG FWD"** was stored in `vehicle_variants`
  (`f28fe7f7…`, key `…|newer|c 200 dsg|mhev`, source LOOKED_UP) — W206 is already the newest; (C) an engine edit
  on the card was dropped silently ("card edit not applied"; S4 T046); (D) the verdict flipped to "equal" because
  depreciation data was missing. A and B are in no spec yet; the invented row awaits the owner's decision (backup
  first).
- Live miss 2026-11-27 (chat eb81dd90 t2): complaint read as `correction` + unchanged case → "nothing changed since
  the last report" with no report → strict xfail `tests/unit/chat/dialog/policy/test_policy_known_bugs.py` (fix at S4).
- Pre-prod runs main `a2677a8`+ (redeployed after C1); `check_checkpoints.py`: 0 module paths, 17 threads load.

- **013 T005** (PR "T005"): baseline `specs/013-dialogue-quality/baseline.md` (+ `.json`), €1.15, gemini-3.6-flash:
  all fields 20 % vs harness ceiling 17 %; answer 66/72, goals 76/86, reaction 82/100, action 28 = ceiling (the
  harness has no identify/assess: action is indicative); p95 of understanding 4.6 s (G4 reference). Re-run:
  `cd backend && uv run python -m tests.eval.understanding.runner` (DATABASE_URL = test DB for usage rows).
- 013 S5 got findings A/B as I8/I9 (T056/T057, PR #150); the invented row f28fe7f7 stays until T057 (≈ 320
  dependent rows, no cascade); backup `automind-20261127-101515.sql.gz`.
- Spec 016 narration guard drafted from a teammate's source (PR #151, NOT merged): audit, D1–D11 await the owner;
  N1 (quick fixes of the old guard) proposed in parallel with 015 PL2.
- 2026-11-27 ~10:20 Google prepaid credits ran out (402 on every model → pre-prod down); owner topped up ~10:45.

- **013 T006** (PR #153): nightly eval via host crontab (wolper, 03:30, `scripts/eval_understanding.sh`, ≈ €1.15/run,
  usage rows in the pre-prod DB) → `eval-runs/understanding/` → app gauges `automind_understanding_eval_*`; rules
  Stale (36 h) / Errors (> 5). `latest.json` seeded with the T005 run. Pre-prod redeployed at `fb2aa76`.
- Mistake: `git add -A backend` committed the owner's `chat.zip` in #153 (public repo; an old copy of `chat/`
  sources, no secrets found); removed + gitignored in #154, file restored on disk byte-identical. Still in history
  (56d69f3): purging needs a force-push of main — owner's call. Never `git add -A` a directory with chat.zip.
- Spec 016 merged as a draft (#151); D1–D11 approved by the owner on 2026-11-27 as proposed (D3: yes).
- **016 N1** (PR "016-n1-guard-fixes"): old guard fixed — numbers equal at the written precision, metric names cut,
  no figures from engine codes or "€3.550", one sentence splitter (no fragments), topic words for every insight
  attribute, tie winner by aliases, rewrite failures narrowed, answers run all four rules, a quiet removal notice.
  §1 table: 205 hp, "400 €", "4 %", reliability "no data"/"better", "лучший выбор — Prado" now caught; the year as a
  price, words for numbers, ratios/percentages wait for N2. N2–N5 after 013 S7.
- chat.zip purge: owner said yes, but the repo ruleset `safe_main` (all branches: no deletion, no non-fast-forward,
  no bypass) blocks a force-push; the owner disables it for the purge or keeps the file in history. Even after a
  purge, GitHub keeps PR #153's refs (support request to remove cached views).

- **015 PL2** (PR "015-pl2-one-input"): `Ports.policy` built once at startup (`adapters.policy_config`, Decimal money,
  `strict_inputs` = `AUTOMIND_POLICY_STRICT`), `dialog/policy/situation.py` `situation_from` with invariants (cars,
  assessed_version) → log `policy.input_error` + `automind_policy_input_errors_total{field}` (strict in tests),
  fingerprint cached per run (`ctx.last_report_fingerprint()`), assess writes `feasibility_pending` +
  `assessed_version`, node `dialog/nodes/policy.py`. Regression 10 000: 0 differences; behaviour diff 0; structure
  1390 → 1381. Watch the input-error metric on pre-prod for a week before strict (spec 015 acceptance; owner agreed
  2026-11-27: strict after a week at 0, i.e. not before 2026-12-04).
- **015 PL3** (PR "015-pl3-decision-record"): `policy_decisions` + `policy_configs` (migration 0026, owner's yes,
  90 days), `DecisionLog` / `DecisionRepo`, one row per pass, `policy.decided` log, `metrics/policy.py`, alert
  `AutomindPolicyPassLimit`, retention step on the one API task, CLI
  `docker compose exec app python -m automind.delivery.cli.policy why <turn_id> [--replay]` / `export <turn_id>`,
  golden `tests/unit/chat/dialog/policy/golden/`. Decide `max_passes` from `automind_policy_passes_per_turn` two
  weeks after (≈ 2026-12-11, §H D6).

- **013 S3** (PR "013-s3-understanding-shadow"): the new understanding runs in the shadow of the old interpreter on
  every typed turn and button (concurrently, old decides), one row per turn in `turn_understanding` (migration 0027,
  owner's yes, 90 days), metrics `automind_understanding_*`, CLI
  `docker compose exec app python -m automind.delivery.cli.turn show <turn_id>` (understanding + policy passes).
  Switch: `AUTOMIND_UNDERSTANDING_SHADOW=false`. Eval `uv run python -m tests.eval.understanding.shadow` (≈ €0.13,
  flash-lite) → `specs/013-dialogue-quality/shadow.md`: answer 66 → 96 %, goals 76 → 83 %, all but action 49 → 68 %,
  p95 4.6 → 1.6 s. Follow-up (PR "013-s3-understanding-fixes"): owner's goal boundaries, prompt v4, I1 rejection
  check; flash-lite all but action 72 %, gemini-3.6-flash ≈ 77 % (goals 93 %, p95 3.3 s): the model is worth ≈ 4–5
  points — owner decides the understander's model before S4. Owner: watch the shadow rows a few days
  (`turn show`, `automind_understanding_overrides_total`) before S4.
- Pre-prod = main with S3 (redeployed 2026-11-27 ~14:20, backup `automind-20261127-141641.sql.gz` before 0027). Live
  replay of d170b861 (chat 9c891343, €0.024): the old path answers as before (W206 C-Class found; t2 "отменяй поиск"
  not a stop, the CX-60 question vanished: S4 / S5). The shadow on t2 reads goal **stop**, reaction **complaint**, no
  answer (old: critique) — but also a false rejection "MODEL C-Class" with no `wanted` (the car already is the
  C-Class; `heard_rejections` keeps it because only `wanted == current` is dropped). Fix before S4 applies
  rejections from the intent: "you did not find X" while the case shows X is no rejection (prompt + check).
- `diff_behaviour.py --base-db URL`: a head with a new migration leaves the test DB at a revision main does not know
  (every base test errors, "same 0, added N"); give the base its own DB (`automind_test_<tag>` + `automind_mig_<tag>`).

- **Chat 725e7437 (2026-11-28, BMW 320d "not found")** → PR "017-point-fixes-identity": card "not this car" read by
  the interpreter ("320 d" on a BMW → 3 Series, 320d, diesel) and keeps year/mileage/condition; a named version the
  sourced list lacks is searched on its own (`identification/named_version.py`, once per generation, memo
  `looked_for`) before any "not found"; question texts say "not found in the sources", never "has no"; EEA failure
  cached 1 h (empty answer 1 day); `versions.dropped` / `versions.read` log lines. Root causes: model "320 d" from the
  card's word split; versions list = the `versions` reader's 11 rows of one dealer page (caetano.es) that dropped the
  320d row in the live call (7/7 re-runs kept it); bmw.es data pages fetch ERROR since 11-27. Removed the bad
  `model_versions` row (backup `automind-20261128-171624.sql.gz`). Owner: spec 017 = contracts + e2e tests for every
  user interaction, and a source pyramid (registries/maker/big spec DBs first, dealers last).

- Pre-prod = main `a0e30f8` (PR #163, redeployed 2026-11-28 ~17:35). Live replay (chat 6e032fe4, €0.065): "not this
  car → 320 d" → BMW 3 Series G20 diesel 320d ✓; after "BMW 320d 2024 б/у, автомат" the list offers 318d / 320d ✓
  (the 320d is found), chip 320d → "2.0 320d 190 CV", drive → card: C 200 d auto NEW + 320d G20 2024 USED auto
  (research ≈ €0.18 not run). Still wrong: (1) t1 the **old interpreter returned no cars** (only set_depth), the word
  safety net added them without years/models — the shadow understander read both right → 013 S4; (2) "320d" in
  `trim_hint` is not the engine family → asked "318d or 320d?" again; (3) template `rephrase` still says "There is no
  such engine"; (4) gearbox chips offered "manual" for a G20 320d. All in spec 017 IC2 / 013 S4.
- **Spec 017 drafted** (`specs/017-interaction-contracts/`, PR "017-spec"): interaction contracts (table in code,
  socket e2e per row) + source pyramid (tiers 0–3, EEA/DGT/RDW bulk first, dealers never form a list). Owner
  decisions §H1–H6 pending (S4 now with gemini-3.6-flash? order; DGT; VehiclesDB; commercial; purge dealer lists).

- **Owner 2026-11-28: "да на все, начинай с S4"** — spec 017 §H all approved; understander = gemini-3.6-flash.
  **013 S4a** merged and live (`359c1ae`): typed words decided by the new understanding (`as_interpretation`; old
  interpreter only as fallback; buttons still on the old path; switch `AUTOMIND_UNDERSTANDING_DECIDES`) (#165); a
  reading that misses named makes is re-read with a CHECK note (#166); 25 s per understander call, one retry, cars
  without make counted by their words (#167). Live: the owner's first message 5/5 → C-Class 2026 + BMW 2 Series 2024
  (before: 1 in 5 readings lost both cars, one call stalled 123 s). Source terms checked (`audit-sources.md` §Terms):
  RDW forbids naming RDW; VehiclesDB only via GitHub releases API; EEA bulk hosts unverified (timeout/502).
- Next: **S4b = T041** (policy on `Intent`: stop, ANSWER_AND_REASK, goals), then S4c (T042/T043/T046), then spec 017
  IC1 → IC2 (incl. engine code in `trim_hint` = engine family; "rephrase" template wording) → SP1–SP4.

- **Owner's chat fbdb4c8e (2026-11-28)** → PR #169: MHEV raced on engine power only → boost added (data
  `mhev_boost`, new specs attribute; else Mercedes 15 / BMW 8 / other 10 kW, an assumption), "MHEV" in the version
  line, `rephrase` template "not found in the sources", `car_edit.py` split from `car_view.py` (structure 1376).
  PR #170: engine code said as a trim word ("C 200 d", "320d", "220д") = engine family (`ladder.engine_code`).
  Live (`38c41c2`, chat in scratchpad, €0.16): one message → card C 200 d + G20 LCI 320d, report: version lines say
  MHEV, sim 0–100 Mercedes 10.26 → 9.29 s, BMW 8.68 → 8.33 s.
- Still open from that chat: (1) the report text never says "мягкий гибрид" nor the boost (the race assumption is
  in the data, the reporter ignores it); (2) "2021 рестайлинг" — G20 LCI is 2022+: the contradiction is not named
  (LCI picked with year 2021); (3) the simulator stays ~20 % slower than the claimed 0–100 (9.3 vs 7.7 s) →
  calibrate; (4) "320d" twice in the version line (trim = engine code); (5) a 13-min turn after "C 200 d" (chat
  fbdb4c8e t3) — not investigated; (6) garbled summaries ("Mercedes-Benz C-Class 320"); (7) a diesel MHEV counts
  as petrol in `acquisition/domain/physics.py` (rpm check); (8) flaky `test_catalog_merge` (racy_tests.txt).

- **013 S4b = T041** merged and live (#173, pre-prod `daa39d0`, 2026-11-29): the policy reads `Situation.intent`
  (typed words: the understanding's `Intent`; buttons / fallback / timeout: the request read as an intent); rules
  `stop` and `answer_and_reask`, `AnswerOrReport` split into goal rules, eb81dd90 fixed; nodes `stop`,
  `answer_and_reask` (re-ask counts no attempt). The web client dropped `assistant_message`s with an action its
  `ActionSchema` did not list (`FEASIBILITY` from `alternatives` was lost) — all kinds listed now, a backend test
  guards it. Live (chats 08ee82cf, €0.015; and a second, €0.016): "ты не нашел мерседес класс C. отменяй поиск. пошел
  в жопу" → **STOP** "Хорошо, остановился. Всё сохранено…"; "а что такое мягкий гибрид?" mid-intake → answer +
  "Теперь вернёмся к сравнению:" + the questions. Still wrong there: the **CX-60 engine question vanished** on t2
  (version settled silently; its remove chip names "200 CV RWD Exclusive-Line" already on t1) = bug 8 → S5 (I5).
  Open from T041: every ASK naming its reason ("Чтобы сравнить, нужен год Prado"); a general question beside a goal
  with nothing to ask is not answered (T044).
- README's Architecture section now summarises and links `docs/architecture.md` (owner's text, #172); the
  "Acquisition engine" subsection was kept (the new document says acquisition is out of its scope) — owner to say
  if it should go too.
- Next: **S4c** (T042 `apply_*` take a ready `PendingAnswer`/`UiAction`, T043 readers of `request_kind` → `Intent`,
  T046 buttons as `UiAction`), then T044/T045, then spec 017 IC1 → IC2 → SP1–SP4.

**Teammate review 2026-11-27 (owner: "учти критику") — checked against the code, where each point lives**
1. Understanding = one label of 14, word lists before the model, text not by id → 013 S4 (T040–T043); S3 shadow
   measured it (all but action 49 → 72 %). Reviewer's priority #1, same as ours.
2. Guard = heuristics (numbers against a bag of numbers, word lists for contradictions) → spec 016 N2–N5
   (placeholders + structured claims); N1 done. Reviewer puts it #2; today it waits for 013 S7 — owner to reorder?
3. Flat board (~35 keys, manual reset, `SkipValidation` ×89) → 014 C3 T120/T121 (sections, `begin_turn` reset;
   T120 now also: nested values validated, no `SkipValidation`).
4. One process (turn tasks and event subscribers in memory; restart on several replicas would resume a turn twice)
   → in no spec. Backlog: a turn owner with a heartbeat + cross-process events, when a second worker is needed.
5. Known bugs: "переформулируйте" in English (verified: a refused reading drops the language, the turn's is reset to
   "en") and an engine failure in one research job failing the whole round (verified: `_acquire` catches only budget
   and timeout) → fixed in PR "013-point-fixes"; "declined" = "already done" → 015 PL5 (next step,
   `policy/contracts.py` already says so).
6. Noise: spec/FR/chat references ≈ 1850, `# fmt: skip` 1164, `except Exception` 19 in chat (all but two carry a
   reason; the two in `report_writer` and `turn/execution` re-raise what they do not handle) → owner's open question
   §2a (c) (`fmt: skip`); proposal: a 012 step moving the traceability from comments to `docs/traceability.md`.
7. Heavy dialog layer: `phrases.py` 632, `report_text.py` 590, `confirm.py` 484 → 012 S9d (confirm.py split per
   confirmation) + new: the three-language texts into a message catalog (resources), code only looks them up.

**Next (agreed with the owner 2026-11-27)**
1. ~~015 PL1 ∥ 014 C2~~ done. Owner to decide: add findings A (reset attempt counters when a car's model changes)
   and B (a relative generation — "newer", "older", "такой же" — is never a generation name; nothing unverified
   enters `vehicle_variants`) to spec 013 S5; delete the invented row.
2. ~~013 T005, T006~~ done. Owner: D1–D11 of spec 016 and whether N1 goes now.
3. ~~015 PL2, PL3~~ done; ~~013 S3 shadow~~ done. 015 PL5; then 013 S4 + 014 C3 + 015 PL4 (owner first: the
   understander's model, see 013 S3 above).

**Working notes**
- Parallel agents share the session scratchpad: give each its own log names (a `check.log` was overwritten once).
- Parallel agents: each in its own worktree AND its own test DB (`automind_test_<tag>` / `automind_mig_<tag>`, create
  with `docker compose exec -T postgres createdb -U automind <db>`; pass `TEST_DATABASE_URL=…5433/automind_test_<tag>`).
- Live replay script (scratchpad, recreate if gone): GET `/api/v1/chats` for the owner cookie, chat id = a new uuid4
  (there is no POST), WebSocket `/ws/chat/<id>` with headers cookie + `origin: http://127.0.0.1:8090`, send
  `{"type":"hello","last_seq":<max seq of turn_events for the chat>}` (0 replays the whole history: old events
  then look like the new turn's — misread once in T306) then `{"type":"user_message","text":…}`, read until `usage`. Do not truncate the
  text (a 900-char cut once looked like a bug). Owner's chat d170b861 messages: `chat_messages` where role='user'.
- Still open in the owner's chat: "отменяй поиск" not a stop (S4); cars settled silently with guessed versions,
  so a later message triggers a report with questions unanswered (bug 8, S5).

The section below (§00) is the history that led to spec 013; §0 and later describe the parked refactoring.

## 00. The agent cannot do its job — FIRST (owner, 2026-11-26)

Owner: "the last chat is the limit of patience… the agent can't do anything". The refactoring (A4c onward) waits:
the dialogue must first stop being confidently wrong. Ask the owner to confirm this order at the start.

**Chat `d170b861` (2026-11-26 19:14): "я выбираю между Clase C Berlina мерседесом и Маздой CX-60".**
1. **"Clase C" became the E-Class.** `shared/vehicle/makes.MakeRegistry.match_model` (called from
   `identification/stages/normalise_name.match_model`): `sound_key("c-class") == sound_key("e-class")` (ratio 100), and
   the same-word-count bonus (+5) lifts that fuzzy 100 to 105, above the `< 100` condition that guards the margin
   check meant for exact names — so a different model is picked as if written exactly (reproduced:
   E-Class 100/105, CLA 90, Clase C 85). The known set had no C-Class because the stored Mercedes-Benz ES line-up
   (`brand_lineups`, 2026-11-26 19:08) is garbage: **one** model, "Clase S", from a news article about S-Class prices.
2. The user's correction ("ты не нашел мерседес класс C") replaced the car → the same path → E-Class again.
3. **"отменяй поиск. пошел в жопу" was not a stop**: classified `correction`, the same E-Class engine question
   repeated. No stop/quit intent exists (bug 10); the complaint went to `feedback` as `correction`, not `complaint`.
4. **Mazda CX-60 silently settled** to "3.3 200 CV RWD Exclusive-Line" on turn 2 without any answer about it (same as
   bug 8, i10 "manual").
5. Self-diagnosis: turn 1 got `wrong_car` + `not_understood` (good), score 0; still no issue below the threshold.

**Diagnosis across 4bb83866 and d170b861**: identification is a stack of heuristics (fuzzy and phonetic matching,
LLM hints as hard filters, a fallback order that reads the user's own evidence last, auto-settling the single
survivor) that guesses with full confidence, never checks the guess against what the user wrote, and never admits
it is unsure. Nothing measures it: no regression suite of real dialogues.

**Plan to propose (owner decides the order):**
- a. **Dialogue regression suite** from the owner's failed chats (4bb83866 MX-30 R-EV + URL, d170b861 C-Class,
  i10 "manual", CX-60 auto-settle, "cancel / go away", complaint during a question) as scripted scenarios with
  recorded search hits/pages; each asserts the car identified and the turn's reply kind; part of `check.sh`.
- b. **Never confidently wrong**: a model name the user wrote is kept unless an exact (or Cyrillic-transliterated)
  match says otherwise — no fuzzy/phonetic jump between distinct models (C→E, CLA); fix the bonus/margin bug;
  the user's words and URL beat the line-up and datasets; a contradiction asks; nothing settles without either the
  user's answer or evidence that names that version.
- c. **Stop, complain, quit** at any step (bug 10), no repeated question (bug 7), a complaint is never parsed as an
  answer (bug 6), no silent settling (bug 8).
- d. **Line-up sanity**: a make's line-up from fewer than N models or from a single news article is not stored.
- e. Then §0a 1–5 and 9 (URL first, EREV, hints, pool, routing, self-diagnosis).

Pre-prod: http://192.168.1.142:8090 runs main `ff93b2f` (up since 2026-11-25). `backend/src/automind/chat.zip`
(untracked, 2026-11-26 16:16) is the owner's — do not commit or delete it.

## 0a. Pre-prod bugs (owner, 2026-11-08) — FIRST, before A4c

Chat `4bb83866` (Mazda MX-30 R-EV vs Hyundai i10; the owner gave the mazda.es R-EV page) — identification never found
the car, and a complaint was taken for an answer. Owner: "my link must be the priority"; "R-EV / EREV is its own
family". Causes found (case_files change log, turn_outcomes, feedback, code):

1. **The user's URL is read last.** `IdentificationService` fallbacks run SourcedVersions → CatalogueRows → OpenWorld;
   only OpenWorld's resolver passes `user_url` to `generation_hints`. SourcedVersions always answered (one dataset
   version), so the page was never opened. Fix: a page the person sent is read first and the version must match it.
2. **No EREV.** `shared/vehicle/engine.Fuel` has no erev, the interpreter prompt says nothing of range extenders: the
   model wrote `fuel: bev` for "R-EV". Decision proposed: EREV a powertrain of its own (fuel vocabulary, interpreter,
   identification, energy; the Deepal/Li EREV-as-PHEV problem is the same), Mazda R-EV its family (rotary generator).
3. **An LLM hint is a hard filter.** `versions.lookup(fuel=…)` → `registered_generation` kept only BEV rows (the EEA
   registers the R-EV as petrol/electric), one version left → settled without asking, although `family: R-EV`
   contradicted it. Fix: the hint ranks, a contradiction asks.
4. **A named version does not rebuild the pool.** After "E-SKYACTIV R-EV 125 kW (170 CV) AT 2WD" the R-EV row was
   created in the catalogue, yet the ladder asked "which engine of the R-EV: EV Prime-Line?" and offered a manual
   gearbox (EV/EREV are automatic only).
5. **Answers routed to the wrong car and language switched**: the Mazda string was taken as the answer to the open
   Hyundai i10 gearbox question ("I did not understand … for Hyundai i10"), reply in English.
6. **A complaint during identification is "not understood"**: "Очень плохо! Ты ничего не нашел" was read as an answer
   to the open engine question; `request_kind=critique` was recognised, but the policy's intake rules run before the
   critique rule, and that rule only reworks an existing report. Fix: acknowledge, never parse a complaint as an
   answer, change tactic (the user's page, the name they gave).
7. **No repeat guard**: the same impossible question asked three times. A repeated question = a dead end: leave it and
   flag the turn.
8. **i10 settled as "manual"** on the complaint turn without an answer — find where the choice came from.
9. **Self-diagnosis would not have seen it**: feedback rows exist (correction, complaint) and scores are low, but no
   signal for "user URL not read" or "user corrected the identified car" (`wrong_car` only on replace_cars/car_edit),
   insight thresholds need 3 per 7 days, and `config/insight.yaml files:` points to paths the refactoring removed
   (identification/identify.py, application/research.py …). Fix: the two signals, a complaint opens an issue at once,
   update the paths and add a gate check that every path there exists.

10. **Complain or quit at any step (owner)**: while the system asks (identification, intake card, choices), the
    user must be able to (a) file a quality complaint and (b) end the dialogue — buttons next to every question,
    not only the report's rating. Both are signals for self-diagnosis: a complaint opens an issue with the turn's
    path and the open question; ending the dialogue during a question ("abandoned at <question kind>") is counted as a
    failure of that step, never as silence.

## 0. Resume acquisition A3 (next action)

**Where we are (2026-11-08, main = A4b merged, PR #124).** Chat services S7–S9c-2 are done. Since S9.3 (PR #116):
rule `storage` (sqlalchemy / `shared.infrastructure.db` outside an `infrastructure/` package, **any** directory) and
module limit **200**, both in the ratchet. Owner's decision: acquisition A1–A8 **before** S9d (tasks.md "S9.3"), one
PR per package, each leaving **0 `storage`, 0 `size`, 0 entries** in its package.

Done: **A1 `reputation/`** (PR #117, −30), **A2 `gates/`** (PR #118, −81), **A3a `pipeline/` storage** (PR #120,
−29: every SQL behind `PipelineStores` in `pipeline/infrastructure/`, records/rules in `pipeline/domain/`,
`ValueSelection` replaced `merge.py`, stages get stores via `AcqPorts.stores`), **A3b job as stages** (PR #121, −23:
`ResearchJob.run()` = opening → search → `stages/car_pages` | `stages/market_pages` → `stages/book`; `contracts.py`,
`scope.py`, `home_market.py`; `AcqPorts.shadow` replaced the lazy gates import, contract `pipeline-knows-no-gates`),
**A3c `parsing/`** (PR #122, −70: `readers/` — spec / spec_check / regex_safety, interpreter, fingerprint,
`ParserRegistry` over `ports` (`ParserBook`, `ReadingLog`, `ReadShadow`, `ParserStoreUnavailable`) + `tally`;
`infrastructure/` — `ParserStore`, reading_log, v1_specs (YAML, deny-list, seed), `wiring.live_readers()` /
`parser_registry()` / `yaml_registry()`; `extraction/` — contracts, areas, extract; `normalise/` — cell_value, labels,
text, fuel, gearbox, numbers). **pipeline and parsing: 0 entries.**
**A4a `registry/`** (PR #123, −67: `domain/` config (`RegistryConfig`), records (`CapabilityView`, `ReviewedCapability`,
…), planning (rank_queryable / ordered_active / pick_candidates), review (`plan_review`), seed_rules over
`SurveyEntry`/`Favourite`; `application/` ports (one `RegistryStoreUnavailable`), `RegistryService`, `SiteAdmission`,
`DailyReview`, `RegistrySeed`; `infrastructure/` one store per port + `wiring` (`registry_service`, `signal_store`,
`site_admission`, `daily_review`, `registry_seed`), repo.py gone; `delivery/registry.py` (startup seed),
`delivery/cli/registry.py` (`python -m automind.delivery.cli.registry seed | review --once`); contract
`registry-services-over-ports`). **registry: 0 entries.**
**A4b `gold/` + `identity_readers/`** (PR #124, −56: gold `domain/` records (`StoredGold`: no ORM row leaves the
store), text, config (`MatchCfg`, `GoldRules`), match, reference, choice; `application/` `GoldLoad` with the strategies
`DatasetGold` / `ReferenceGold`, `ChallengeGold`, ports (one `GoldStoreUnavailable`); `infrastructure/` gold_store
(`GoldStore.best`), candidate_store, loaders (rdw split, `ApiDataset`, `ReferenceFile`), wiring; CLI
`delivery/cli/gold.py`. `identity_readers/`: `web` (was pipeline/identity.py), `domain/registered`,
`DatasetVersions` over `VersionBook`/`LiveRows`, version_store, wiring; `AcqPorts.datasets: LiveRows | None`; contract
`gold-services-over-ports`). **gold, identity_readers: 0 entries.**
Structure baseline 1433 (after S9.4b), mypy report (all src) 195, 14 import contracts. Owner confirmed the A3 split (a → b → c) on
2026-11-08; A4 is split the same way (one PR per package): A4a registry → A4b gold → A4c snapshots/drift/replay.

**The template (follow it for A3–A8; `reputation/` and `gates/` show it):**
- `domain/` — plain records (frozen dataclasses: no ORM row reaches a rule) + pure functions; verdicts stay pure.
- `application/` — services (class, ports in the constructor, public methods read as named steps), `ports.py`
  (Protocols; one `<Area>StoreUnavailable`; split `measure_ports`-style when > 200 lines); every module docstring
  names the errors and what happens on each.
- `infrastructure/` — every SQL; stores map rows → records; `translate_errors(<Area>StoreUnavailable)` from
  `shared/infrastructure/db/errors.py`; `wiring.py` builds the services (callers use `wiring.x()`).
- A table is read by its owner (`scripts/table_owners.yaml`; rule `sql` catches it); a port joining areas the
  contracts keep apart is wired in `delivery/` (e.g. `delivery/baselines.py`, worker handlers injected via
  `entry.run(…, handlers)`). CLIs → `delivery/cli/`.
- Private helpers of another package used from outside → make them public there (A2: `replay/run.load_variants`, …),
  never `noqa: SLF001`.
- Unit tests over fakes for every service: one failure path at least (store down, lost claim, budget, no measure).
- Safety tests are never weakened (A2: `test_no_self_change` flagged `self.budgets` → renamed `agent_budgets`).

**S9.4 States, not words (owner 2026-11-08, on `chat/dialog/runner.py`).** Rules `word` (a state/kind/verdict
compared with a string literal), `errtext` (an exception recognised by its text), `duck` (getattr/hasattr capability)
in `scripts/structure_states.py`; contract code-shape.md "States, not words"; pr-self-check item **States**.
Baseline 1225 → 1557 (+332), PR #125. **S9.4a done** (PR #126): `chat/domain/turn.py` (TurnStatus, JobStatus,
PresetKind, Role, TRANSITIONS, check_move), `chat/dialog/turn/` (entry `route()` table, endings table, journal,
execution, replies, outcome), runner 423 → 160; one provider-failure classifier `shared/contracts/provider_failure.py`
instead of five word lists; structure 1534. **S9.4b done** (PR #127): finished acquisition packages at 0
`word`/`errtext`/`duck`; named states in `acquisition/domain/{gates,versions,claims,truth,tolerance}`, registry
`CapabilityStatus`; structure 1433, mypy report 193. Next: A4c. From A4c on each package step also leaves 0
`word`/`errtext`/`duck`.

**Then A4c** — `snapshots/`, `drift/`, `replay/`
(run 359; their entries incl. word/duck) and A3b-f1 (type `Found.stats` / hits: `SearchStats` / `SourceHit`). Gold readers use `gold/infrastructure/wiring` (`gold_store().best(vid)`, `gold_rules()`); registry callers use
`registry/infrastructure/wiring` (scout gets a `SiteAdmission`, blame judge `signal_store()`). Callers of the parser store use
`ParserStore()` (drift/daily, gates/page_reading) or the lazy imports still listed for agents/replay — A4/A6 remove
them. Then A5 worker, A6 agents, A7 engine top level + `admin_api.py` (1049) → `admin/`, A8
`acquisition/domain` modules over 200 + `infrastructure/fetch.py`. Then S9d (chat: `confirm.py` nodes, `ask.py` →
questions service, `ChallengeValue`, `report/stages/verdict.py` → `ResearchHistory`), S10, S12 rest, S13–S15.
Pre-prod follows main (redeploy after each merged step).

Gate per step: check.sh, then (never in parallel) diff_behaviour, check_checkpoints; PR (body = pr-self-check.md,
answered); merge; update this §0. Never edit files while diff_behaviour runs (it checks out base/head in the tree).

### Workflow per step (what worked S3a–S7)

```bash
set -a; . ./.env.docker; set +a   # POSTGRES_PASSWORD; .env.docker has no TEST_DATABASE_URL, so for a bare pytest:
export TEST_DATABASE_URL="postgresql+asyncpg://automind:${POSTGRES_PASSWORD}@127.0.0.1:5433/automind_test"
scripts/check.sh > $SCRATCH/check.log 2>&1        # ruff, format, mypy strict scope, lint-imports (13), structure ratchet, pytest, vitest
python3 scripts/refactor/diff_behaviour.py --base origin/main --head HEAD   # (not executable) base→head→base, PYTHONHASHSEED=0; must end "differs 0"
cd backend && uv run python ../scripts/check_checkpoints.py      # read-only prod: 0 module paths in blobs, threads load
```
- Moves: `scripts/refactor/move.py <map.yaml>` (maps in `specs/012-refactoring/moves/`; whole packages first);
  after moves `scripts/check_structure.py --write-baseline` only if the count did not grow.
- Structure ratchet baseline `scripts/structure_baseline.txt` (1225 now: +storage, size 200; A1 −30, A2 −81, A3a −29, A3b −23, A3c −70, A4a −67, A4b −56); new violations fail
  the gate; a PR shrinks the entries of every package it touches (pr-self-check.md).
- Migration tests fail with "tables can have at most 1600 columns" → the scratch DB `automind_mig` is worn out by
  roundtrips (dropped columns count): `docker compose exec -T postgres dropdb -U automind automind_mig && … createdb …`.
- Never run two test runs on one DB at once. Commit → push → `gh pr create` → `gh pr merge --merge` → delete
  local+remote branch; update this file's §0 at the end of each step.

## 1. State when parked

- **Pre-production = main** (owner 2026-11-08: "this is not prod but pre-prod; live on the new code that reflects
  the current refactoring"). The old pre-012 stack (`2b5eb92`) is gone; `scripts/deploy.sh up --monitoring` runs main
  (`3373ca0`, PR #127) as project `automind`: app on **0.0.0.0:8090** (`AUTOMIND_BIND=0.0.0.0` in .env.docker; LAN:
  http://192.168.1.142:8090), worker `python -m automind.cli worker`, Prometheus/Alertmanager on localhost. Backup
  before the switch: `backups/automind-20261108-200433.sql.gz`. The owner tests it in parallel and collects bugs;
  **redeploy after every merged refactoring step** (`scripts/deploy.sh up --monitoring`, then a live replay).
- Live check after the switch (2026-11-08): "Deepal S09 vs Lixiang L9" → DONE/REPORT, 26 blocks, €0.0095 from cache
  (first run on a copy of the DB: 42 s, €0.039, L9 now with EREV energy ≈327 km electric — check §3.4 generation).
- Baseline `pre-autonomy` (closes 2026-11-12) ran on pre-012 code until 2026-11-08 19:05 UTC and on 012 code after:
  read its KPIs with that cut in mind before the autonomy decision (§3.1).
- Last gate (A4b): `check.sh` green — 1579 backend passed (2 skipped) + 161 frontend; 14 import contracts kept
  (+`gold-services-over-ports`); structure 1225/1225 new 0; mypy report 195 (gold, identity_readers in strict).
  Behaviour diff vs previous main: differs 0 (same 58, unstable 24, racy 7). check_checkpoints: 529 blobs, 0 paths, 12 threads. Never start pytest while
  diff_behaviour runs (same test DB). If a session dies during diff_behaviour:
  `git worktree remove --force /tmp/behaviour-*/{base,head}`, `git worktree prune`.
- Kept as it was (A3b), worth a look later: the shadow gate's feed of a job also gets the pages relevance dropped
  (`PageTally.shadow_pages`, the old filter `outcome_by_url.get(url)`); harmless for the comparison, but it reads like
  an accident.
- Repo hygiene: no worktrees, no feature branches local or remote.
- Last live check (pre-012): chat ccd5f7d8 (Deepal S09 vs Li L9) — S09 energy computed (EREV estimate), L9 "no data".
- Backup before the last data repair: `backups/automind-20261106-100212.sql.gz`.

## 2. Refactoring — goal and rules

Goal: the same behaviour with less code and fewer places to look. Not a rewrite.

Rules:
- Behaviour unchanged: goldens and `check.sh` green after every step; one step = one PR, merged to main.
- No DB schema change without a migration and the owner's yes (destructive → backup first).
- Import contracts (`lint-imports`, 10 contracts, e.g. `chat-uses-acquire-only`) stay kept; tighten, never loosen.
- Start with an inventory and a written plan (spec `012-refactoring` via speckit, or a short plan in this file),
  show it to the owner, then execute in small steps.

Inventory hints measured on 2026-11-06 (verify, then extend):
- Size: `backend/src` ≈ 45k lines, tests ≈ 22k. Largest modules: `application/compose.py` 1228,
  `infrastructure/db/models.py` 1202, `acquisition/admin_api.py` 1049, `domain/casefile.py` 804,
  `domain/intake.py` 786, `application/identify.py` 721, `orchestration/nodes/compute.py` 714,
  `infrastructure/db/repositories.py` 698, `application/resolve.py` 642. `compose.py` mixes report assembly,
  DB reads (`load_car`) and TCO input building.
- Leftovers of the spec 011 move into `acquisition/`: 17 modules say "moved from … unchanged" — check for
  duplicated or dead paths in `application/` (`repair.py`, `research` remnants) and thin re-export layers.
- 843 `# fmt: skip`, 107 `type: ignore` (mostly `acquisition/api.py` `_engine(...)` returns) — the facade typing
  can be fixed once instead of per call.
- Powertrain: EREV exists in the domain/energy but identity stores EREVs as `PHEV` (`resolve.py` Literal) —
  decide one representation (it caused the 40 kWh plausibility rejection).
- Config: 31 YAML files in `backend/config` (registry_seed_survey.yaml 4.9k lines); check for unused keys and
  defaults duplicated in code (e.g. `prefetch.py` repeats `acquisition.yaml` defaults).
- Repository hygiene: 31 worktrees in `.claude/worktrees/`, 75 remote branches (most merged), 89 local branches;
  root `sec.md` (initial foundation spec of 002 — move to `docs/history/`); `backups/` 25 MB local only.
- Docs: `docs/baseline.md` and `docs/deploy.md` not yet updated for the engine (T126 remainder); review files
  `docs/review-*.md`, `ux-audit-*.md`, `sources-revision-*.md` — archive what is closed.
- Test DB for parallel runs: `TEST_DATABASE_URL=…/automind_test_<name>` needs `automind_mig_<name>` too
  (migration tests replace `/automind_test` by `/automind_mig`).

### 2a. Refactoring plan — superseded by spec 012

**Current plan: `specs/012-refactoring/` (spec, clarifications, plan with steps S0–S15).** The table below is the
first inventory, kept for its measurements.

#### First inventory (2026-11-06)

Measured: src 44.9k / tests 22.4k lines; all 31 YAML files are loaded; all 90 local and 75 remote branches are
merged; the "moved from" modules have no old copies left (sources `application/research.py`,
`incentives_research.py` are gone) — the real debt is layer leaks and large mixed modules.

| # | Step (one PR each) | Risk |
|---|---|---|
| R0 | Hygiene: remove 31 worktrees, merged local+remote branches; `sec.md`, closed `review-*`/`ux-audit-*`/`sources-revision-*` → `docs/history/` | none |
| R1 | Dead code: functions with zero callers (`by_rule`, `version_number`, `same_model_generations`, `compose.completeness`, `selected_values`, `_legacy_basis`, `criteria._normalize`, `all_settled`, `removal_notice`, `_domain_from_url`, …); one-off `repair.py`/`backfill.py` if already applied | low |
| R2 | Config = one source: drop code copies of YAML defaults (`worker/prefetch.py`, `worker/config.py DEFAULTS`, `snapshots/codec.py`, `search.yaml intake.*` repeats in lineup/versions/identify, feasibility, outcome, …); `locate.py` default 8 vs `search.yaml` 6 → YAML wins; unread keys removed | low |
| R3 | Typed facade: `acquisition/api.py` `_engine()` → typed lazy imports, −15 `type: ignore` | low |
| R4 | `compose.py`: DB reads (`load_car`, `tco_car`, `evidence_refs`, `persist_computations`) → infrastructure behind a port; pure car facts → `application/car_facts.py`; report blocks → `application/report_blocks.py`; delete compose from `.importlinter` ignore list | medium |
| R5 | `resolve.py`: DB access → `infrastructure/variant_repo.py`, pure matching → `domain/variant_match.py`; tighten `.importlinter` | medium |
| R6 | `orchestration/nodes/compute.py`: pure helpers (case facts, period totals, verdict extras, …) → application | medium |
| R7 | Mechanical splits with re-exporting `__init__`: `db/models.py`, `db/repositories.py`, `admin_api.py` → packages; `casefile.py` (delta apply), `intake.py` (7 clusters, fix duplicate `_NUM` :181/:564), `identify.py` (fallback, ladder) | low–medium |
| R8 | New contract: `acquisition.pipeline` must not import `application`/`infrastructure.db` (now `pipeline/relevance.py:14-17`) | low |
| R9 | Docs: `baseline.md`, `deploy.md` for the engine (T126 remainder) | none |

Owner questions: (a) EREV as its own powertrain in identity (`resolve.py` Literal + data migration of known
EREVs from `PHEV`) — this changes behaviour and data, so a separate step after R9 or later; (b) delete remote
branches too, or local only; (c) `# fmt: skip` ×843 — leave as is (proposal) or normalise in a separate PR.

## 3. Owner decisions pending (unchanged)

1. **Autonomy (011 T078)**: baseline `pre-autonomy` runs since 2026-11-05 18:11 UTC. On/after **2026-11-12**:
   `docker compose exec app python -m automind.cli baseline close --name pre-autonomy` (012 code runs since 2026-11-08), review
   `/admin` Accuracy + Changes, then the owner decides `registry.autonomy: true` (backend/config/registry.yaml).
2. **Physics check**: review the `fit_physics` envelope before enabling power–mass–acceleration (`config/physics.yaml`).
3. **Used prices in Europe**: no open source allows robots; candidate = user-pasted listing (009 FR-033).
4. **Li L9 generation**: which L9 a buyer means in Nov 2026 (proposal: the current 2026 car; add
   `generations.yaml "Li Auto|L9"` 1st gen 2022–2025 / 2nd gen 2026–).

## 4. Parked functional backlog (after the refactoring, in this order)

1. Live test set of 10–15 typical comparisons (new/used, ICE/HEV/PHEV/BEV, EU and China brands) to fill the
   baseline before the autonomy decision and measure quality (≈ €1–3; estimate first, owner's yes).
2. OBFCM real-world consumption: the loader exists (`acquisition/gold/infrastructure/loaders/eea_obfcm.py`,
   `config/gold_datasets.yaml eea_obfcm`, 2024 collection ≈ 2.1 GB CSV) but was never loaded (gold_values has only
   eea_co2 and rdw rows) and the energy model does not read it. Make it a yearly worker task, then use the fleet
   l/100 km (and PHEV grid kWh) as the car's `consumption_real` when a group matches (make, model, fuel, kW,
   year, ≥ 10 vehicles), labelled "real-world, EU fleet OBFCM".
3. User-pasted listings for used prices (if decision §3.3 is yes).
4. China-market leftovers: Li L9 generation mix (§3.4, then repair + replay with "find"); Deepal S09 spec table shows
   the 53.49 kWh version's battery and lacks max_power; graph test for the market note and `market="CN"` jobs;
   unit tests for CLTC filing / Chinese units / `Aliases.names_of`; `Variant.market` at `upsert_variant`;
   electrive.com robots/terms (details: `docs/history/wip-home-market-research.md`).

5. Found by the spec 012 behaviour diff (2026-11-06): the report's order of criteria with equal weights (e.g.
   ownership_cost and reliability, both 6.2) depends on Python's hash seed (set iteration), so it can differ
   between runs for the user. Fix after the refactoring: a stable tie-break (criterion key).
   Same diff: the order of engine options offered for a model (Kia Sorento "288/265/215 CV" vs "215/265/288 CV") and
   of sources in a block varies between runs (DB reads without ORDER BY / job completion order). Fix: explicit order.
   And `tests/graph/test_limit_pause.py` is timing-dependent (scripts/refactor/racy_tests.txt): make it deterministic.
   `tests/integration/test_catalog_merge.py` failed once in a full run (A4a), 6/6 alone: which duplicate is kept
   depends on row order — give `repair.merge_duplicates` an explicit tie-break.

## 5. Rules that stay in force

- Reply to the owner in Russian. Commit, push and merge to main without review (owner's standing instruction).
- Announce paid live runs with a cost estimate; after a fix, replay the owner's chat live and show the result first.
- Never scrape classifieds; respect robots.txt and terms (a forbidding clause = deny-list); never bypass anti-bot.
- Code, deny-list, robots/terms and budgets are changed only by a person; engine agents change declarative data only
  through gates. Incident fixes go through the engine/issue queue, not by growing chat code.
- Destructive DB changes need the owner's yes and a backup (`scripts/deploy.sh backup`).
- Tests: `scripts/check.sh` must be green; never run two at once on one DB.
- Live replay driver: WebSocket `ws://127.0.0.1:8090/ws/chat/{id}`, cookie from `GET /api/v1/chats`, send
  `{"type":"hello","last_seq":0}`, then `user_message`; confirm with `{"type":"confirm","choice":"yes",…}`;
  "find it" = `{"type":"find","focus_cars":[],"areas":[]}`. Keep the script in the session scratchpad.
