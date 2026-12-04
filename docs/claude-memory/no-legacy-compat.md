---
name: no-legacy-compat
description: "owner 2026-12-04 — stand only, old chats/requests need not survive: no shadow, no per-slice flag, slices go live at once; guardrails = one module; alternatives always for used cars"
metadata:
  node_type: memory
  type: project
  originSessionId: c2331c24-7c55-464e-b8f6-457d02664648
  modified: 2026-12-04T07:10:34.350Z
---

Owner 2026-12-04 (architecture discussion before T403):
- "о миграции из легаси не бойся. у нас стенд" — only the pre-prod stand exists; old chats, requests and
  checkpoints need not be kept. So: **no shadow mode, no per-chat slice flag, no 14-day period** (supersedes the
  flag part of [[zen-replaces-cel]], spec 018 §G5.4, ADR-048). A slice goes live in its PR and deletes its legacy
  code in the same PR (SPEC.md §9 as written).
- Graph: **one graph**, built modularly — each feature contributes its piece; "подграф" meant modular code, not
  a separate paused subgraph.
- **Guardrails: one module** with a clear API and typed contracts, reachable from the places that need it (input
  junk/off-topic/injection, prompt context budget, output checks). Planned after S0 is live, before S1.
- Catalogue search: owner finds it dumb; wants typo/vague-wish tolerant search (fuzzy/vectors) before going to
  the web; agreed with the search pyramid (trigram for naming, vectors for wishes, ZEN decides when to go web,
  web = Serper → Gemini reader, grounding only as eval baseline).
- Order agreed: modular graph + S0 live → guardrails → search pyramid; decisions in ZEN.
- **Alternatives are needed** for a used car even with a clear winner (open question of #204 answered).

**Why:** speed — the stand has no users to protect; the owner wants structure, not migration machinery.
**How to apply:** do not build flags/shadow/compat bridges for old data; reset stand data if a schema changes.
Protected texts (AGENTS.md §4.6 flag wording) stay until the owner's PR — mention, do not edit.

Update 2026-12-04 (two review rounds of the 019 draft, v3 on ~/Desktop): step 1 split into 1a (graph fragments, no
behaviour change) → 1b (S0 live, ladder via Case, revalidation's gearbox/drive/trim into CarIdentity) → 1c
(alternatives: fact `lead`, `Found.siblings`, table `version_alternatives` — owner's PR). Search acceptance
thresholds proposed from a rapidfuzz baseline. No icontract (C9: one mechanism per layer; Case validators +
hypothesis already cover invariants).

2026-12-04 final: owner accepted spec 019 v4 ("да согласен. делай все. в новой сессии"): D23 = variant (b)
(off-sale regression accepted until S1, metric `automind_core_offsale_kept_total`; threshold not given yet — ask),
Q3 numbers confirmed (3 used, 5 narrow winner, 3 resolver). Next session: move the Desktop draft into
`specs/019-flexibility/spec.md`, do section 6 doc changes, prepare owner patches (board/fragment.py first).

2026-12-04 (session after #211): D23 threshold given — **5 % of new cars** (confirmed/taken versions of new cars
whose generation the catalogue counts as off sale) per week; above it → fact `on_sale` + `version_decision` row,
owner's PR. T403b split into two PRs: 1b-i (versions fragment live, seams, card render, legacy S0 + SHADOW deleted)
and 1b-ii (ladder → CarIdentity, gearbox/drive/trim D21, revalidation re-check deleted, metric D23).
2026-12-04: second pass of a fragment in one turn → owner chose "a fragment's sections live one pass" (reset at its
entry node, in protected assembly + langgraph adapter). Patch `~/Desktop/owner-019-passes.patch` + README prepared
(applies on main be8fa08 and on 1a); 1b-i waits for it to be merged.
2026-12-04 correction: the 1b-i/1b-ii split was wrong — 13 legacy places write a car's version (ladder, assess
auto_resolve, revalidation, understood yes/no, intake card chips, pick, confirm nodes); LIVE fails on any of them.
Owner chose: PR 1b-0 = funnel (all writes through one legacy module with named intents + AST test, no behaviour
change) + cut-over plan for review; then PR 1b = every intent → Case method / CarIdentity fact, versions live,
SHADOW and funnel deleted.
