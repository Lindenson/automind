"""The one writer of a legacy car's version (spec 019 step 1b-0): every decision about a car's version goes through a
named intent of `version_writes`; no other module assigns `resolution` or `variant_id`. The same check keeps the
ladder's find (`LadderMemo.found`, plan-1b 3g) to its one writer, `settle.remember`."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from automind.chat.domain.case import CaseCar, version_writes

SRC = Path(__file__).resolve().parents[5] / "src" / "automind"
FIELDS = frozenset({"resolution", "variant_id"})
WRITERS = frozenset(
    {
        SRC / "chat" / "domain" / "case" / "version_writes.py",  # the intents
        SRC / "chat" / "domain" / "case" / "core_projection.py",  # the bridge's projection of the core case
    }
)
LADDER_FIELDS = frozenset({"found"})
LADDER_WRITER = SRC / "chat" / "application" / "services" / "identification" / "stages" / "settle.py"


def _targets(node: ast.AST) -> list[ast.expr]:
    match node:
        case ast.Assign(targets=targets):
            return [t for raw in targets for t in _flat(raw)]
        case ast.AugAssign(target=target) | ast.AnnAssign(target=target):
            return _flat(target)
    return []


def _flat(target: ast.expr) -> list[ast.expr]:
    if isinstance(target, ast.Tuple | ast.List):
        return [t for e in target.elts for t in _flat(e)]
    return [target]


def _named(value: ast.expr | None, fields: frozenset[str]) -> str | None:
    """The field a string constant names, None for anything else."""
    return value.value if isinstance(value, ast.Constant) and value.value in fields else None


def _assigned(node: ast.AST, fields: frozenset[str]) -> list[str]:
    """`x.resolution = …` (also in a tuple) and `x["resolution"] = …` (a dict, `__dict__`)."""
    out = []
    for t in _targets(node):
        if isinstance(t, ast.Attribute) and t.attr in fields:
            out.append(f".{t.attr} =")
        if isinstance(t, ast.Subscript) and (field := _named(t.slice, fields)):
            out.append(f"[{field!r}] =")
    return out


def _called(node: ast.AST, fields: frozenset[str], models: frozenset[str]) -> list[str]:
    """`setattr(x, "resolution", …)`, `CaseCar(resolution=…)`, `replace(x, resolution=…)`,
    `x.model_copy(update={"resolution": …})`."""
    if not isinstance(node, ast.Call):
        return []
    name = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
    out = []
    if name in ("setattr", "__setattr__") and len(node.args) > 1 and (field := _named(node.args[1], fields)):
        out.append(f"{name} {field}")
    if name in ("replace", *models):
        out += [f"{name}({k.arg}=…)" for k in node.keywords if k.arg in fields]
    if name == "model_copy":
        for k in node.keywords:
            if k.arg == "update" and isinstance(k.value, ast.Dict):
                out += [f"model_copy({field!r})" for key in k.value.keys if (field := _named(key, fields))]
    return out


def _writes(
    path: Path, root: Path = SRC, fields: frozenset[str] = FIELDS, models: frozenset[str] = frozenset({"CaseCar"})
) -> list[str]:
    where = path.relative_to(root)
    return [
        f"{where}:{node.lineno} {w}"
        for node in ast.walk(ast.parse(path.read_text(), str(path)))
        for w in (*_assigned(node, fields), *_called(node, fields, models))
    ]


def test_only_the_intents_write_a_cars_version() -> None:
    sources = sorted(p for p in SRC.rglob("*.py") if p not in WRITERS)
    assert sources, SRC
    offenders = [w for p in sources for w in _writes(p)]
    assert offenders == [], "use an intent of chat.domain.case.version_writes:\n" + "\n".join(offenders)


def test_only_the_ladder_remembers_what_it_found() -> None:
    sources = sorted(p for p in SRC.rglob("*.py") if p != LADDER_WRITER)
    offenders = [w for p in sources for w in _writes(p, fields=LADDER_FIELDS, models=frozenset({"LadderMemo"}))]
    assert offenders == [], "use identification.stages.settle.remember:\n" + "\n".join(offenders)


def test_the_check_sees_every_way_of_writing_a_field(tmp_path: Path) -> None:
    probe = tmp_path / "probe.py"
    probe.write_text(
        "car.variant_id, car.label = 'v', 'x'\n"
        "setattr(car, 'resolution', 'PROPOSED')\n"
        "car.__dict__['resolution'] = 'PROPOSED'\n"
        "CaseCar(key='c', resolution='PROPOSED')\n"
        "replace(car, variant_id='v')\n"
        "car.model_copy(update={'variant_id': 'v', 'year': 2020})\n"
        "job = Job(variant_id='v')  # another model's field of the same name: not a car\n"
    )
    assert len(_writes(probe, tmp_path)) == 6


def test_the_ladder_check_sees_its_field(tmp_path: Path) -> None:
    probe = tmp_path / "probe.py"
    probe.write_text("memo.found = f\nLadderMemo(found=f)\nmemo.model_copy(update={'found': f})\nx.found_it = 1\n")
    assert len(_writes(probe, tmp_path, LADDER_FIELDS, frozenset({"LadderMemo"}))) == 3


def car(**kw: object) -> CaseCar:
    return CaseCar.model_validate({"key": "car1", "request_text": "Kia Ceed", "make": "Kia", "model": "Ceed", **kw})


def test_a_found_version_is_proposed_unless_the_person_said_choose_for_me() -> None:
    c = car()
    version_writes.propose_found(c, "v1", "Ceed 1.5")
    assert (c.resolution, c.variant_id, c.label) == ("PROPOSED", "v1", "Ceed 1.5")
    chosen = car(chosen_for_me=True)
    version_writes.propose_found(chosen, "v1", "Ceed 1.5")
    assert chosen.resolution == "CONFIRMED"


@pytest.mark.parametrize(
    ("resolution", "variant", "after"),
    [
        ("PROPOSED", "v1", "CONFIRMED"),
        ("AUTO_OK", "v1", "CONFIRMED"),
        ("UNRESOLVED", "v1", "CONFIRMED"),
        ("UNKNOWN_MODEL", "v1", "UNKNOWN_MODEL"),
        ("PROPOSED", None, "PROPOSED"),
    ],
)
def test_the_intake_cards_yes_confirms_a_car_with_a_version(resolution: str, variant: str | None, after: str) -> None:
    c = car(resolution=resolution, variant_id=variant)
    version_writes.confirm_card(c)
    assert c.resolution == after


def test_only_a_proposed_version_is_confirmed_by_the_versions_card() -> None:
    proposed, taken = car(resolution="PROPOSED", variant_id="v1"), car(resolution="AUTO_OK", variant_id="v1")
    assert version_writes.confirm_proposed(proposed) and proposed.resolution == "CONFIRMED"
    assert not version_writes.confirm_proposed(taken) and taken.resolution == "AUTO_OK"


def test_drop_keeps_the_models_offered_and_forget_clears_them() -> None:
    c = car()
    version_writes.unknown_model(c, ["Kia Cee'd", "Kia XCeed"])
    assert c.resolution == "UNKNOWN_MODEL" and len(c.alternatives) == 2
    version_writes.drop(c)
    assert (c.resolution, c.variant_id, c.label, len(c.alternatives)) == ("UNRESOLVED", None, None, 2)
    version_writes.forget(c)
    assert c.alternatives == []
