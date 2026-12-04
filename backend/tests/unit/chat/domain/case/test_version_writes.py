"""The one writer of a legacy car's version (spec 019 step 1b-0): every decision about a car's version goes through a
named intent of `version_writes`; no other module assigns `resolution` or `variant_id`."""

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


def _targets(node: ast.AST) -> list[ast.expr]:
    match node:
        case ast.Assign(targets=targets):
            return list(targets)
        case ast.AugAssign(target=target) | ast.AnnAssign(target=target):
            return [target]
    return []


def _flat(target: ast.expr) -> list[ast.expr]:
    if isinstance(target, ast.Tuple | ast.List):
        return [t for e in target.elts for t in _flat(e)]
    return [target]


def _writes(path: Path, root: Path = SRC) -> list[str]:
    found = []
    for node in ast.walk(ast.parse(path.read_text(), str(path))):
        for target in (t for raw in _targets(node) for t in _flat(raw)):
            if isinstance(target, ast.Attribute) and target.attr in FIELDS:
                found.append(f"{path.relative_to(root)}:{node.lineno} .{target.attr} =")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "setattr":
            name = node.args[1] if len(node.args) > 1 else None
            if isinstance(name, ast.Constant) and name.value in FIELDS:
                found.append(f"{path.relative_to(root)}:{node.lineno} setattr {name.value}")
    return found


def test_only_the_intents_write_a_cars_version() -> None:
    sources = sorted(p for p in SRC.rglob("*.py") if p not in WRITERS)
    assert sources, SRC
    offenders = [w for p in sources for w in _writes(p)]
    assert offenders == [], "use an intent of chat.domain.case.version_writes:\n" + "\n".join(offenders)


def test_the_check_sees_a_tuple_assignment(tmp_path: Path) -> None:
    probe = tmp_path / "probe.py"
    probe.write_text("car.variant_id, car.label = 'v', 'x'\nsetattr(car, 'resolution', 'PROPOSED')\n")
    assert len(_writes(probe, tmp_path)) == 2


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
