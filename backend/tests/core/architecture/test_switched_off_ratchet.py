"""P5 outside the core: a ratchet. The rest of the suite may keep the skips and xfails it has today (known bugs
as strict xfail, ADR-044; tests that need the local DB or a tool), but never gains one.

`guard/core/switched_off.json` holds, per file, how many there are; a file may only go down. Counted: pytest
skip/skipif/xfail marks and calls (.py) and the `bug:` / `known_bug:` keys of the golden YAML (each becomes an
xfail). The baseline is protected: lowering it is the owner's, in an architecture-change PR; a count below the
baseline passes."""

from __future__ import annotations

import json
import re
from pathlib import Path

from tests.core.architecture.conftest import CORE_TESTS, REPO, ROOT
from tests.core.architecture.test_no_weakened_tests import SWITCHES

BASELINE = REPO / "guard" / "core" / "switched_off.json"
BUG_KEY = re.compile(r"\b(?:known_)?bug:\s*\S")


def _count(path: Path) -> int:
    pattern = SWITCHES if path.suffix == ".py" else BUG_KEY
    return sum(1 for line in path.read_text(encoding="utf-8").splitlines() if pattern.search(line))


def switched_off() -> dict[str, int]:
    """Per file of the suite outside tests/core: its skips and xfails (files with none are left out)."""
    tests = ROOT / "tests"
    files = (p for p in tests.rglob("*") if p.suffix in (".py", ".yaml") and p.is_file())
    counts = {p.relative_to(ROOT).as_posix(): _count(p) for p in files if not p.is_relative_to(CORE_TESTS)}
    return {path: n for path, n in sorted(counts.items()) if n}


def test_no_new_skip_or_xfail_outside_the_core() -> None:
    baseline: dict[str, int] = json.loads(BASELINE.read_text(encoding="utf-8"))
    grown = {path: (baseline.get(path, 0), n) for path, n in switched_off().items() if n > baseline.get(path, 0)}
    assert not grown, f"skip/xfail added (file: (baseline, now)): {grown}"
