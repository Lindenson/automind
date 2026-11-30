---
name: autonomy-boundary
description: "Owner's rule on what AutoMind may change by itself — revised 2026-11-05 (spec 011): agents change declarative data behind automatic gates; code stays human"
metadata:
  node_type: memory
  type: project
  originSessionId: b4a7b159-6281-464f-aa13-15d56ac79f7a
  modified: 2026-11-05T14:23:35.617Z
---

Revised 2026-11-05 evening (owner accepted an external review; spec 011 "Acquisition engine", constitution 1.3.0):
- Agents of the acquisition engine MAY change **declarative data** by themselves: parser specs (labels, selectors, JSON-LD paths), relevance keywords, sense/plausibility thresholds, extract_* prompt versions, model per extractor role, source registry status/order — **only through automatic gates** (offline replay on stored page snapshots + gold values → shadow → accept → watch → auto-rollback), one change per object at a time, every change journalled and revertible.
- **Never by agents**: code (no LLM-written executable code), deny-list/classifieds, robots/ToS prohibitions, budgets. Code fixes stay tickets for Claude Code (insight queue).
- `registry.autonomy` stays off until a baseline and user-independent accuracy signals (gold values, agreement) exist.
- Owner said "no threshold" for the stale-version question: a new car whose versions list is not found is always asked once (catalog_stale_years: 0).

Earlier (spec 010, superseded on this point): logic/parsers only diagnosed, never changed.

**Why:** the owner's real goal is a self-improving acquisition engine separate from the chat; spec 010 only observed. **How to apply:** build measurability first (snapshots, versions, gold, replay), then separation (acquire() API, worker), then honest reputation, parser versions/drift, agents with gates. Do not keep growing application/research.py with incident fixes.
