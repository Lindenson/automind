# `automind.vehicle_identity`

The catalogue: makes, models, generations, variants and line-ups; turns a car description into a known variant.

Spec 018 context — [ADR-043](../../../../docs/adr/ADR-043-contexts-and-ownership.md). Skeleton since T311; the code
arrives phase by phase (`specs/018-chat-v2/tasks.md`) and the old `automind.chat` code it replaces is deleted.

## Public API

`api.py` (frozen types in `api_types.py`): identify(car_description) -> IdentifyOutcome, variant(id) -> Variant, applicability_of(variant) -> ApplicabilityKey.

Publishes: VariantUpserted.

## Owned data

the variant catalogue as the chat sees it (today `chat/domain/identification`, `chat/application/services/identification`; tables `vehicle_variants`, `brand_lineups`, `model_versions` stay acquisition's, read through the adapter).

## Invariants

- A variant is chosen only from the list it was looked up in; nothing unverified enters the catalogue.
- A relative generation ("newer", "такой же") is never a generation name.

## Layers

`api_types` ← `domain` ← `application` ← `api` / `infrastructure` (import-linter, `backend/.importlinter`). Other
contexts and `automind.delivery` import only `api` and `api_types`; `automind.bootstrap.composition` wires the rest.
