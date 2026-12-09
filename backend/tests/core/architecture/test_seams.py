"""The legacy seams (spec 019 §3.3, C9): the only core nodes that touch the legacy `TurnState` are the seams in
`automind.core.adapters.legacy.seams`, and the fields they touch are exactly the listed ones. A new field is an
architecture change: it is added here, by the owner."""

from __future__ import annotations

from automind.core.adapters.legacy import seams
from automind.core.app.graph import turn_pipeline

SEAM_FIELDS = frozenset({"decision", "request_kind", "user_text"})


def test_the_seams_use_exactly_the_listed_turn_state_fields() -> None:
    assert set(seams.OUTSIDE) == SEAM_FIELDS
    assert dict(turn_pipeline().outside) == dict(seams.OUTSIDE)


def test_only_the_seams_module_reads_or_writes_the_turn_state() -> None:
    pipeline = turn_pipeline()
    for name in pipeline.writers.values():
        bound = pipeline.bound(name)
        if bound.seam:
            assert bound.node.body.__module__ == seams.__name__, f"{name} touches {bound.outside or bound.writes}"
