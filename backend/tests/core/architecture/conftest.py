"""Helpers of the architecture tests: the source tree and its parsed modules."""

from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # backend/: the package root (src/, tests/, core.importlinter)
REPO = ROOT.parent  # the repository root: guard/, tools/, .github/, .claude/
CORE = ROOT / "src" / "automind" / "core"
CORE_TESTS = ROOT / "tests" / "core"


def core_files() -> list[Path]:
    return sorted(CORE.rglob("*.py"))


def rel(path: Path) -> str:
    return path.relative_to(CORE).as_posix()


def parse(path: Path) -> ast.Module:
    return ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def under(path: Path, *parts: str) -> bool:
    return rel(path).startswith(tuple(p.rstrip("/") + "/" for p in parts)) or rel(path) in parts
