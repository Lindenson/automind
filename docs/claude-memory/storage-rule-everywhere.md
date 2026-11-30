---
name: storage-rule-everywhere
description: "owner caught SQL in acquisition/reputation/baseline.py — \"ports don't separate code and infra\"; the storage rule must cover every module, not only dirs named application/domain"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 250ad150-5181-42fe-8246-09b31519d395
  modified: 2026-11-07T20:50:43.962Z
---

Storage through a port applies to EVERY module outside `*/infrastructure/**`, not only to packages named
`application/` or `domain/`. On 2026-11-07 the owner showed `acquisition/reputation/baseline.py` (raw SQL inside the
KPI logic, CLI in the same file) and said ports again don't separate code from infrastructure.

**Why:** `scripts/structure_api.py` and the import contracts only looked at `/application/` and `/domain/`; acquisition's
flat packages (pipeline, gates, reputation, agents, worker, …) and observability had no layer, so 60 modules with
sqlalchemy/sessionmaker outside infrastructure were invisible to the ratchet. A green gate hid it.

**How to apply:** when judging "is this clean", grep for sqlalchemy / sessionmaker / `shared.infrastructure.db` in the
touched code regardless of directory names; the ratchet rule `storage` (spec 012 S9.3) checks it. Don't claim a
layer is clean because its contract is "KEPT" — check what the contract actually covers. Related:
[[refactoring-typed-api-bar]], [[refactoring-clarity-criterion]].
