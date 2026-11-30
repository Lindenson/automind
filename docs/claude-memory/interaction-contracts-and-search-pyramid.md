---
name: interaction-contracts-and-search-pyramid
description: "2026-11-28 owner: every user interaction (buttons, edits, answers) gets a contract + e2e test; search goes top-down as a pyramid of sources"
metadata:
  node_type: memory
  type: project
  originSessionId: 9e9118ac-1aaf-47a9-bec2-4e07eb8729c7
  modified: 2026-11-28T16:23:16.417Z
---

Owner 2026-11-28 (after chat 725e7437, BMW 320d "not found"): "все взаимодействия с пользователем покрыть контрактами
и улучшить до контрактов и оттестировать. должно работать как часы. и по моделям и по поиску". Spec 017 carries it.
Search strategy = pyramid: own catalog + EU registries/datasets + maker sites + big spec DBs first, editorial next,
dealers / small-country sites only for details — never let one dealer page define a model's whole range.

**Why:** buttons were tested on happy paths only (card "not this car" stored model "320 d", lost the year); a
versions list read from one dealer page was taken as complete and the agent told the owner "no such version".

**How to apply:** any new or changed button/answer path ships with its contract row (changes / preserves) and an
end-to-end test; never let the agent assert that something does not exist from one source; see
[[agent-quality-first]], [[show-live-result-first]].
