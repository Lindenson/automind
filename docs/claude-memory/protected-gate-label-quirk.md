---
name: protected-gate-label-quirk
description: architecture-change PR blocked by protected-change-gate although labelled → close/reopen the PR
metadata:
  type: reference
---

`.github/workflows/architecture.yml` job protected-change-gate reads labels from the `pull_request` event payload and
does not run on `labeled`; "Re-run" reuses the old payload, and even `gh pr create --label` can miss (label lands
after `opened`). Fix: `gh pr close N && gh pr reopen N` (hit on #214, 2026-12-04). Workflow is the owner's.
Related: [[zen-replaces-cel]].
