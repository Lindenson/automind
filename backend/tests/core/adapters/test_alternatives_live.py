"""1c, alternatives live (spec 019 §3.5, T403c): the legacy catalogue, both tables and the case together, on every
shape a lookup takes. Against 1b (the same lookups without `siblings`) exactly one thing differs, as intended: a used
car with one version found and the resolver's version are now proposed with alternatives of their generation."""

from __future__ import annotations

import pytest

from automind.chat.application.services.identification.contracts import VariantRow
from automind.chat.domain.case import CaseCar, CaseFile
from automind.core.adapters.memory import InMemoryCases
from automind.core.adapters.zen import ZenDecisionEngine
from automind.core.domain.case import Car, Case, Condition, NothingToPropose, VersionsProposed
from automind.core.features.version_confirmation.dto import ProposeVersionsCmd
from automind.core.features.version_confirmation.usecases import ProposeVersions
from automind.core.kernel import CarKey, CaseId
from tests.core.adapters.test_legacy_catalogue import KEY, Legacy, row

CASE_ID = CaseId("case-1c")


def older(name: str) -> VariantRow:
    """A version of the generation before (QL, 2015–2021)."""
    v = row(name, generation="QL")
    v["generation_years_from"], v["generation_years_to"] = 2015, 2021
    return v


# the model in the catalogue: four versions of the generation of the rows found, one of the generation before
MODEL = (row("a"), row("b"), row("c"), row("r"), older("old"))

# shape → (used, the rows the assessment finds, whether they leave the words ambiguous); no rows: the resolver's "r"
SHAPES: dict[str, tuple[bool, list[VariantRow], bool]] = {
    "new-one": (False, [row("a")], False),
    "new-clear": (False, [row("a"), row("b")], False),
    "new-narrow": (False, [row("a"), row("b"), row("c")], True),
    "used-one": (True, [row("a")], False),
    "used-clear": (True, [row("a"), row("b")], False),
    "used-narrow": (True, [row("a"), row("b")], True),
    "resolver-new": (False, [], False),
    "resolver-used": (True, [], False),
}
INTENDED = {"used-one", "resolver-new", "resolver-used"}


async def shown(shape: str, model: tuple[VariantRow, ...]) -> tuple[str, list[str]]:
    """What proposing came to for the shape: `accepted` or `proposed`, and the alternatives on the card."""
    used, rows, ambiguous = SHAPES[shape]
    condition = "USED" if used else "NEW"
    legacy_car = CaseCar(key=KEY, request_text="kia sportage", make="Kia", model="Sportage", condition=condition)
    legacy = Legacy(rows, ambiguous=ambiguous, case=CaseFile(cars=[legacy_car]), model=model)
    car = Car(key=CarKey(KEY), make="Kia", model="Sportage", condition=Condition.USED if used else Condition.NEW)
    propose = ProposeVersions(InMemoryCases(Case.start(CASE_ID, (car,))), legacy.catalogue(), ZenDecisionEngine())
    outcome = (await propose(ProposeVersionsCmd(case=CASE_ID, cars=(CarKey(KEY),)))).outcome
    if isinstance(outcome, NothingToPropose):
        return "accepted" if outcome.accepted else "nothing", []
    assert isinstance(outcome, VersionsProposed)
    return "proposed", [v.id for v in outcome.choices[0].alternatives]


@pytest.mark.parametrize("shape", SHAPES)
async def test_only_the_intended_shapes_differ_from_1b(shape: str) -> None:
    before, now = await shown(shape, ()), await shown(shape, MODEL)
    assert (before != now) == (shape in INTENDED), (before, now)
    assert now[0] == before[0]  # whether the person is asked stays as it was


async def test_the_alternatives_of_a_single_version_keep_its_generation() -> None:
    assert await shown("used-one", MODEL) == ("proposed", ["id-b", "id-c", "id-r"])
    assert await shown("resolver-used", MODEL) == ("proposed", ["id-a", "id-b", "id-c"])


async def test_a_new_car_with_a_clear_winner_is_still_taken_without_asking() -> None:
    assert await shown("new-clear", MODEL) == ("accepted", [])
