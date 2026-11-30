# `automind.assessment`

Pure computation over the case and its facts: hard constraints, scoring, TCO, verdict, sensitivity, information value.

Spec 018 context — [ADR-043](../../../../docs/adr/ADR-043-contexts-and-ownership.md). Skeleton since T311; the code
arrives phase by phase (`specs/018-chat-v2/tasks.md`) and the old `automind.chat` code it replaces is deleted.

## Public API

`api.py` (frozen types in `api_types.py`): assess(case, facts, config) -> Assessment, information_value(case, facts) -> VoIPlan.

Publishes: —.

## Owned data

nothing persistent.

## Invariants

- Hard constraints are applied before ranking.
- Missing data is Unknown, never a good or a bad score.
- Same input and versions give the same output (no clock, no randomness inside).

## Layers

`api_types` ← `domain` ← `application` ← `api` / `infrastructure` (import-linter, `backend/.importlinter`). Other
contexts and `automind.delivery` import only `api` and `api_types`; `automind.bootstrap.composition` wires the rest.
