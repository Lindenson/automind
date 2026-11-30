---
name: refactoring-clarity-criterion
description: "Spec 012 refactoring — owner's acceptance bar is maximal clarity, zero spaghetti, recognisable patterns and architecture; self-check every step against it"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 0098cf73-3d3c-40fd-ab46-abfa353020e9
  modified: 2026-11-06T09:57:37.817Z
---

For spec 012 (structural refactoring, 2026-11-06) the owner's criterion is **maximal clarity of what happens, zero
spaghetti, named patterns, visible architecture** — "запомни это и контролируй себя".

**Why:** the owner is a Java developer and found the backend unreadable (huge mixed modules, logic in graph nodes,
regexes inside logic, no package docs). He judges each step by whether a newcomer understands the flow at a glance.

**How to apply:** before every refactoring PR, self-review: one concept per module; use case = class with `run()`
(reaction to a user action); service = class with ports in the constructor and a `run()` listing named stages
(stages = pure functions in own modules, fallbacks = Protocol strategies); dialog state machine in one package
`chat/dialog/` (typed state, transitions table, policy, thin nodes); dependencies one way
delivery → usecase → dialog → services → domain + ports ← infrastructure. If a diff adds a helper "somewhere
convenient", a flag argument, or logic in a node — stop and restructure. Related: [[autonomy-boundary]],
[[show-live-result-first]].
