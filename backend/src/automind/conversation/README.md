# `automind.conversation`

The dialog: the case, the dialog state, attempts, the turn automaton, budget approvals; reads a message and decides the next step.

Spec 018 context — [ADR-043](../../../../docs/adr/ADR-043-contexts-and-ownership.md). Skeleton since T311; the code
arrives phase by phase (`specs/018-chat-v2/tasks.md`) and the old `automind.chat` code it replaces is deleted.

## Public API

`api.py` (frozen types in `api_types.py`): run_turn(message) -> TurnResult, resume(turn_id, answer).

Publishes: CaseChanged, TurnCompleted.

## Owned data

Case, DialogState, Attempts, turn state, budget approvals (today `case_files`, `turns`, `turn_events`, `chats`, `chat_messages`, `intake_events`, `policy_decisions`, `turn_understanding` in `automind.chat`; they move here at F2/F3).

## Invariants

- A route is chosen by the routing rules, never by the model.
- A typed reply on a money question is a yes only as a whole lexicon phrase (B1).
- An approval covers a research plan only up to its sum (B2).

## Layers

`api_types` ← `domain` ← `application` ← `api` / `infrastructure` (import-linter, `backend/.importlinter`). Other
contexts and `automind.delivery` import only `api` and `api_types`; `automind.bootstrap.composition` wires the rest.
