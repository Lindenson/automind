"""Spec 018 §A: every module and name acquisition imports from outside its package still resolves.

Acquisition is never edited in spec 018, so a chat or shared module it imports keeps its path while its code moves
(a thin re-export of the new home). The imports are read from acquisition's source, function-level ones included,
so a lazy import that would fail only at run time fails here.
"""

from __future__ import annotations

import ast
import importlib
from pathlib import Path

import pytest

import automind.acquisition

ACQUISITION = Path(automind.acquisition.__file__).parent

# The chat-side part of the frozen interface named in spec 018 §A. When acquisition stops importing one of them, the
# re-export may go: the test below says so instead of keeping a dead shim.
FROZEN_CHAT_SIDE = {
    ("automind.chat.domain.identification", "used"),
    ("automind.chat.infrastructure.persistence.repositories", "MarketFactRepo"),
    ("automind.chat.infrastructure.adapters", "LiveLLM"),
    ("automind.observability.metrics", "snapshot"),
    ("automind.observability.loop", "run_if_due"),
}


def _outside_imports() -> set[tuple[str, str]]:
    found: set[tuple[str, str]] = set()
    for path in ACQUISITION.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom) and node.module and _outside(node.module):
                found.update((node.module, alias.name) for alias in node.names)
            elif isinstance(node, ast.Import):
                found.update((alias.name, "") for alias in node.names if _outside(alias.name))
    return found


def _outside(module: str) -> bool:
    return module.startswith("automind.") and not module.startswith("automind.acquisition")


IMPORTS = sorted(_outside_imports())


def test_the_scan_finds_the_frozen_chat_side() -> None:
    missing = FROZEN_CHAT_SIDE - set(IMPORTS)
    assert not missing, f"acquisition no longer imports {sorted(missing)}: drop them from spec 018 §A and the shims"


@pytest.mark.parametrize(("module", "name"), IMPORTS, ids=[f"{m}:{n}" if n else m for m, n in IMPORTS])
def test_an_acquisition_import_resolves(module: str, name: str) -> None:
    imported = importlib.import_module(module)
    if name and not hasattr(imported, name):
        importlib.import_module(f"{module}.{name}")  # `from package import submodule`
