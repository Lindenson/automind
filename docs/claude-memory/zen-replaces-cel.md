---
name: zen-replaces-cel
description: 2026-11-30 the owner's etalon became normative for spec 018 — ZEN rules, one core/Case, slices with a per-slice flag, guard files are the owner's
metadata:
  type: project
---

2026-11-30: the owner's architect (@Miguel) delivered `automind-core-etalon.zip` (normative
`docs/architecture/SPEC.md` + reference slice `version_confirmation` + guard/lock). Owner decided:
- **GoRules ZEN** (`zen-engine` 2.1.8, MIT, abi3 wheel works in python:3.13-slim) replaces CEL (018 D2 → D6, ADR-034).
- Structure `backend/src/automind/core`, **one aggregate `Case`**; facts/sources behind their own port (case holds
  refs); attempts in `Case.Clarification`; turn process on the board; catalogue = port `VersionCatalogue`,
  resolver versions `Source.RESOLVER` always confirmed (ADR-043 revised).
- Migration **slice by slice** (S0 version_confirmation → S1 clarification → S2 research_approval → S3 reading →
  S4 next_action → S5 assessment/research/report); **per-slice flag** set at chat creation, never switched; legacy
  path deleted 14 days after 100 % new chats on the slice (ADR-048). No common end date.
- P5: no skip/xfail in `backend/tests/core`; ratchet elsewhere (`guard/core/switched_off.json`).
- Protected files (`guard/PROTECTED`) are the owner's: the agent only prepares patches; the owner commits with the
  label `architecture-change`. Never rewrite `guard/etalon.lock`.
- 2026-12-01 G0 merged (PR #199) by the agent on the owner's explicit "делай это"; main protected (PR + checks
  `check`/`protected-change-gate`, admins included); code-owner review off until the agent has its own non-admin
  account. 2026-12-01: agent now works as GitHub `baba99tanya-web` (Write, no admin; classic token — a
  fine-grained one cannot write to another user's repo); `Lindenson` logged out of gh. Ids: `core.kernel` is the home of `CarKey`/`VariantId`, legacy keeps `shared.kernel`, bridge converts.

**Why:** "главное не меняется" — the owner wants a fixed, enforced architecture instead of patches.
**How to apply:** follow spec 018 §G and tasks G0/T400–T450; a slice needing a protected change → stop and write
which rule blocks. See [[chat-v2-architecture-shift]], [[structure-over-patches]], [[autonomy-boundary]].
