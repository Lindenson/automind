# Rules for agents working in this repository

These rules bind every coding agent (Claude Code, Codex, Cursor, any other) and every person. They are a summary of
`docs/architecture/SPEC.md`, which is normative: read it before the first change. When this file and the spec
disagree, the spec wins.

Paths: the repository root holds `guard/`, `tools/`, `.github/`, `.claude/` and the spec; the core is
`backend/src/automind/core` and its tests `backend/tests/core`. Paths of the core below (`features/<f>`, `domain/case`,
…) are relative to `backend/src/automind/core`.

## 1. What you must not change

The files listed in `guard/PROTECTED` are the reference slice, the frame and the checks that enforce them. You MUST
NOT edit, move, rename or delete them, and you MUST NOT work around them (copying a protected module to change the
copy, re-exporting a different implementation under the same name, monkey-patching in tests). `guard/etalon.lock`
holds their hashes; CI fails on any difference.

If a task seems to need a change there, stop. Write in the PR description which rule blocks you and why, and leave the
change to the architecture owner (label `architecture-change`). Never rewrite the lock.

## 2. What a passing change looks like

Run `scripts/check.sh` (the whole gate; it starts with `scripts/check_core.sh`, the lock and the core's rules) before
you say a task is done. It must be green. A red check is fixed in the code, never in the check:
do not lower a threshold, skip or xfail a test, add `# noqa`, `# type: ignore`, `# fmt: skip`, or loosen a contract.

## 3. Where code goes (spec sections 1–6)

| What | Where | Never in |
| --- | --- | --- |
| a business decision that is a table of conditions | `features/<f>/rules/*.json` (GoRules JDM) + its golden test | Python `if` chains |
| how the case changes, its states, invariants, events | `domain/case` (methods of `Case`, state types, transitions) | use cases, nodes, views, adapters |
| one transaction: load → outside → rules → `Case` method → save | `features/<f>/usecases.py`, one class, only `__call__` | nodes |
| the wire format of buttons or of the model's output → domain values | `features/<f>/answers.py` (mapper) | the aggregate |
| a result → what the client renders | `features/<f>/view.py` (pure) | use cases |
| board sections → command → use case → board section | `features/<f>/nodes.py`, at most 3 statements, no `if` | — |
| the next node after a node | `features/<f>/routes.py` | nodes |
| storage, the catalogue, LLM, ZEN, LangGraph | `adapters/` behind a port in `ports/` | anything inside the core |

## 4. Migrating a legacy feature (spec section 9)

1. Pin the legacy behaviour with characterization tests (table: input → current output, odd cases marked).
2. Create `features/<name>/` with the shape of `features/version_confirmation/` (checked by
   `backend/tests/core/architecture/test_layer_shapes.py`).
3. Put the decisions in a JDM table with an `_id` and a `_description` per row and a golden test per row; prove the
   table equals the legacy behaviour on the full grid of its inputs, as `backend/tests/core/rules/test_version_decision.py` does; the characterization tests go to
   `backend/tests/core/characterization/` (no skip or xfail there either).
4. Add the states, transitions and methods to the `Case` aggregate; outside `domain/case` nothing builds or copies
   domain objects (`backend/tests/core/architecture/test_aggregate_owns_its_state.py`).
5. Add the feature's sections to `app/board.py`, its nodes to `app/wiring.py` and `app/graph.py`.
6. Switch the legacy path off, delete the legacy code in the same PR, `scripts/check.sh`. While a slice
   rolls out, a per-chat flag picks the path: set when the chat is created, never switched; the legacy path of the
   slice is deleted 14 days after 100 % of new chats run the slice (earlier when no active chat is left on it).

## 5. Never

- `git commit --no-verify`, `git push --force`, editing CI to skip a job.
- A new `skip` / `skipif` / `xfail` anywhere: under `backend/tests/core` none at all; elsewhere the count per file in
  `guard/core/switched_off.json` may only go down.
- `model_copy(update=...)` on a domain object outside `domain/case`; assigning attributes of another object.
- A state as a string (`== "proposed"`), `dict[str, Any]` in the domain or a feature, `Any` outside the allowed modules.
- Catching `Exception` except in an adapter, with `# noqa: BLE001 - <reason>`.
- Two writers of one board section; a node that writes a section it reads.
