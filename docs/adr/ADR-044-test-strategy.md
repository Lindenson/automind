# ADR-044: Test strategy and evals for Chat v2

- **Status:** Accepted
- **Date:** 2026-11-29
- **Spec:** `specs/018-chat-v2` (T300; source `source-spec.md` ADR-12, §18)

## Context

Spec 018 replaces the chat with a deterministic decision core. The source plan (§18) asks for tests that check
properties, not coverage: invariants, boundaries, conflicts, failures, reproducibility and the instability of the LLM.
It measures the tests themselves by mutation score.

The source was written from an old archive with no tests (spec 018 V1). The repository already has:
- about 2 060 backend tests and 166 frontend tests, run by `scripts/check.sh`;
- 15 import-linter contracts and the structure ratchet (`scripts/check_structure.py`);
- the behaviour diff (`scripts/refactor/diff_behaviour.py`, base vs head, "differs 0");
- Hypothesis in the policy regression (10 000 cases against the frozen old chain) and in `decide`;
- golden dialogues G1–G17 (`backend/tests/golden/`, scripted model outputs, strict `known_bug` turns);
- the policy golden fixtures (`tests/unit/chat/dialog/policy/golden/`);
- the 148-case understanding eval, run nightly from the host crontab (`scripts/eval_understanding.sh`).

Missing are:
- mutation testing;
- golden sets for the text helpers that 018 turns into extractors;
- rule tests bound to the rules;
- consumer contract tests per context;
- failure scenarios;
- Snapshot replay;
- repeated (N-run) LLM evals.

This ADR fixes the levels, where each lives, what gates a PR, and what runs at night.

## Options considered

1. **Adopt the source's harness as written** (new pytest setup, testcontainers, CI from scratch). Rejected: it would
   duplicate a working harness and the gate the owner already uses.
2. **Keep today's harness only.** Rejected: nothing measures test quality, the extractors would have no language
   coverage, and the instability of the LLM is invisible (one run per case).
3. **Map the source's levels onto today's harness; add only what is missing, each in the phase that builds the code
   it tests.** Chosen.

Mutation tool: **mutmut** (pytest-native, config in `pyproject.toml`, incremental cache). cosmic-ray needs a separate
session database and worker setup for the same result.

## Decision

### 1. Levels

| Level (src §18) | Today | Added in 018 | Gate |
|---|---|---|---|
| unit domain | `tests/unit/**` | mutation score of the new domain packages (§3) | PR: green. Phase acceptance: mutation ≥ 80 % |
| property-based | Hypothesis in policy regression, `decide`, relevance | one property test per invariant of src §18, in the phase that builds the invariant's code (§2) | PR: green |
| golden extractors | — | `tests/golden/extract/<extractor>/<lang>.yaml` (§4) | PR: 100 % pass, known bugs as strict xfail; F1: ≥ 50 cases per language per extractor |
| rules | policy golden fixtures, `test_rules.py` | each YAML rule carries positive / negative / boundary / unknown cases; the loader refuses a rule without them; conflict test of each set; `rules lint` (overlap) in `check.sh` (F2) | PR: green, lint clean |
| contract | import-linter; the frozen-interface test (T311) | consumer tests of each context's `api.py` (`tests/contract/<context>/`); one shared suite per port, run on the fake and on the real adapter | PR: green |
| scenario | `tests/graph`, golden dialogues on cassettes | per route of src §1: number of LLM calls, stops, automaton states; every UX row of src §15; every 017 interaction contract as a row (F3) | PR: green |
| failure | scattered unit tests | the 11 failures of src §18 as scenario tests with the expected automaton state and reply (F3, `tests/scenario/failures/`) | PR: green |
| replay regression | behaviour diff; policy regression vs the frozen chain | Snapshot `replay` over a regression set of stored snapshots (F2 T322, `tests/replay/`) | PR: 100 % match, or only the changes the PR lists |
| LLM evals | understanding eval, nightly, N = 1 | N runs per case, all chat-side operations of V5 (§5) | the PR that changes a prompt, schema or model attaches the report; a regression blocks the merge |

Real adapters run against the compose Postgres test database (`automind_test`; ADR-020), not testcontainers. A
parallel worktree gets its own `automind_test_<tag>`.

Deterministic tests never call a model or the web. They use fakes, the hand-written cassettes (until F3), or recorded
replies replayed from a Snapshot (from F2). The `live` marker stays opt-in and paid.

### 2. Invariants and where they are tested

| Invariant (src §18) | Phase / task |
|---|---|
| automaton: random event sequences, including duplicates and restarts, never take an unlisted transition, repeat a side effect or exceed the budget | F3 (T354) |
| rules: `ERROR` never yields `PASS` of a set; three-valued logic matches the Kleene truth tables | F2 (T321) |
| evidence: a source with the same `origin_id` never raises `EvidenceQuality`; re-extraction never creates a new Claim | F4a (T341) |
| report: every number in a report's text comes from a placeholder that refers to a Fact or Inference | F4b (T361) |
| determinism: same input and versions give the same `Assessment`, verdict and claim candidates | F5 (T371) |
| monotonicity: a fact improving in a car's favour never lowers its score; a narrower interval never moves `DecisionUncertainty` to a worse class | F5 (T371) |
| hard constraints: a `VIOLATED` car never wins, whatever the weights | F5 (T371) |
| symmetry: the order of the cars does not change the verdict | F5 (T371) |

Hypothesis profiles live in `backend/tests/conftest.py`:
- `ci` (default): derandomized, no example database, so a failure reproduces on any machine;
- `nightly`: ten times the examples, random seed, run from `scripts/mutation.sh`.

A failing example that nightly finds becomes an `@example` of that test.

### 3. Mutation testing

- **Script.** `scripts/mutation.sh` runs `mutmut` over the new domain packages:
  - `shared/{kernel,extract,rules,trace}`;
  - `<context>/domain` for the five contexts;
  - `<context>/application` once it holds logic.

  It is added with the first such package (T313). It follows the pattern of `eval_understanding.sh`: host crontab
  at night, a `flock`, results in `eval-runs/mutation/` (gitignored) as `<date>.json` plus `latest.json` with the
  score per package.
- **Not in `check.sh`.** The score is a phase acceptance number, quoted in the phase's last PR. A package below
  80 % blocks the phase, not each PR.
- **Surviving mutants.** One is either killed by a new test or marked equivalent (`# pragma: no mutate` with a
  reason). Marks are counted in the report.
- **Old code.** Old packages are not mutated; they are deleted by 018 (D3).

### 4. Golden files

- **Layout.** All golden data lives under `backend/tests/golden/<area>/`:
  - `extract/<extractor>/<lang>.yaml` (F1);
  - `guard/` (today's guard, until F4b);
  - `text_helpers/` (T301: today's `phrases` and `domain/understanding` helpers, until their wrappers are deleted).
  
  The dialogues G1–G17 stay at the top of `tests/golden/` until F3 replaces them with scenario tests. Then they are
  deleted together with their cassettes.
- **Case.** `{text, expect, tags}`. Tags name the class: `positive`, `negative`, `boundary`, `negation`,
  `number_format`, `mixed_language`. A case may add `bug:` with the source's bug id `B<n>`, or `N<n>` for a defect the goldens found that the register lacks (listed in `tests/golden/README.md`).
- **Bugs.** A case with `bug:` is a **strict xfail**. `xfail_strict = true` is set in `pyproject.toml` (T301), so a
  fix that makes it pass fails the run until the marker is removed. The fixing PR removes the `bug:` key.
- **Performance.** Each extractor also has a regex performance test: 10 000 characters of adversarial input
  ≤ 5 ms (T313).

### 5. LLM evals

- **Operations.** One eval set each for the chat-side operations (V5): `understand`, `interpret_reply`,
  `resolve_version`, `phrase_claims`, `answer_general`. Each set is built from the owner's real chats with names,
  e-mails and ids masked. The 148-case understanding set is re-labelled to the new output at T352.
- **Runs per case.** `eval.runs` in the eval config: N = 5 for a PR that changes a prompt, a schema or a model;
  N = 1 at night (today's cost, ≈ €1.15). The per-case seed is recorded.
- **Metrics:**
  - mean accuracy per field;
  - the **unstable share**: cases where at least one of N runs produced a wrong *accepted* candidate, that is one
    the grounding rules let through;
  - from F5, the **verdict stability** of full turns: the same verdict and uncertainty class in N runs, target
    ≥ 98 %. The text may differ, the decision may not.
- **Gate.** A PR that changes a prompt, schema or model puts the N = 5 report in its body. A drop beyond the
  tolerance of the eval's config, or a higher unstable share, blocks the merge until the owner accepts it.

## Consequences

- `check.sh` stays the one PR gate and grows only by fast checks: golden files, rules lint and contract suites.
  Mutation runs at night.
- **Cost.** The paid part is the N = 5 runs on prompt, schema and model changes (≈ €6 per operation set at today's
  prices). Nightly runs keep N = 1.
- **Retirements.** Hand-written cassettes and the behaviour diff retire with the old graph at F3. From then on,
  Snapshot replay and scenario tests carry the regression.
- **Equivalent mutants.** Each mark is visible in the nightly report, so mutation score cannot be gamed silently.

## How we will know it is wrong

- **Live misses.** Each live miss on pre-prod (the owner's chats) is filed under the level that should have caught
  it, and gets its test there. If a phase sees two or more misses at a level its acceptance called covered, that
  level's design is reopened.
- **Score versus bugs.** If the mutation score stays ≥ 80 % while extractor bugs still reach pre-prod, the goldens
  are too narrow. In that case, add categories, not mutants.
- **Too few runs.** If the unstable share stays above 10 % at N = 5, N is too small to see the instability: raise N
  for that operation.
