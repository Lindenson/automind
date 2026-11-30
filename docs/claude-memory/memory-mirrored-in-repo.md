---
name: memory-mirrored-in-repo
description: "2026-11-30 owner: at the end of a work day everything goes to GitHub, the memory too — mirror it to docs/claude-memory/"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 2a80a1a4-ded0-462d-9090-2064634cd74a
  modified: 2026-11-30T10:46:20.414Z
---

Owner 2026-11-30: "нужно все включая твою память отправить в github чтобы не потерять ничего". At the end of a
session: every branch merged and pushed, the handoff (`docs/next-session.md`) updated, and this memory directory
copied to `docs/claude-memory/` (same files, `MEMORY.md` index included) and pushed with the handoff PR.

**Why:** the memory lives only in `~/.claude/projects/…/memory/` on one machine; losing it loses the owner's rules.
**How to apply:** before ending a session, `cp ~/.claude/projects/-home-wolper-IdeaProjects-automind/memory/*.md
docs/claude-memory/` and commit; to restore on a new machine, copy back. Related: [[preprod-follows-main]].
