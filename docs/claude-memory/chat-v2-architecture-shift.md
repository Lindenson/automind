---
name: chat-v2-architecture-shift
description: owner 2026-11-29 — spec 018 Chat v2 replaces patching; everything but acquisition is rebuilt; CEL; delete as moved
metadata:
  type: project
---

On 2026-11-29 the owner called the incremental fixes (013 S4b etc.) "костыли на костылях" and asked for an
architecture shift. His plan (by @Miguel) is now spec 018 (`specs/018-chat-v2/`): deterministic decision core, LLM only
returns candidates, rules in YAML with CEL expressions, facts with provenance, Decision Trace + Snapshot, turn
automaton, report from admissible claims, interval scoring, information value. Phases F0 → F1 → F2 → F4a → F3 → F4b → F5.
Specs 013 (S4c on), 014 C3/C4, 015 PL4/PL5, 016 N2–N5, 017 are frozen; 018 spec §E maps their open items.

**Why:** the owner's first reading of "только чат" was misunderstood: it means **do not touch `acquisition/**`**;
everything else (chat, shared, delivery, web client, migrations) is in scope.

**How to apply:** never edit `acquisition/**`; modules acquisition imports (chat.domain.identification.used,
MarketFactRepo, LiveLLM, observability.metrics/loop, shared.*) stay as re-exports. Strangler: build beside, then
delete the replaced code before a phase counts as done. Still one PR per step, gate, redeploy, live replay first
([[show-live-result-first]], [[preprod-follows-main]], [[states-not-words]], [[refactoring-typed-api-bar]]).
