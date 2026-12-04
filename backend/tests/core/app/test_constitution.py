"""Criterion #1 (spec 019 §1.3, C8) over the code: routes compare only typed outcomes, business modules hold no
thresholds and no words in conditions. Every exception is listed with its reason; a new one is a reviewed change.

Placed here until the owner moves it to the protected `tests/core/architecture/` (spec 019 §7)."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from tests.core.architecture.conftest import CORE, parse

BUSINESS = sorted([*CORE.glob("domain/**/*.py"), *CORE.glob("features/**/*.py"), CORE / "app" / "graph.py"])
ROUTES = sorted(CORE.glob("features/*/routes.py"))

# (module, literal) → why it is not data (C1, §1.2)
NUMBERS: dict[tuple[str, object], str] = {
    ("domain/case/case.py", 3): "MAX_CARS: an invariant of the aggregate (a case compares at most three cars)",
    ("features/common.py", 2): "ATTEMPTS: a technical constant (one retry after a version conflict), §1.2",
}
WORDS_IN_CONDITIONS: dict[str, str] = {
    "domain/case/decisions.py": "the facts model: the plain values the tables read (`lookup`, `lead`), C4",
}


def rel(p: Path) -> str:
    return p.relative_to(CORE).as_posix()


def _compared(tree: ast.AST) -> list[ast.Constant]:
    """Constants that are operands of a comparison (directly or inside a tuple / list / set of operands)."""
    out: list[ast.Constant] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for operand in (node.left, *node.comparators):
                elts = operand.elts if isinstance(operand, ast.Tuple | ast.List | ast.Set) else [operand]
                out += [e for e in elts if isinstance(e, ast.Constant) and e.value is not None]
    return out


@pytest.mark.parametrize("path", BUSINESS, ids=rel)
def test_no_numbers_but_zero_and_one(path: Path) -> None:
    for node in ast.walk(parse(path)):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float) and node.value not in (0, 1):
            assert (rel(path), node.value) in NUMBERS, f"line {node.lineno}: {node.value} is a setting (C1)"


@pytest.mark.parametrize("path", BUSINESS, ids=rel)
def test_no_words_in_conditions(path: Path) -> None:
    if rel(path) in WORDS_IN_CONDITIONS:
        return
    words = [c for c in _compared(parse(path)) if isinstance(c.value, str)]
    assert not words, f"lines {[c.lineno for c in words]}: compare with a type or an enum member (C3)"


@pytest.mark.parametrize("path", ROUTES, ids=rel)
def test_routes_compare_only_types_and_enum_members(path: Path) -> None:
    tree = parse(path)
    assert not _compared(tree), "a route compares literals"
    for node in ast.walk(tree):
        if isinstance(node, ast.Return) and isinstance(node.value, ast.Constant):
            raise AssertionError(f"line {node.lineno}: a route returns a literal, not a member of its enum")


def test_the_exceptions_are_still_needed() -> None:
    numbers = {
        (rel(p), n.value)
        for p in BUSINESS
        for n in ast.walk(parse(p))
        if isinstance(n, ast.Constant) and type(n.value) in (int, float) and n.value not in (0, 1)
    }
    assert set(NUMBERS) <= numbers, f"stale exceptions: {set(NUMBERS) - numbers}"
    for module in WORDS_IN_CONDITIONS:
        assert any(isinstance(c.value, str) for c in _compared(parse(CORE / module))), f"stale: {module}"
