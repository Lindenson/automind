# ADR-033: Deterministic decision core; the LLM only proposes

- **Status:** Accepted
- **Date:** 2026-11-30
- **Spec:** `specs/018-chat-v2` (T310; source `source-spec.md` ADR-01, §2, §3, §9)

## Context

Source §2 traces almost every chat defect to three decisions:

1. **The model writes freely and code cleans up after it.**
   - The interpreter returns a delta that `checks.*_from_words`, `engine_hints`, `cars_safety_net` and
     `makes_missed` then correct.
   - The reporter writes prose and `dialog/guard.py` cuts sentences out of it.
   - Result: layers of patches, sentence fragments, invented numbers that slip through.
2. **Language understanding is regexes on word lists in code** (`yes_or_no`, `amounts_in`, `condition_of`, …),
   with no negation, word boundaries or locales. Each incident added a word, not a fix (golden xfails B1, B5, B7,
   B8, B15–B17 in `backend/tests/golden/`).
3. **Every turn runs one pipeline** (`load_case → interpret → apply_delta → identify → assess → policy`), and what the
   request is gets decided only at the end. Hence `hops`, `PassLimit` and hidden `route=` keys in the state.

F0 (T302–T305) removed the worst consequences:
- typed yes/no on money;
- approval bound to the plan;
- guard fail-closed.

It did not change the three decisions. The owner, 2026-11-30: "я вижу твою работу по мелочам, но главное не меняется".

## Options considered

1. **Keep the LLM-centred flow and harden the cleaners.** This is what 013–016 did. Every new cleaner is another
   place where the model's text and the code's view of the case can disagree. Rejected.
2. **Let the model decide, and audit its decisions after the fact** (LLM judge, self-reported confidence). This
   cannot be reproduced, and self-confidence is not calibrated. Rejected.
3. **A deterministic core decides everything that affects the outcome. The LLM runs closed, typed operations and
   returns candidates only.** Chosen.

## Decision

### Layers

| Layer | Holds | Property |
|---|---|---|
| Deterministic core | extractors, normalisation, validation, applicability, facts, rules, policy, route, scoring, verdict, research plan | same input + same versions → same output |
| Probabilistic intelligence | the chat-side LLM operations (spec 018 V5); extraction inside acquisition (untouched) | returns candidates; decides and confirms nothing |
| Evidence and decision repository | Source, Claim, Fact, Conflict, Decision Snapshot | immutable records with versions |
| Observability and audit | Decision Trace, metrics, logs | a required contract, not optional logging |

### The LLM boundary

- The LLM is called only through a closed catalogue of operations:
  - `understand`, `interpret_reply`, `resolve_version`, `phrase_claims`, `answer_general` (spec V5);
  - their contract, limits and fallbacks are ADR-035.
- Each operation:
  - has a typed input and a typed output schema;
  - returns a **candidate**, which must pass the schema and the owning context's rules before anything changes.
- **The model must not:**
  - choose a route or a policy;
  - create a `Fact`;
  - name a variant outside the list it was given;
  - add report claims outside the admissible set;
  - write numbers about the case's cars as text;
  - call tools in a dialog operation.
- This is enforced by the architecture: typed outputs, no tools, rules decide. Prompt wording does not enforce it.
- **Self-reported confidence is ignored.** Code computes `ExtractionConfidence` from the evidence:
  - `EXACT` / `PARSED`: the quote is found and an extractor reads the value;
  - `INTERPRETED`: a value with no literal support.

### Three invariants

Breaking any of them is a bug, not a feature.

1. **No hidden business logic.** A condition that changes the outcome lives in a rule, a policy, a domain algorithm
   or an ADR. A prompt describes the task and the format, never a policy ("if the budget is below X, advise …" is
   forbidden).
2. **No decision without grounds.** If the facts, rules and policy behind a verdict cannot be shown, the verdict is
   `INSUFFICIENT_DATA` or `REQUIRES_REVIEW`, never `COMPLETED` (outcomes in ADR-038).
3. **No automatic gain in certainty.** None of these add up to strong evidence:
   - the same statement extracted again;
   - several answers from one model;
   - many dependent sources (reprints, one press release).

   The independence rule is in ADR-036.

### Principles that follow

- **Fail-closed.** An error never passes a check; missing data is `Unknown`, never a negative or positive fact.
- **Extraction is separate from decision.** Extractors (code, ADR-046) and LLM operations produce candidates. Rules
  decide. No rule reads raw text.
- **Rules are data, algorithms are code.**
  - Rules: validation, applicability, policy, routing and claim checks, in versioned GoRules ZEN decision tables (ADR-034; CEL until 2026-11-30).
  - Code: text parsing, scoring, simulation and information value, as tested domain code.
  - Lexicons live in `locales/`.
- **Three uncertainty measures are never mixed.** `ExtractionConfidence`, `EvidenceQuality` and
  `DecisionUncertainty` (plus `ValueSpread`) are separate types (T312). A field named plain `confidence` is
  forbidden in the new packages.
- **Load, then compute, then save.**
  - No `async` in domain code.
  - Time and randomness come in as arguments, so a replay is exact.
- **Invariants in types.** Value objects instead of strings, no `Any` in domain or application, impossible states
  cannot be represented.

## Consequences

- The chat is rebuilt as five contexts on shared libraries (ADR-043). The old pipeline is replaced phase by phase
  (strangler, spec D3). Each phase deletes the code it replaces:
  - the shadow interpreter and the `checks.*_from_words` / `engine_hints` / `cars_safety_net` / `makes_missed`
    safety nets → at F3;
  - `guard.py` → at F4b.
- A turn costs more code paths up front: extractors and rules run on every message. In return, the LLM calls per
  route are fixed and countable (source §1 budgets, ADR-035).
- Prompt review gets one explicit check: no business condition in the prompt text.
- Behaviour changes are visible as rule or code diffs with tests, not as prompt edits.
- Acquisition is out of scope (spec §A). Its page readers stay LLM extractors, and their output reaches the chat as
  claims through the `evidence` adapter (F4a).

## How we verify

| Claim | Check | Phase |
|---|---|---|
| Same input → same output | Snapshot replay of stored decisions: 100 % match (`tests/replay/`, ADR-037) | F2 |
| No decision without grounds | every policy decision has a Trace; a verdict with an empty basis is never `COMPLETED` (property test) | F2 |
| No hidden logic in prompts | review checklist item on every prompt PR; prompts versioned with schema and eval (`prompts/<op>/v<N>/`) | F3 |
| The model proposes only | scenario tests: a "captured" operation output that violates the schema or a rule changes nothing | F3 |
| No numbers from the model | no number in a report without a Fact or Inference (F4b acceptance) | F4b |

This ADR is wrong if, after F3, live misreadings still need code patches outside the extractors and the rule
files. The signal is a new `checks.*`-style cleaner appearing in a PR.
