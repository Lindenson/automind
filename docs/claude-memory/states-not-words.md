---
name: states-not-words
description: owner 2026-11-08 on chat/dialog/runner.py — states as enums + transition tables, never word comparisons; generalise a found antipattern into a checker rule
metadata:
  type: feedback
---
No decision on words: statuses/kinds/verdicts are StrEnum members, a lifecycle is a transition table with one
`move()`, the (state, input) → action decision is a pure tested function, errors classified by type, no
getattr/hasattr capabilities. Checked by rules `word`/`errtext`/`duck` (scripts/structure_states.py, spec 012 S9.4).

**Why:** owner called runner.py "architectural chaos… checks against words instead of constants and clear states —
spaghetti", then asked why the rule is not applied to all similar places at once.

**How to apply:** when the owner flags one bad file, turn the pattern into a checker rule with a ratchet baseline
and an inventory across the repo, not a one-file fix. Related: [[refactoring-clarity-criterion]],
[[refactoring-typed-api-bar]], [[storage-rule-everywhere]].
