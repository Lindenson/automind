"""`LegacyCases`, the bridge behind `CaseRepository` (spec 018 §G5, T402): the core's case stored whole in
`CaseFile.case_v2`, the cars synced from the legacy reading on load, the projection for legacy code only written
(LIVE) and compared on load — a difference is counted, and in LIVE mode it is a `ContractError`."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from prometheus_client import REGISTRY

from automind.chat.application.ports import VersionConflict as FileConflict
from automind.chat.application.services.identification.contracts import VariantRow
from automind.chat.domain.case import CaseCar, CaseFile, Constraints, Pending
from automind.chat.domain.identification.rejection import Rejection, RejectLevel
from automind.core.adapters.legacy import Agreeing, LegacyCases
from automind.core.adapters.legacy.identities import identity
from automind.core.domain.case import (
    Aspect,
    Basis,
    Case,
    Condition,
    ConfirmAll,
    Confirmed,
    DomainEvent,
    NamedVersion,
    NotFound,
    Proposed,
    Rejected,
    UnknownModel,
    Unresolved,
    VersionVerdict,
)
from automind.core.kernel import CarKey, CaseId, ContractError
from automind.core.ports import VersionConflict
from tests.core.conftest import found, propose

CHAT = CaseId("chat-1")
CAR = CarKey("car1")


class Files:
    """The chat's case file as the turn context keeps it: one record, a version per save."""

    def __init__(self, *cars: CaseCar, card_open: bool = False) -> None:
        """`card_open`: the intake card (the cars card) is not confirmed yet; by default it is, a question opens."""
        file = CaseFile(cars=list(cars))
        file.intake.card_confirmed = not card_open
        self.data = file.model_dump(mode="json")
        self.version, self.conflict = 1, False

    async def case(self) -> CaseFile:
        return CaseFile.model_validate(self.data)

    async def save_case(self, case: CaseFile, changes: list[str], *, publish: bool = True) -> int:
        if self.conflict:
            raise FileConflict(self.version + 1)
        self.data, self.version = case.model_dump(mode="json"), self.version + 1
        return self.version

    def legacy_writes(self, change: Callable[[CaseFile], None]) -> None:
        """A legacy node changes the file and saves it."""
        file = CaseFile.model_validate(self.data)
        change(file)
        self.data, self.version = file.model_dump(mode="json"), self.version + 1

    def car(self) -> CaseCar:
        return CaseFile.model_validate(self.data).car(CAR)


def tucson(**facts: str) -> CaseCar:
    return CaseCar(key=CAR, request_text="tucson", make="Hyundai", model=facts.get("model", "Tucson"))


class Bridge:
    """The bridge over `files`; the catalogue holds `rows` (by id) for the judgement of renamed cars."""

    def __init__(self, files: Files, rows: tuple[VariantRow, ...] = ()) -> None:
        self.published: list[DomainEvent] = []
        self.rows = {r["id"]: r for r in rows}
        self.cases = LegacyCases(CHAT, files, self._publish, Agreeing(self._row))

    async def _row(self, variant_id: str) -> VariantRow | None:
        return self.rows.get(variant_id)

    async def _publish(self, event: DomainEvent) -> None:
        self.published.append(event)

    async def proposed(self) -> Case:
        """The case loaded, the Tucson proposed (versions a, b), saved."""
        case = await self.cases.load(CHAT)
        case, _ = propose(case, {CAR: found("a", "b")}, {CAR: VersionVerdict.PROPOSE})
        return await self.cases.save(case)


def differs() -> float:
    return REGISTRY.get_sample_value("automind_core_projection_differs_total") or 0.0


async def test_a_file_without_case_v2_starts_an_empty_case_synced_from_the_reading() -> None:
    unknown = CaseCar(key="car2", request_text="something red")
    case = await Bridge(Files(tucson(), unknown)).cases.load(CHAT)
    assert [(c.key, c.model, c.version) for c in case.cars] == [(CAR, "Tucson", Unresolved())]
    assert case.revision == 0


async def test_a_save_stores_the_case_and_writes_the_projection() -> None:
    files = Files(tucson())
    bridge = Bridge(files)
    saved = await bridge.proposed()
    assert saved.revision == 1 and not saved.events
    legacy = files.car()
    assert (legacy.resolution, legacy.variant_id, legacy.label) == ("PROPOSED", "a", "A")
    pending = CaseFile.model_validate(files.data).pending
    assert pending is not None and pending.kind == "CONFIRM_VARIANTS"
    options = pending.items[0]["options"]
    assert isinstance(options, list) and [o["id"] for o in options] == ["option:car1:a", "option:car1:b"]
    assert [e.kind for e in bridge.published] == ["car_added", "version_proposed", "question_opened"]


async def test_while_the_cars_card_is_open_a_version_is_proposed_on_it_without_a_question() -> None:
    files = Files(tucson(), card_open=True)
    bridge = Bridge(files)
    saved = await bridge.proposed()
    assert saved.cars_card_open and saved.question is None
    assert (files.car().resolution, files.car().variant_id) == ("PROPOSED", "a")  # the intake card shows it
    assert CaseFile.model_validate(files.data).pending is None
    case, confirmed = (await bridge.cases.load(CHAT)).confirm_cars()  # the card's yes
    assert confirmed.cars == (CAR,)


async def test_the_stored_case_comes_back_whole() -> None:
    files = Files(tucson())
    saved = await Bridge(files).proposed()
    loaded = await Bridge(files).cases.load(CHAT)
    assert loaded == saved
    assert isinstance(loaded.car(CAR).version, Proposed) and loaded.car(CAR).version.alternatives


async def test_a_confirmed_choice_for_me_and_a_closed_question_are_projected() -> None:
    files = Files(tucson())
    bridge = Bridge(files)
    case = await bridge.proposed()
    assert case.question is not None
    case, _ = case.answer_versions(case.question.id, ConfirmAll(chosen_for_me=True))
    await bridge.cases.save(case)
    legacy = files.car()
    # chosen_for_me is the person's word in the ladder (stated delegated), never projected: the car stays the same
    assert (legacy.resolution, legacy.chosen_for_me) == ("CONFIRMED", False)
    assert CaseFile.model_validate(files.data).pending is None
    assert (await bridge.cases.load(CHAT)).car(CAR).version == Confirmed(variant=found("a").best, basis=Basis.ASSUMED)


async def test_an_unknown_model_is_projected_with_the_closest_models() -> None:
    files = Files(tucson())
    bridge = Bridge(files)
    case = await bridge.cases.load(CHAT)
    case, _ = propose(case, {CAR: NotFound(closest=("Tucson N",))}, {CAR: VersionVerdict.ASK_MODEL})
    await bridge.cases.save(case)
    assert (await bridge.cases.load(CHAT)).car(CAR).version == UnknownModel(closest=("Tucson N",))
    assert (files.car().resolution, files.car().alternatives) == ("UNKNOWN_MODEL", [{"model": "Tucson N"}])


async def test_a_pending_of_another_kind_is_left_alone() -> None:
    files = Files(tucson())
    files.legacy_writes(lambda f: setattr(f, "pending", Pending(kind="CONFIRM_COST")))
    bridge = Bridge(files)
    case = await bridge.cases.load(CHAT)
    case, _ = propose(case, {CAR: found("a")}, {CAR: VersionVerdict.AUTO_ACCEPT})
    await bridge.cases.save(case)
    pending = CaseFile.model_validate(files.data).pending
    assert pending is not None and pending.kind == "CONFIRM_COST"


async def test_a_legacy_writer_of_the_version_is_a_contract_error() -> None:
    files = Files(tucson())
    await Bridge(files).proposed()
    files.legacy_writes(lambda f: setattr(f.car(CAR), "resolution", "CONFIRMED"))
    before = differs()
    with pytest.raises(ContractError, match="PROPOSED"):
        await Bridge(files).cases.load(CHAT)
    assert differs() == before + 1


async def test_a_pending_dropped_by_legacy_is_a_contract_error() -> None:
    files = Files(tucson())
    await Bridge(files).proposed()
    files.legacy_writes(lambda f: setattr(f, "pending", None))
    with pytest.raises(ContractError, match="pending"):
        await Bridge(files).cases.load(CHAT)


async def test_a_reidentified_car_is_not_checked_and_its_version_is_reset() -> None:
    files = Files(tucson())
    await Bridge(files).proposed()

    def another_model(f: CaseFile) -> None:
        f.cars = [tucson(model="Santa Fe")]
        f.pending = None

    files.legacy_writes(another_model)
    case = await Bridge(files).cases.load(CHAT)
    assert (case.car(CAR).model, case.car(CAR).version, case.question) == ("Santa Fe", Unresolved(), None)


async def test_a_stale_case_is_a_version_conflict() -> None:
    files = Files(tucson())
    bridge = Bridge(files)
    stale = await bridge.cases.load(CHAT)
    await bridge.proposed()
    with pytest.raises(VersionConflict):
        await bridge.cases.save(stale)


async def test_a_file_saved_meanwhile_is_a_version_conflict() -> None:
    files = Files(tucson())
    bridge = Bridge(files)
    case = await bridge.cases.load(CHAT)
    files.conflict = True
    with pytest.raises(VersionConflict):
        await bridge.cases.save(case)


async def test_another_chat_is_unknown() -> None:
    with pytest.raises(KeyError):
        await Bridge(Files(tucson())).cases.load(CaseId("chat-2"))


def test_the_identity_of_a_legacy_car_carries_its_hints_and_rejections() -> None:
    car = CaseCar(
        key=CAR,
        request_text="",
        make="Kia",
        model="Sportage",
        condition="USED",
        constraints=Constraints(
            generation_hint="NQ5",
            trim_hint="GT-Line",
            gearbox_hint="automatic",
            drive_hint="AWD",
            version_hint="1.6 T-GDi",
        ),
        identity_rejected=[Rejection(level=RejectLevel.ENGINE, value="2.0 CRDi")],
    )
    got = identity(car)
    assert got.condition is Condition.USED
    assert got.named == NamedVersion(
        generation="NQ5", trim="GT-Line", gearbox="automatic", drive="AWD", version="1.6 T-GDi"
    )
    assert got.rejected == (Rejected(aspect=Aspect.ENGINE, value="2.0 CRDi"),)


def test_an_assumed_year_is_not_named() -> None:
    given = CaseCar(key=CAR, request_text="", make="Kia", model="Sportage", year=2019)
    assumed = given.model_copy(update={"year_assumed": True})
    assert (identity(given).named.year, identity(assumed).named.year) == (2019, None)


# --- 3f: a renamed car keeps the version the catalogue finds fits the new words ------------------------------------
AUTOMATIC_A = VariantRow(
    id="a",
    label="A",
    make="Hyundai",
    model="Tucson",
    generation="NX4",
    generation_years_from=2021,
    generation_years_to=None,
    variant_name="1.6 T-GDi 8AT",
    powertrain="ICE",
    trim=None,
    trim_level=None,
    price_eur=None,
    transmission="8-speed automatic",
    drive="FWD",
    engine_cc=None,
    power_kw=None,
    body_class=None,
    fuel=None,
)


async def confirmed_then(change: Callable[[CaseCar], None], rows: tuple[VariantRow, ...] = (AUTOMATIC_A,)) -> Case:
    """The Tucson confirmed on version "a" (an automatic), then the reading changes the legacy car: the case loaded."""
    files = Files(tucson())
    bridge = Bridge(files, rows=rows)
    case = await bridge.proposed()
    assert case.question is not None
    await bridge.cases.save(case.answer_versions(case.question.id, ConfirmAll())[0])
    files.legacy_writes(lambda f: change(f.car(CAR)))
    return await bridge.cases.load(CHAT)


def says(**facts: object) -> Callable[[CaseCar], None]:
    """The reading names `facts`: constraints (`gearbox_hint`, …) or the car's own fields (`year`, `condition`)."""

    def change(car: CaseCar) -> None:
        hints = {k: v for k, v in facts.items() if k.endswith("_hint")}
        car.constraints = car.constraints.model_copy(update=hints)
        for k, v in facts.items():
            if not k.endswith("_hint"):
                setattr(car, k, v)

    return change


@pytest.mark.parametrize(
    "change",
    [says(gearbox_hint="automatic"), says(drive_hint="FWD"), says(condition="USED", year=2022)],
    ids=["automatic", "front-wheel", "used-year-in-span"],
)
async def test_a_version_that_fits_the_new_words_stays_confirmed(change: Callable[[CaseCar], None]) -> None:
    case = await confirmed_then(change)
    assert isinstance(case.car(CAR).version, Confirmed)


@pytest.mark.parametrize(
    ("change", "rows"),
    [
        (says(gearbox_hint="manual"), (AUTOMATIC_A,)),
        (says(drive_hint="AWD"), (AUTOMATIC_A,)),
        (says(condition="USED", year=2015), (AUTOMATIC_A,)),
        (says(trim_hint="N Line"), (AUTOMATIC_A,)),
        (says(gearbox_hint="automatic"), ()),
    ],
    ids=["manual", "all-wheel", "used-year-before-the-generation", "trim-never-judged", "version-gone"],
)
async def test_a_version_the_new_words_contradict_is_found_again(
    change: Callable[[CaseCar], None], rows: tuple[VariantRow, ...]
) -> None:
    case = await confirmed_then(change, rows)
    assert case.car(CAR).version == Unresolved()
