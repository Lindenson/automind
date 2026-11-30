---
name: structure-over-patches
description: "2026-11-30 owner: small fixes are visible but \"the main thing does not change\" — prioritise structural steps of spec 018, report against the plan"
metadata:
  node_type: memory
  type: feedback
  originSessionId: f6d823fa-fe0b-4154-9c6e-2c33c0e04483
  modified: 2026-11-30T06:58:33.710Z
---

Owner 2026-11-30, after F0 (T302–T305 bug fixes on the old chat): "я вижу твою работу по мелочам но главное не
меняется" — he wants the new structure, the rules engine (BRE/CEL) and a clean guard replacement, not more patches.

**Why:** patches to code that spec 018 deletes (guard.py, phrases.py, report_*) are thrown away; he measures
progress by structure appearing (F1 T311 skeleton, F2 rules engine, F4b claims instead of guard).

**How to apply:** after F0 go straight to structural tasks; avoid new patches of old chat code unless a bug is
dangerous on pre-prod (money, false numbers); in reports say plainly which work is structural and which is a patch,
and map it to the 018 phases and dates. See [[chat-v2-architecture-shift]], [[refactoring-clarity-criterion]].
