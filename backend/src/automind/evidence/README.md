# `automind.evidence`

The fact model on the chat side: Source, Observation, Claim, Evidence, Fact, Conflict; research ordered from acquisition.

Spec 018 context — [ADR-043](../../../../docs/adr/ADR-043-contexts-and-ownership.md). Skeleton since T311; the code
arrives phase by phase (`specs/018-chat-v2/tasks.md`) and the old `automind.chat` code it replaces is deleted.

## Public API

`api.py` (frozen types in `api_types.py`): facts_for(variant, attributes) -> FactSet, run_research(plan) -> ResearchOutcome, challenge(fact_id) -> ChallengeOutcome.

Publishes: FactsChanged(variant, data_version), ConflictDetected.

## Owned data

chat-side fact records built from `automind.acquisition.api` (F4a); `automind.acquisition` itself is never edited.

## Invariants

- Every Fact has provenance; no Fact without a Claim and its Source.
- Dependent sources never add up to strong evidence (ADR-033 invariant 3).
- Only `evidence/infrastructure/acquisition_adapter.py` imports `automind.acquisition.api` (from F4a).

## Layers

`api_types` ← `domain` ← `application` ← `api` / `infrastructure` (import-linter, `backend/.importlinter`). Other
contexts and `automind.delivery` import only `api` and `api_types`; `automind.bootstrap.composition` wires the rest.
