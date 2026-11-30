# ADR-034: Business rules are GoRules ZEN decision tables behind a port

- **Status:** Accepted
- **Date:** 2026-11-30
- **Spec:** `specs/018-chat-v2` §G2, D6 (replaces D2); `docs/architecture/SPEC.md` §4 (R1–R7); source
  `source-spec.md` ADR-02, §7

## Context

Spec 018 D2 (2026-11-29) chose CEL expressions (`cel-expr-python`) behind an `ExpressionEvaluator` port, with our
own Kleene layer for `Unknown` and five outcomes. T320 was to spike it.

On 2026-11-30 the owner's architect delivered the etalon. Its reference slice decides with a GoRules ZEN decision
table (`version_decision.json`, 10 rows), evaluated in process by `zen-engine`, and proves the table against the
legacy behaviour on the full grid of facts. The owner chose ZEN ("движок ZEN").

The decisions in today's code are chains of `if` over a few facts:
- which cars go to the versions card (`needs_confirmation`);
- whether the intake or the cost card is shown;
- which action the policy takes (18 rules).

Each is a small table in disguise. The defects of source §19 come from the branches nobody listed, not from the
expression language.

## Options considered

1. **CEL + Kleene layer (old D2).** Expressive, but our own code for three-valued logic, rule files, lint, `why`
   and `diff`; the spike on Python 3.13 was still open.
2. **Python `match` tables in the domain.** No new dependency, but totality and the trace are again ours, and
   tables stay hidden in code.
3. **GoRules ZEN decision tables.** Chosen. Rows with ids and descriptions; hit policy `first` or `collect`; an
   engine with a trace of the matched row; JDM files an editor can open.

## Decision

- A decision of the form "a set of conditions → a variant" is a row of a JDM table of its feature
  (`core/features/<f>/rules/*.json`), never an `if` chain (SPEC.md R1).
- **Input** is a flat frozen pydantic model of facts owned by the aggregate (e.g. `VersionFacts`). **Output** is a
  pydantic model with an enum (`VersionDecision`). The table never sees a domain object (R2).
- The port `DecisionEngine.decide(table, facts) → Decided[O]` returns the value and a `RuleTrace` (table name, hash
  of the JDM text = its version, id of the matched row). The adapter `ZenDecisionEngine` loads each table once (R3).
- **Fail-closed** (R6): no row matched, an output that does not fit its type, or a table that does not load →
  `RuleError`. The turn stops. There are no defaults.
- **`Unknown` is a fact value.** A fact that can be unknown carries an explicit value (`unknown`) and the table has
  rows for it. Instead of evaluating three-valued logic at run time, a test enumerates the grid of allowed fact
  sets and asserts exactly one decision on each (R5). This is the totality proof the source asked of Kleene logic.
- **The source's outcomes map onto this:**
  - `ERROR` = `RuleError`;
  - `UNKNOWN`, `NOT_APPLICABLE`, `on_unknown` fallbacks and criticality = values or columns of the typed output,
    acted on by the aggregate or the use case;
  - policy and routing kinds use hit policy `first`;
  - validation and claim-check kinds (worst outcome wins) are decided at the first such table (slice S3): either hit
    policy `collect` plus aggregation in the domain, or one table per check.
- **Every row** has `_id` and `_description` and a golden test asserting its verdict and its row id (R4). When a
  table replaces legacy code, a characterization test runs the **real** legacy function on the same grid and
  asserts equality, apart from listed bugs.
- **The trace** of every decision is returned by the use case (`Proposal.decided_by`) and written to the Decision
  Trace (T322) when it exists (R7).
- **Tooling** replaces the planned `rules lint / why / diff`:
  - lint = the architecture tests (row ↔ golden, totality, equal to legacy);
  - why = the `RuleTrace` of a decision;
  - diff = two versions of a table run over the grid or a recorded dataset (a CLI with slice S4).

## Consequences

- A new runtime dependency: `zen-engine` 2.1.8 (MIT, a Rust wheel `cp38-abi3-manylinux_2_28`, x86_64 and aarch64).
  Checked 2026-11-30: it installs in `python:3.13-slim`, and the etalon's tests pass on Python 3.13.15 with the
  packages of `backend/uv.lock`.
- The CEL spike (T320) and the `ExpressionEvaluator` port are dropped. `shared/rules` is not built; the rule port
  lives in `core/ports/decisions.py` (protected).
- ZEN's own expression language appears in table cells. Cells stay simple comparisons. A cell that needs more is a
  sign the fact should be computed by the aggregate first.
- JDM files are long JSON (185 lines for 10 rows). Review reads the golden test table beside it; the rows' ids
  and descriptions carry the meaning.

## How we verify

| Claim | Check |
|---|---|
| every row is named, explained and tested | `test_every_table_row_is_named_explained_and_tested` (core architecture tests) |
| the table decides every allowed fact set exactly once | totality test over the grid per table |
| the table equals the behaviour it replaces | characterization test against the real legacy function (`backend/tests/core/characterization/`) |
| the engine is fail-closed | fixtures `gaps.json`, `bad_output.json`, `broken.json` → `RuleError` |

This ADR is wrong if tables need expressions beyond comparisons in most cells, or if the grid of a table grows past
what a test can enumerate. Then the facts are split, or the table is split into steps.
