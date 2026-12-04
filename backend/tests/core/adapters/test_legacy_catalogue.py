"""`LegacyCatalogue`, the real `VersionCatalogue` (spec 018 T402): the catalogue rows of the legacy assessment, else
the resolver; the person's rejections left out on every aspect, one test per aspect; every version rejected is
`AllRejected` and the resolver is not asked then."""

from __future__ import annotations

from types import SimpleNamespace
from typing import cast

import pytest

from automind.chat.application.ports import Ports
from automind.chat.application.services.identification import assessment, catalogue, resolver
from automind.chat.application.services.identification.contracts import (
    Assessment,
    GenerationMismatch,
    UnknownModel,
    VariantRow,
)
from automind.chat.domain.case import CaseCar, CaseFile
from automind.chat.domain.decision import CarState
from automind.core.adapters.legacy import LegacyCatalogue, legacy_catalogue
from automind.core.domain.case import (
    AllRejected,
    Aspect,
    Car,
    Found,
    Lead,
    Lookup,
    NotFound,
    Rejected,
    Source,
    WrongGeneration,
)
from automind.core.kernel import CarKey

KEY = "car#1"
CASE = CaseFile(cars=[CaseCar(key=KEY, request_text="kia sportage 2021", make="Kia", model="Sportage", year=2021)])


def row(name: str, **facts: str) -> VariantRow:
    """A catalogue row as `catalogue.variant_dict` makes it; `facts` set its model, generation, trim, gearbox, drive."""
    return VariantRow(
        id=f"id-{name}",
        label=f"Kia Sportage {name}",
        make="Kia",
        model=facts.get("model", "Sportage"),
        generation=facts.get("generation", "NQ5"),
        generation_years_from=2021,
        generation_years_to=None,
        variant_name=name,
        powertrain="ICE",
        trim=facts.get("trim"),
        trim_level=None,
        price_eur=None,
        transmission=facts.get("transmission"),
        drive=facts.get("drive"),
        engine_cc=None,
        power_kw=None,
        body_class=None,
        fuel=None,
    )


class Legacy:
    """The legacy services of one lookup: the assessment's rows; the resolver names version "r" or raises `resolved`."""

    def __init__(self, rows: list[VariantRow], *, ambiguous: bool = True, resolved: Exception | None = None) -> None:
        self.rows, self.ambiguous, self.resolved = rows, ambiguous, resolved
        self.cars: list[CaseCar] = []
        self.resolver_asked = False

    async def assess(self, car: CaseCar) -> Assessment:
        self.cars.append(car)
        state = CarState(identity_known=True, in_catalog=bool(self.rows), ambiguous=self.ambiguous)
        return Assessment(state=state, candidates=self.rows)

    async def resolve(self, car: CaseCar) -> VariantRow:
        self.resolver_asked = True
        if self.resolved is not None:
            raise self.resolved
        return row("r")

    async def lookup(self, *rejected: Rejected) -> Lookup:
        car = Car(key=CarKey(KEY), make="Kia", model="Sportage", rejected=rejected)
        return await LegacyCatalogue(CASE, self.assess, self.resolve).lookup(car)


def ids(lookup: Lookup) -> list[str]:
    assert isinstance(lookup, Found), lookup
    return [v.id for v in lookup.variants]


# one rejected row and one kept row per aspect: (aspect, the value rejected, facts of the rejected row)
EVERY_ASPECT = [
    (Aspect.MODEL, "sportage", {}),
    (Aspect.GENERATION, "nq5", {}),
    (Aspect.VERSION, "kia sportage a", {}),
    (Aspect.TRIM, "gt line", {"trim": "GT-Line"}),
    (Aspect.ENGINE, "a", {}),
    (Aspect.GEARBOX, "manual", {"transmission": "manual"}),
    (Aspect.DRIVE, "awd", {"drive": "AWD"}),
]
KEPT = row("b", model="Sportage Hybrid", generation="QL", trim="Drive", transmission="automatic", drive="FWD")


@pytest.mark.parametrize(("aspect", "value", "facts"), EVERY_ASPECT, ids=[a for a, _, _ in EVERY_ASPECT])
async def test_a_rejection_is_excluded_on_every_aspect(aspect: Aspect, value: str, facts: dict[str, str]) -> None:
    lookup = await Legacy([row("a", **facts), KEPT]).lookup(Rejected(aspect=aspect, value=value))
    assert ids(lookup) == ["id-b"]


def test_the_cases_cover_every_aspect() -> None:
    assert {a for a, _, _ in EVERY_ASPECT} == set(Aspect)


async def test_a_version_is_rejected_by_its_id_too() -> None:
    assert ids(await Legacy([row("a"), row("b")]).lookup(Rejected(aspect=Aspect.VERSION, value="ID-A"))) == ["id-b"]


async def test_every_version_rejected_is_all_rejected_without_the_resolver() -> None:
    legacy = Legacy([row("a"), row("b")])
    assert await legacy.lookup(Rejected(aspect=Aspect.GENERATION, value="NQ5")) == AllRejected()
    assert not legacy.resolver_asked


async def test_ambiguous_rows_are_all_handed_over_from_the_catalogue() -> None:
    lookup = await Legacy([row("a"), row("b")]).lookup()
    assert ids(lookup) == ["id-a", "id-b"]
    assert isinstance(lookup, Found) and lookup.source is Source.CATALOGUE
    assert lookup.best.years_from == 2021 and lookup.best.label == "Kia Sportage a"


async def test_a_clear_winner_is_handed_over_with_the_others_and_a_clear_lead() -> None:
    lookup = await Legacy([row("a"), row("b")], ambiguous=False).lookup()
    assert isinstance(lookup, Found) and (ids(lookup), lookup.lead) == (["id-a", "id-b"], Lead.CLEAR)


async def test_without_a_clear_winner_the_lead_is_narrow() -> None:
    lookup = await Legacy([row("a"), row("b")], ambiguous=True).lookup()
    assert isinstance(lookup, Found) and lookup.lead is Lead.NARROW


async def test_a_rejected_clear_winner_leaves_the_others() -> None:
    lookup = await Legacy([row("a"), row("b"), row("c")], ambiguous=False).lookup(
        Rejected(aspect=Aspect.VERSION, value="id-a")
    )
    assert ids(lookup) == ["id-b", "id-c"]


async def test_the_legacy_car_of_the_same_key_is_looked_up() -> None:
    legacy = Legacy([row("a")])
    await legacy.lookup()
    assert [(c.key, c.year) for c in legacy.cars] == [(KEY, 2021)]


async def test_without_catalogue_rows_the_resolver_names_the_version() -> None:
    lookup = await Legacy([]).lookup()
    assert ids(lookup) == ["id-r"]
    assert isinstance(lookup, Found) and lookup.source is Source.RESOLVER


async def test_a_rejected_resolver_version_is_all_rejected() -> None:
    assert await Legacy([]).lookup(Rejected(aspect=Aspect.ENGINE, value="r")) == AllRejected()


async def test_an_unknown_model_is_not_found_with_the_closest_models() -> None:
    lookup = await Legacy([], resolved=UnknownModel("Kia Sportsage", ["Sportage", "Sorento"])).lookup()
    assert lookup == NotFound(closest=("Sportage", "Sorento"))


async def test_a_generation_outside_the_year_is_wrong_generation() -> None:
    lookup = await Legacy([], resolved=GenerationMismatch("QL is 2015–2021")).lookup()
    assert lookup == WrongGeneration(detail="QL is 2015–2021")


async def test_the_factory_uses_the_live_services_at_the_comparison_level(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: list[tuple[str, int, str | None]] = []

    async def assess_car(car: CaseCar, ref: object, year: int, level: str | None = None) -> Assessment:
        seen.append(("assess", year, level))
        return Assessment(state=CarState(identity_known=True))

    async def resolve_with_llm(ports: object, car: CaseCar, year: int, level: str = "BASE") -> tuple[str, None]:
        seen.append(("resolve", year, level))
        return "variant", None

    monkeypatch.setattr(assessment, "assess_car", assess_car)
    monkeypatch.setattr(resolver, "resolve_with_llm", resolve_with_llm)
    monkeypatch.setattr(catalogue, "variant_dict", lambda v: row("r"))
    case = CASE.model_copy(update={"compare_level": "TOP"})
    car = Car(key=CarKey(KEY), make="Kia", model="Sportage")
    lookup = await legacy_catalogue(cast(Ports, SimpleNamespace(ref=None)), case, 2026).lookup(car)
    assert ids(lookup) == ["id-r"]
    assert seen == [("assess", 2026, "TOP"), ("resolve", 2026, "TOP")]
