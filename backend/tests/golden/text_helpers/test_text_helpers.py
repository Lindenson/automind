"""Golden cases of today's text helpers (spec 018 T301, ADR-044 §4). They pin what each helper returns now and,
as strict xfails, what it should return for every known defect; F1 replaces the helpers with extractors that must
pass the same files."""

from __future__ import annotations

from functools import cache
from pathlib import Path

import pytest

from automind.chat.dialog import phrases
from automind.chat.domain import understanding
from automind.chat.domain.understanding.ownership import replaces_a_car
from automind.shared.infrastructure.config.loader import load_yaml
from automind.shared.vehicle.makes import MakeRegistry
from tests.golden.cases import Adapter, Case, load, params


@cache
def _makes() -> MakeRegistry:
    return MakeRegistry.from_config(load_yaml("makes.yaml"))


@cache
def _regions() -> dict[str, dict[str, object]]:
    regions: dict[str, dict[str, object]] = load_yaml("regions.yaml")["regions"]
    return regions


def _cars(c: Case) -> object:
    return [list(car) for car in understanding.cars_in_text(c["text"], _makes().match_make)]


def _region(c: Case) -> object:
    found = understanding.region_of(c["text"], _regions())
    return None if found is None else [found[0], found[1]]


def _distance(c: Case) -> object:
    found = understanding.parse_distance(c["text"])
    return None if found is None else list(found)


ADAPTERS: dict[str, Adapter] = {
    "yes_or_no": lambda c: phrases.yes_or_no(c["text"]),
    "go_ahead": lambda c: phrases.go_ahead(c["text"]),
    "choose_for_me": lambda c: phrases.choose_for_me(c["text"]),
    "amounts_in": lambda c: sorted(understanding.amounts_in(c["text"])),
    "parse_distance": _distance,
    "condition_of": lambda c: understanding.condition_of(c["text"]),
    "energy_figures_of": lambda c: [[f.kind, f.value] for f in understanding.energy_figures_of(c["text"])],
    "cars_in_text": _cars,
    "replaces_a_car": lambda c: replaces_a_car(c["text"]),
    "region_of": _region,
    "typed_answer": lambda c: understanding.typed_answer(c["text"]).value,
}


@pytest.mark.parametrize(("adapter", "case"), params(Path(__file__).parent, ADAPTERS))
def test_text_helper(adapter: Adapter, case: Case) -> None:
    assert adapter(case) == case["expect"], case["text"]


def test_typed_answer_never_a_false_yes() -> None:
    """Spec 018 T302 acceptance: on a question that spends money no reply outside the "yes" cases reads as yes."""
    cases = load(Path(__file__).parent / "typed_answer.yaml")
    false_yes = [c["text"] for c in cases if c["expect"] != "yes" and understanding.typed_answer(c["text"]) == "yes"]
    assert false_yes == []
    per_lang = {lang: sum(c.get("lang") == lang for c in cases) for lang in ("ru", "en", "es")}
    assert min(per_lang.values()) >= 18, per_lang
