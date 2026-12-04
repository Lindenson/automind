# ADR-048: A per-slice flag chosen at chat creation; the legacy path of a slice has a deadline

- **Status:** Superseded by [ADR-049](ADR-049-no-rollout-flags-on-stand.md) (2026-12-04: only the stand, no flag, no shadow)
- **Date:** 2026-11-30
- **Spec:** `specs/018-chat-v2` §G5, D9; `docs/architecture/SPEC.md` §9 ("two mechanisms for one task do not live
  longer than one PR")

## Context

The core takes over the chat one slice at a time (S0 `version_confirmation`, then `clarification`,
`research_approval`, `reading`, `next_action`, assessment / research / report). SPEC.md §9 wants each slice to move
the behaviour and delete the legacy code in the same PR.

On a live service that is too abrupt:
- chats in progress sit on checkpoints of the old graph, and checkpoints are never migrated (spec 018 V8);
- a slice must prove itself on new chats (live replay, owner's chats) before the old path goes.

But a long-lived switch is exactly the "two mechanisms" SPEC.md forbids, and a switch flipped mid-chat splits the
truth: a car's version would live half in `CaseFile.resolution` and half in `Case`.

The owner and the architect, 2026-11-30: a flag is acceptable for the rollout on two conditions — it is fixed per
chat, and it has a deletion date written down. Per slice, not one date for the whole migration.

## Decision

- **One flag per slice** (S0: `version_confirmation`). It is set **once, when the chat is created**, and stored
  with the chat (migration: owner's yes). It is never switched during the chat's life. Chats created before the
  slice exists run the legacy path to their end.
- **Which chats get it:** new chats, by a setting the owner controls (a share from 0 % to 100 %).
- **One writer per datum.** In a flagged chat the core owns the slice's data (S0: the versions of the cars): the
  bridge `adapters/legacy` writes it into `Case`, and legacy code only reads the projection. In an unflagged chat the
  legacy code keeps writing as today. The bridge is one-way only for flagged chats.
- **Deadline.** The slice's legacy path is deleted **14 days after 100 % of new chats run the slice**, or earlier
  when no active chat is left on the legacy path. The deletion is its own task (S0: T404) and removes the flag with
  the code.
- **An active chat** (proposed, the owner confirms at T404): a chat with a turn in the last 14 days. An older chat
  whose legacy path was deleted keeps its case data and runs the slice from its next turn.

## Consequences

- During a slice's rollout two paths exist for that slice only. Proposed (owner confirms at S1): at most one slice
  is in rollout at a time, so the number of live mechanisms stays at two.
- The behaviour diff runs twice per slice PR: flag off (must be "differs 0") and flag on (the listed changes).
- The deletion date depends on traffic, not on the calendar. The owner sees the share and the count of active
  legacy chats (CLI or metric, added with T403).

## How we verify

| Claim | Check |
|---|---|
| the flag never changes in a chat | domain test: the chat's flag is immutable after creation; a repository test that an update cannot change it |
| unflagged chats behave as before | behaviour diff with the flag off: differs 0 |
| flagged chats have one writer | test: with the flag on, legacy code writing the slice's fields fails (the bridge owns them) |
| the legacy path is gone on time | the deletion task opens when the share reaches 100 %; the next-session notes carry its date |
