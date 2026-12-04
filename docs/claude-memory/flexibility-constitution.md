---
name: flexibility-constitution
description: "owner 2026-12-04 — criterion #1 (\"это конституция\"): behaviour is data (ZEN, prompts, guardrail settings), domain understands concepts, one graph independent of settings"
metadata:
  node_type: memory
  type: feedback
  originSessionId: c2331c24-7c55-464e-b8f6-457d02664648
  modified: 2026-12-04T07:22:53.075Z
---

Owner 2026-12-04: "всё должно быть максимально гибким: промпты / гуардрейл с настройками что нельзя / BRE с
модификацией. классный домен что это понимает. и прекрасный граф, отрабатывающий всё и не зависящий от конкретных
настроек и модификаций правил. это конституция! критерий номер один."

Written up as rules C1–C8 in spec 019 draft (`~/Desktop/automind-019-flexibility-constitution.md`, to move to
`specs/019-flexibility/` after his review; constitution Principle 0 planned, v1.5.0).

**Why:** the owner wants behaviour changed by editing data, not code; patches in code are what he called "костыли".
**How to apply:** in every design and PR check first: is any threshold/list/prompt/choice in Python? (→ ZEN table,
prompt registry, guardrails config, locales). Does a route/node/graph read config or know a row id? (forbidden).
New concept = domain change; new value = data change. Self-check this before other criteria.
Related: [[no-legacy-compat]], [[zen-replaces-cel]], [[structure-over-patches]].
