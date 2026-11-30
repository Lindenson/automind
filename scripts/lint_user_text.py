#!/usr/bin/env python3
"""User-text linter (spec 018 T314, source UX5, B18): no written text in `status()` and `notice()`.

A progress line and a notice are shown to the person, so their text is a message of `locales/<lang>.yaml` said in the
conversation language (`messages.say(key, lang, …)`), never a literal: `c.status("done", "Done")` and
`notice(f"{car}: please tell me the year")` are findings. A text argument is a finding when it is, or is built from,
a string constant with a letter in it: a constant, an f-string, a concatenation, `"…".format(…)` or `"…" % …`, a
conditional of them. A variable, a call or a constant without letters ("", "—") is not.

The text argument: the second of `status(stage, text, …)`, the first of `notice(text, level, …)`, or `text=`. A
`status` call with fewer than two arguments is another function (a service's status by name) and is skipped.

Usage (from backend/): uv run python ../scripts/lint_user_text.py   — exits 1 and lists the findings when any.
Linted: every module under `src/automind` except `acquisition` (it has no chat text; spec 018 never edits it).
"""

from __future__ import annotations

import ast
import sys
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "backend" / "src" / "automind"
SKIPPED = ("acquisition",)
TEXT_POSITION = {"status": 1, "notice": 0}


def findings(source: str, path: str = "<string>") -> list[str]:
    """`path:line: …` for every status()/notice() call of `source` whose text is written in the code."""
    return [f"{path}:{call.lineno}: {name}() text is written in the code; say a locales message instead"
            for call, name in _calls(ast.parse(source))
            if (text := _text_argument(call, name)) is not None and _written(text)]  # fmt: skip


def _calls(tree: ast.AST) -> Iterator[tuple[ast.Call, str]]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else func.id if isinstance(func, ast.Name) else None
            if name in TEXT_POSITION:
                yield node, name


def _text_argument(call: ast.Call, name: str) -> ast.expr | None:
    keyword = next((k.value for k in call.keywords if k.arg == "text"), None)
    if keyword is not None:
        return keyword
    position = TEXT_POSITION[name]
    if name == "status" and len(call.args) < 2:
        return None
    return call.args[position] if len(call.args) > position else None


def _written(node: ast.expr) -> bool:
    """Whether `node` is, or is built from, a string constant with a letter."""
    if isinstance(node, ast.Constant):
        return isinstance(node.value, str) and any(ch.isalpha() for ch in node.value)
    if isinstance(node, ast.JoinedStr):
        return any(_written(part) for part in node.values if isinstance(part, ast.Constant))
    if isinstance(node, ast.BinOp):
        return _written(node.left) or _written(node.right)
    if isinstance(node, ast.IfExp):
        return _written(node.body) or _written(node.orelse)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):  # "…".format(…), "…".join(…)
        return _written(node.func.value)
    return False


def main() -> int:
    out: list[str] = []
    for path in sorted(ROOT.rglob("*.py")):
        relative = path.relative_to(ROOT)
        if relative.parts[0] in SKIPPED:
            continue
        out += findings(path.read_text(encoding="utf-8"), f"src/automind/{relative}")
    for line in out:
        print(line)
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
