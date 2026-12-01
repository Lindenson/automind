"""automind core: the target frame of automind.chat (see docs/architecture/SPEC.md).

Packages, inner to outer: `kernel` (ids, errors) → `domain.case` (the one aggregate) → `ports` (what use cases need
from the outside) → `features.*` (use cases, node adapters, views, rule tables of one feature) → `board` (the turn
pipeline) → `adapters` (ZEN, storage, catalogue). The direction is checked by import-linter (`.importlinter`).
"""
