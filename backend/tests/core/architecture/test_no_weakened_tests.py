"""P5: the core's tests are not switched off. No skip, xfail or skipif anywhere under tests/core (characterization
included), protected or not. The rest of the suite is held by the ratchet of test_switched_off_ratchet.py."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tests.core.architecture.conftest import CORE_TESTS, ROOT

TESTS = sorted(p for p in CORE_TESTS.rglob("*.py") if p.name != Path(__file__).name)
SWITCHES = re.compile(r"pytest\.mark\.(skip|skipif|xfail)\b|pytest\.(skip|xfail)\(|unittest\.skip")


@pytest.mark.parametrize("path", TESTS, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_no_test_is_switched_off(path: Path) -> None:
    hits = [n for n, line in enumerate(path.read_text().splitlines(), 1) if SWITCHES.search(line)]
    assert not hits, f"lines {hits}: a test is switched off"
