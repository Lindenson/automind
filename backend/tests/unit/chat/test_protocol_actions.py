"""Every action a turn may end with is one the web client accepts: `frontend/src/lib/protocol.ts` drops an
`assistant_message` whose action its `ActionSchema` does not list (spec 013 T041 added ANSWER_AND_REASK and STOP)."""

from __future__ import annotations

import re
from pathlib import Path
from typing import get_args

from automind.chat.domain.decision import ActionKind

PROTOCOL = Path(__file__).resolve().parents[4] / "frontend" / "src" / "lib" / "protocol.ts"


def test_the_client_accepts_every_action_kind() -> None:
    block = re.search(r"export const ActionSchema = z\.enum\(\[(.*?)\]\)", PROTOCOL.read_text(encoding="utf-8"), re.S)
    assert block is not None
    assert set(get_args(ActionKind)) <= set(re.findall(r'"([A-Z_]+)"', block.group(1)))
