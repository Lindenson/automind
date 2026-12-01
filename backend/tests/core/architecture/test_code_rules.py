"""C-rules of the spec over every module of the core: size, suppressions, types, string states."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from tests.core.architecture.conftest import core_files, parse, rel

MAX_LINES = 250
# `Any` is allowed only where code handles types themselves or a library without types (spec C1).
ANY_ALLOWED = {
    "board/base.py",
    "board/node.py",
    "board/pipeline.py",
    "adapters/zen/engine.py",
    "app/graph.py",
    "domain/case/case.py",  # Case._next(**update: Any): the one generic constructor of the aggregate
}
STATE_WORDS = "unresolved|proposed|auto_matched|confirmed|unknown_model"
FILES = core_files()


@pytest.mark.parametrize("path", FILES, ids=rel)
def test_file_is_small(path: Path) -> None:
    assert len(path.read_text().splitlines()) <= MAX_LINES


@pytest.mark.parametrize("path", FILES, ids=rel)
def test_no_formatter_or_type_suppressions(path: Path) -> None:
    text = path.read_text()
    assert "fmt: skip" not in text and "fmt: off" not in text
    assert "type: ignore" not in text
    assert "SkipValidation" not in text


@pytest.mark.parametrize("path", FILES, ids=rel)
def test_every_noqa_names_its_rule_and_reason(path: Path) -> None:
    for line in path.read_text().splitlines():
        if "noqa" in line:
            assert re.search(r"# noqa: [A-Z]+\d+ - \S", line), line


@pytest.mark.parametrize("path", FILES, ids=rel)
def test_any_only_where_allowed(path: Path) -> None:
    if rel(path) in ANY_ALLOWED:
        return
    names = {n.id for n in ast.walk(parse(path)) if isinstance(n, ast.Name)}
    assert "Any" not in names, "Any outside the allowed modules (spec C1)"
    untyped = "dict[str, object]" in path.read_text()
    assert not untyped or rel(path).startswith(("adapters/", "board/")), "untyped dict outside board and adapters"


@pytest.mark.parametrize("path", FILES, ids=rel)
def test_states_are_types_not_strings(path: Path) -> None:
    text = path.read_text()
    assert not re.search(rf"[=!]=\s*[\"'](?:{STATE_WORDS})[\"']", text), "compare with a state type (spec G2)"
