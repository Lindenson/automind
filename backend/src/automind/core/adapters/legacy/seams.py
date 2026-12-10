"""The seams between the legacy graph and the board (spec 019 §3.3): STEP nodes of ordinary fragments that read the
legacy `TurnState` fields listed in `OUTSIDE` and write a board section (legacy → board), or read board sections and
write one of those fields (board → legacy). The enumerated exception to "no dictionaries in core nodes" (C9):
`tests/core/architecture/test_seams.py` pins the fields and that only this module's nodes touch them. A seam is
deleted with the legacy node it serves."""

from __future__ import annotations

from collections.abc import Mapping

from automind.chat.dialog.state import DecisionState
from automind.chat.domain.decision import RequestKind

OUTSIDE: Mapping[str, object] = {
    "decision": DecisionState,  # read: the legacy policy's action, → board `action`
    "request_kind": RequestKind | None,  # read: the interpreter's name of a typed answer, → board `versions_typed`
    "user_text": str,  # written: typed words on the versions card, read again by the legacy `interpret`
}
