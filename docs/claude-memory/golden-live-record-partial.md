---
name: golden-live-record-partial
description: golden `-m live --record` writes cassettes even when the run fails; all LLM fallbacks are Gemini
metadata:
  type: project
---

`pytest tests/golden -m live --record -k <id>` rewrites the turn cassettes even when the live run fails (2026-12-10:
Gemini prepayment credits depleted, 402 RESOURCE_EXHAUSTED → g13 cassettes half-written). The gateway's fallbacks
are all Gemini models, so one depleted account stops every live run.

**Why:** a failed recording silently corrupts the replay cassettes.
**How to apply:** copy the cassette dir aside before recording; after a failed run `git checkout` it. A paid
re-record still needs the owner's "да" each time ([[show-live-result-first]]).
