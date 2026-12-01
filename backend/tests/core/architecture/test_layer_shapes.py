"""Shapes the spec requires: a pure domain (G5), thin nodes (B5), one-method use cases (U2), complete features (F1),
every decision-table row tested and explained (R4)."""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from tests.core.architecture.conftest import CORE, CORE_TESTS, core_files, parse, rel, under

FEATURES = sorted(p for p in (CORE / "features").iterdir() if p.is_dir() and not p.name.startswith("_"))
FEATURE_FILES = (
    "__init__.py",
    "dto.py",
    "usecases.py",
    "answers.py",
    "view.py",
    "nodes.py",
    "routes.py",
    "rules/__init__.py",
)
IMPURE = {"asyncio", "random", "uuid", "time", "datetime", "os", "pathlib", "logging"}


@pytest.mark.parametrize("path", [p for p in core_files() if under(p, "domain", "kernel")], ids=rel)
def test_domain_is_pure(path: Path) -> None:
    for node in ast.walk(parse(path)):
        assert not isinstance(node, ast.AsyncFunctionDef | ast.Await), f"line {node.lineno}: async in the domain"
        if isinstance(node, ast.Import | ast.ImportFrom):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
            assert not {n.split(".")[0] for n in names} & IMPURE, f"line {node.lineno}: {names}"


@pytest.mark.parametrize("feature", FEATURES, ids=lambda p: p.name)
def test_feature_has_the_reference_shape(feature: Path) -> None:
    missing = [f for f in FEATURE_FILES if not (feature / f).exists()]
    assert not missing, f"{feature.name} lacks {missing} (copy the shape of version_confirmation)"


def _node_functions(feature: Path) -> list[ast.AsyncFunctionDef]:
    tree = parse(feature / "nodes.py")
    return [
        f
        for f in tree.body
        if isinstance(f, ast.AsyncFunctionDef)
        and any(isinstance(d, ast.Call) and getattr(d.func, "id", "") == "node" for d in f.decorator_list)
    ]


@pytest.mark.parametrize("feature", FEATURES, ids=lambda p: p.name)
def test_nodes_are_thin_adapters(feature: Path) -> None:
    for fn in _node_functions(feature):
        doc = ast.get_docstring(fn) or ""
        assert doc.startswith("Called:") and "Next:" in doc, f"{fn.name}: docstring 'Called: ... Next: ...'"
        body = fn.body[1:]
        assert len(body) <= 3, f"{fn.name}: {len(body)} statements, a node has at most 3"
        for node in ast.walk(ast.Module(body=body, type_ignores=[])):
            assert not isinstance(node, ast.If | ast.For | ast.While | ast.Match | ast.Try | ast.With), (
                f"{fn.name}: line {node.lineno}: logic in a node"
            )


@pytest.mark.parametrize("feature", FEATURES, ids=lambda p: p.name)
def test_use_cases_have_one_public_method(feature: Path) -> None:
    for cls in [c for c in parse(feature / "usecases.py").body if isinstance(c, ast.ClassDef)]:
        public = [
            f.name
            for f in cls.body
            if isinstance(f, ast.FunctionDef | ast.AsyncFunctionDef) and not f.name.startswith("_")
        ]
        assert public == [], f"{cls.name}: public methods {public}; a use case is called, nothing else"
        assert any(getattr(f, "name", "") == "__call__" for f in cls.body), f"{cls.name}: no __call__"
        for f in cls.body:
            if isinstance(f, ast.FunctionDef | ast.AsyncFunctionDef):
                assert (f.end_lineno or 0) - f.lineno <= 12, f"{cls.name}.{f.name}: longer than 12 lines"


@pytest.mark.parametrize("table", sorted((CORE / "features").rglob("rules/*.json")), ids=lambda p: p.stem)
def test_every_table_row_is_named_explained_and_tested(table: Path) -> None:
    jdm = json.loads(table.read_text())
    rows = [r for n in jdm["nodes"] if n["type"] == "decisionTableNode" for r in n["content"]["rules"]]
    for r in rows:
        assert r.get("_id") and r.get("_description"), f"row without id or description: {r}"
    tests = "\n".join(p.read_text() for p in (CORE_TESTS / "rules").glob("test_*.py"))
    for r in rows:
        assert f'"{r["_id"]}"' in tests, f"row {r['_id']!r} of {table.name} has no golden test"
