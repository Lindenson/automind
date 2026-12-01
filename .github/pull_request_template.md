## What changes

<!-- one paragraph: the feature or the fix, the spec rules it touches (e.g. "migrates `intake_card` per F1-F7") -->

## Checklist (spec section 9)

- [ ] `scripts/check.sh` is green locally (it starts with `scripts/check_core.sh`)
- [ ] No file of `guard/PROTECTED` changed — or the PR is labelled `architecture-change` and a code owner reviews it
- [ ] A migrated feature has the reference shape (`dto`, `usecases`, `answers`, `view`, `nodes`, `routes`, `rules/`)
- [ ] Business decisions are in the `Case` aggregate or in a decision table, not in a node, use case or view
- [ ] Every new decision-table row has an `_id`, a `_description` and a golden test
- [ ] The legacy behaviour it replaces is pinned by a characterization test in `backend/tests/core/characterization/` (or the change is listed as a bug fix)
