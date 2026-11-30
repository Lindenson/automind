---
name: refactoring-typed-api-bar
description: "Spec 012 — owner named usecases/challenge.py the antipattern: no Any in public API, DB only via ports, named errors, ≤40-line public callables, contract docstrings; my own services must meet it too"
metadata:
  type: feedback
---

On 2026-11-07 the owner called `chat/application/usecases/challenge.py` "антипример 1" and asked to harden the refactoring
requirements and control from it: no proper typing (`Any` or nothing exactly where it matters), no handling of DB
errors, DB used directly instead of through a port, a very long public method, bad documentation.

**Why:** he reads the code as a Java developer; a public signature that does not say what goes in/out, or a use case
that touches the DB with no stated failure behaviour, is unreadable and unsafe to him. My S7–S9b services also had
`dict[str, Any]` results, `type: ignore` hacks and missing docstrings — the bar applies to my own new code first.

**How to apply:** every PR follows `specs/012-refactoring/checklists/pr-self-check.md` (copied into the PR body,
answered honestly) and contracts/code-shape.md "Public API of a layer"; the ratchet `scripts/structure_api.py` rules
(any, untyped, doc, public, ignore, lazy, exempt) must not grow, and each touched package's entries must shrink;
finished packages join `mypy --strict`. Report a "no" openly instead of hiding it. Related: [[refactoring-clarity-criterion]].
