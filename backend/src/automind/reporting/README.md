# `automind.reporting`

The report and answers: admissible claims built by code, phrased by the model, rendered per language.

Spec 018 context — [ADR-043](../../../../docs/adr/ADR-043-contexts-and-ownership.md). Skeleton since T311; the code
arrives phase by phase (`specs/018-chat-v2/tasks.md`) and the old `automind.chat` code it replaces is deleted.

## Public API

`api.py` (frozen types in `api_types.py`): compose(assessment, lang, persona) -> Report, answer_from(report, question) -> Reply.

Publishes: —.

## Owned data

the `Computed` cache by fingerprint (F4b).

## Invariants

- No number in a report without a Fact or an Inference behind it.
- The model only selects and phrases admissible claims.

## Layers

`api_types` ← `domain` ← `application` ← `api` / `infrastructure` (import-linter, `backend/.importlinter`). Other
contexts and `automind.delivery` import only `api` and `api_types`; `automind.bootstrap.composition` wires the rest.
