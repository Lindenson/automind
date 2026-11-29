"""Golden cases of a helper (ADR-044 §4): one YAML file per function, `cases:` of
`{<inputs>, expect, tags, lang?, bug?}`.

A case with `bug:` names a known defect: the id of the source's bug register (`B<n>`,
`specs/018-chat-v2/source-spec.md` §19) or of a defect these goldens found (`N<n>`, `README.md`). It runs as a strict
xfail: while the helper returns something else the run is green; once a fix makes it pass, the run fails until the
`bug:` key is removed.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

TAGS = frozenset({"positive", "negative", "boundary", "negation", "number_format", "mixed_language", "service"})
LANGS = frozenset({"ru", "en", "es"})

Case = dict[str, Any]
Adapter = Callable[[Case], object]


def load(path: Path) -> list[Case]:
    """The cases of one golden file, checked for the keys every case must carry."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    cases: list[Case] = data["cases"]
    for i, case in enumerate(cases):
        where = f"{path.name} case {i}"
        if "expect" not in case:
            raise ValueError(f"{where}: no expect")
        if not set(case.get("tags") or ()) <= TAGS or not case.get("tags"):
            raise ValueError(f"{where}: tags must be a non-empty subset of {sorted(TAGS)}")
        if "lang" in case and case["lang"] not in LANGS:
            raise ValueError(f"{where}: lang {case['lang']!r}")
    return cases


def params(folder: Path, adapters: dict[str, Adapter]) -> list[Any]:
    """One pytest param per case of every `<name>.yaml` in `folder` whose name has an adapter; a case with `bug:` is
    a strict xfail that only an assertion satisfies (an error in the helper or the adapter still fails the run)."""
    files = {p.stem: p for p in sorted(folder.glob("*.yaml"))}
    if set(files) != set(adapters):
        raise ValueError(f"golden files {sorted(files)} and adapters {sorted(adapters)} differ")
    out = []
    for name, path in files.items():
        for i, case in enumerate(load(path)):
            bug = case.get("bug")
            marks = [pytest.mark.xfail(strict=True, raises=AssertionError, reason=str(bug))] if bug else []
            out.append(pytest.param(adapters[name], case, id=f"{name}-{i}-{case.get('lang', '')}", marks=marks))
    return out
