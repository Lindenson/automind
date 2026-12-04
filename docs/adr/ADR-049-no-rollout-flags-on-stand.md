# ADR-049: No rollout flags on the stand; a slice goes live and deletes its legacy code in one PR

- **Status:** Accepted
- **Date:** 2026-12-04
- **Supersedes:** [ADR-048](ADR-048-per-slice-flag.md)
- **Spec:** `specs/019-flexibility/spec.md` D11, D12, D20, §3.2; `specs/018-chat-v2/spec.md` §G5;
  `docs/architecture/SPEC.md` §9 ("two mechanisms for one task do not live longer than one PR")

## Context

ADR-048 introduced a per-slice flag set at chat creation, a shadow run of S0 until S1, and a deadline of 14 days
after 100 % of new chats run the slice. It protected chats in progress on a live service.

The owner, 2026-12-04 (D11): there is only the stand. Old chats, requests and checkpoints do not have to be kept.
With nothing to protect, the flag only buys a second mechanism for each slice, a shadow metric nobody acts on and
a second behaviour diff per PR — exactly what SPEC.md §9 forbids.

The flag also forced S0 to wait for S1: the identification ladder (spec 008: `open_world`, `intake/pick.py`) writes
the version too, so S0 could only go live together with S1. Without a flag the ladder is moved behind `Case` in the
same PR as S0 (D20).

## Decision

- **No per-chat flag, no shadow, no deadline.** A slice goes live in the PR that introduces it and deletes its
  legacy code in the same PR (D12, SPEC.md §9).
- **One writer from the first PR** (D20). For S0 the identification ladder stops writing the version: its result
  becomes what the person named (`CarIdentity`) and `version_decision` decides. An AST test fails on a write of
  `variant_id` / `resolution` outside the bridge.
- **Checkpoints are reset** on the stand at each slice deploy until S5 (spec 019 §3.2): the shape of the state
  changes and there is no checkpoint migration. The PR and the deploy note say so.
- `LegacyCases` keeps only `LIVE`; `SHADOW` and its metric go in step 1b. `case_v2` and the projection for legacy
  readers (assessment, policy, report) stay until S5.
- The behaviour diff runs once per slice PR and lists the intended changes.

## Consequences

- One mechanism per slice at any time; no flag to remove later, no task waiting on traffic (T404 is cancelled).
- A slice PR is larger: it carries the new path, the legacy deletion and the move of every other writer of its
  data (for S0: the ladder, `revalidation`, the intake card's yes).
- Chats open on the stand during a deploy lose their checkpoint. Accepted by the owner (D11).
- An accepted regression is counted, not hidden: "generation no longer on sale" for a confirmed version of a new
  car is kept until S1 and counted by `automind_core_offsale_kept_total` (D23; threshold set by the owner).
- If the service ever gets real users, a rollout mechanism is a new decision (a new ADR), not a revival of ADR-048.

## How we verify

| Claim | Check |
|---|---|
| no second path for a slice | the slice PR deletes the legacy functions it replaces; `scripts/check.sh` green |
| one writer of the version | AST test: `variant_id` / `resolution` written only by the bridge in `core/adapters/legacy` |
| no flag remains | no flag field on the chat, no `SHADOW` mode in `LegacyCases` after 1b |
| checkpoint reset announced | the slice PR and the deploy note carry the warning |
