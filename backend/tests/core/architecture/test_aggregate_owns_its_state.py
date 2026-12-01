"""G3: only the aggregate builds or changes its state. Outside `domain/case` nothing copies a domain model with
changes, calls a private method of the case, or builds a version state, a question or an outcome."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from tests.core.architecture.conftest import core_files, parse, rel, under

OWNED = {
    "Unresolved",
    "Proposed",
    "AutoMatched",
    "Confirmed",
    "UnknownModel",
    "VersionsQuestion",
    "VersionChoice",
    "VersionsProposed",
    "NothingToPropose",
    "VersionsConfirmed",
    "VersionsSkipped",
    "CarDropped",
    "NeedsReading",
    "AnswerIgnored",
    "Case",
}
OUTSIDE = [p for p in core_files() if not under(p, "domain/case")]


@pytest.mark.parametrize("path", OUTSIDE, ids=rel)
def test_no_one_else_changes_the_case(path: Path) -> None:
    for node in ast.walk(parse(path)):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            assert node.func.attr != "model_copy", f"line {node.lineno}: model_copy outside the aggregate"
            own = isinstance(node.func.value, ast.Name) and node.func.value.id in ("self", "cls")
            private = node.func.attr.startswith("_") and not node.func.attr.startswith("__")
            assert own or not private, f"line {node.lineno}: private call {node.func.attr} on another object"
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in OWNED, f"line {node.lineno}: {node.func.id}(...) is built by the aggregate"
        if isinstance(node, ast.Assign | ast.AugAssign):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for t in targets:
                assert not isinstance(t, ast.Attribute) or isinstance(t.value, ast.Name) and t.value.id == "self", (
                    f"line {node.lineno}: assignment to an attribute of another object"
                )
