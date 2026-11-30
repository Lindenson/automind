---
name: show-live-result-first
description: "After fixing a live-chat problem, replay the owner's exact chat on the deployed app and show him the real answer before he tests"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b4a7b159-6281-464f-aa13-15d56ac79f7a
  modified: 2026-11-06T08:43:58.447Z
---

After any fix of a problem the owner saw in a live chat, merge + deploy, then replay his exact message on the deployed app (WS driver script; announce cost ≈ €0.1–0.3) and show the real reply/report before he tests. Report honestly what is still wrong.

**Why:** on 2026-11-06 the owner re-tested before the fix was deployed and saw the same broken answer ("он что дебил?"), and later found "нет данных" despite 100+ sources — reporting test-only results frustrated him.

**How to apply:** never say "fixed" from tests alone for user-visible behaviour; verify live, quote the actual answer, list remaining defects. Related: [[autonomy-boundary]].
