"""Case.propose_versions and Case.answer_versions: outcomes, invariants, events."""

from __future__ import annotations

import pytest

from automind.core.adapters.zen import ZenDecisionEngine
from automind.core.domain.case import (
    AllRejected,
    AlternativesDecision,
    AnswerIgnored,
    AutoMatched,
    Basis,
    Car,
    CarDropped,
    CarIdentity,
    Case,
    Circle,
    Condition,
    ConfirmAll,
    Confirmed,
    Declined,
    Found,
    FreeText,
    Lead,
    Lookup,
    NamedVersion,
    NeedsReading,
    NotFound,
    NothingToPropose,
    PickVariant,
    Pool,
    Proposed,
    RemoveCar,
    Said,
    Skip,
    Source,
    Stated,
    UnknownModel,
    Unresolved,
    VariantRef,
    VersionFacts,
    VersionsConfirmed,
    VersionsProposed,
    VersionsSkipped,
    VersionVerdict,
    WrongGeneration,
)
from automind.core.features.version_confirmation.rules import VERSION_ALTERNATIVES, VERSION_DECISION
from automind.core.kernel import InvariantViolated, QuestionId, VariantId
from tests.core.conftest import CASE, SPORTAGE, TUCSON, found, propose, two_cars, variant
from tests.core.rules.test_version_decision import all_fact_sets

P = VersionVerdict.PROPOSE


def proposed_case():
    case, outcome = propose(
        two_cars(), {TUCSON: found("t1", "t2", "t3", "t4"), SPORTAGE: found("s1")}, {TUCSON: P, SPORTAGE: P}
    )
    assert isinstance(outcome, VersionsProposed)
    return case, outcome


def test_propose_opens_one_question_with_best_first_and_two_alternatives() -> None:
    case, outcome = proposed_case()
    assert case.question is not None and case.question.id == outcome.question
    tucson = outcome.choices[0]
    assert (tucson.proposed.id, [a.id for a in tucson.alternatives]) == ("t1", ["t2", "t3"])
    assert [e.kind for e in case.events] == ["version_proposed", "version_proposed", "question_opened"]


def test_nothing_to_propose_when_every_car_is_settled_or_unknown() -> None:
    case, outcome = propose(
        two_cars(),
        {TUCSON: found("t1"), SPORTAGE: NotFound(closest=("Sorento",))},
        {TUCSON: VersionVerdict.AUTO_ACCEPT, SPORTAGE: VersionVerdict.ASK_MODEL},
    )
    assert outcome == NothingToPropose(accepted=(TUCSON,), unknown=(SPORTAGE,))
    assert case.question is None
    assert case.car(SPORTAGE).version == UnknownModel(closest=("Sorento",))


def test_asked_again_keeps_the_earlier_proposal_first_even_if_the_lookup_lost_it() -> None:
    case, _ = proposed_case()
    again, outcome = propose(case, {TUCSON: found("t9"), SPORTAGE: NotFound()}, {TUCSON: P, SPORTAGE: P})
    assert isinstance(outcome, VersionsProposed)
    assert [c.proposed.id for c in outcome.choices] == ["t1", "s1"]
    assert [e.kind for e in again.events][-4:] == [
        "question_closed",
        "version_proposed",
        "version_proposed",
        "question_opened",
    ]


def test_a_verdict_that_needs_versions_without_any_is_refused() -> None:
    with pytest.raises(InvariantViolated):
        propose(two_cars(), {TUCSON: NotFound()}, {TUCSON: P})


def test_verdicts_and_lookups_must_cover_the_same_cars() -> None:
    with pytest.raises(InvariantViolated):
        propose(two_cars(), {TUCSON: found("t1")}, {SPORTAGE: P})


def test_confirm_all_and_choose_for_me() -> None:
    case, q = proposed_case()
    done, outcome = case.answer_versions(q.question, ConfirmAll(chosen_for_me=True))
    assert outcome == VersionsConfirmed(cars=(TUCSON, SPORTAGE))
    assert done.question is None
    assert all(isinstance(c.version, Confirmed) and c.version.basis is Basis.ASSUMED for c in done.cars)


def test_pick_an_alternative_confirms_it_and_the_rest() -> None:
    case, q = proposed_case()
    done, _ = case.answer_versions(q.question, PickVariant(car=TUCSON, variant=VariantId("t3")))
    assert done.car(TUCSON).version == Confirmed(variant=q.choices[0].alternatives[1], basis=Basis.STATED)
    assert isinstance(done.car(SPORTAGE).version, Confirmed)


def test_pick_of_a_version_never_offered_changes_nothing() -> None:
    case, q = proposed_case()
    same, outcome = case.answer_versions(q.question, PickVariant(car=TUCSON, variant=VariantId("t4")))
    assert isinstance(outcome, AnswerIgnored) and same == case


def test_skip_declines_the_proposals_and_closes_the_question() -> None:
    case, q = proposed_case()
    done, outcome = case.answer_versions(q.question, Skip())
    assert outcome == VersionsSkipped() and done.question is None
    assert all(c.version == Declined() for c in done.cars)


def test_remove_car_closes_the_question_and_keeps_the_other_proposal() -> None:
    case, q = proposed_case()
    done, outcome = case.answer_versions(q.question, RemoveCar(car=TUCSON))
    assert outcome == CarDropped(car=TUCSON)
    assert [c.key for c in done.cars] == [SPORTAGE] and done.question is None
    assert isinstance(done.car(SPORTAGE).version, Proposed)


def test_typed_words_keep_the_question_open() -> None:
    case, q = proposed_case()
    same, outcome = case.answer_versions(q.question, FreeText(text="да, но дизель"))
    assert outcome == NeedsReading(text="да, но дизель", question=q.question)
    assert same.question == case.question


def test_a_correction_with_a_typed_answer_closes_the_question_first() -> None:
    """ "нет, дизель" / "да, но дизель": the reading changes the car before the answer is applied, so the answer is to
    a closed question and changes nothing; the other car stays proposed and is asked about again (plan-1b 3a)."""
    case, q = proposed_case()
    diesel = [CarIdentity(key=c.key, make=c.make, model=c.model, condition=c.condition) for c in case.cars]
    diesel[0] = diesel[0].model_copy(update={"named": NamedVersion(engine="diesel")})
    synced, change = case.sync_cars(tuple(diesel))
    assert change.reidentified == (TUCSON,) and change.closed == q.question and synced.question is None
    for answer in (Skip(), ConfirmAll()):
        same, outcome = synced.answer_versions(q.question, answer)
        assert isinstance(outcome, AnswerIgnored) and same == synced
    assert synced.car(TUCSON).version == Unresolved() and isinstance(synced.car(SPORTAGE).version, Proposed)


def test_a_stale_question_changes_nothing() -> None:
    case, _ = proposed_case()
    same, outcome = case.answer_versions(QuestionId("old"), ConfirmAll())
    assert isinstance(outcome, AnswerIgnored) and same == case


def test_invariant_a_question_offers_only_proposed_cars() -> None:
    case, _ = proposed_case()
    with pytest.raises(InvariantViolated):
        case._next(cars=two_cars().cars)  # the cars lost their proposals, the question would stay open


def test_committed_moves_the_revision_and_hands_over_the_events() -> None:
    case, _ = proposed_case()
    stored, events = case.committed()
    assert (stored.revision, stored.events, len(events)) == (1, (), 3)


def test_an_unknown_model_the_catalogue_now_knows_is_taken() -> None:
    unknown, _ = propose(two_cars(), {TUCSON: NotFound()}, {TUCSON: VersionVerdict.ASK_MODEL})
    case, outcome = propose(unknown, {TUCSON: found("t1")}, {TUCSON: VersionVerdict.AUTO_ACCEPT})
    assert outcome == NothingToPropose(accepted=(TUCSON,))
    assert case.car(TUCSON).version == AutoMatched(variant=found("t1").best)


# --- the table's whole grid through the aggregate: every verdict is a transition the case allows --------------
SETTLED = variant("settled")
STATE_OF = {
    "unresolved": Unresolved(),
    "declined": Declined(),
    "proposed": Proposed(variant=SETTLED, basis=Basis.LOOKED_UP),
    "auto_matched": AutoMatched(variant=SETTLED),
    "confirmed": Confirmed(variant=SETTLED, basis=Basis.STATED),
    "unknown_model": UnknownModel(),
}
AFTER = {
    VersionVerdict.AUTO_ACCEPT: "auto_matched",
    VersionVerdict.PROPOSE: "proposed",
    VersionVerdict.ASK_MODEL: "unknown_model",
    VersionVerdict.CONFIRM: "confirmed",
}


def stated_of(f: VersionFacts) -> Stated:
    """What the person said, as the car keeps it; a named version is the one the lookup hands over (`v0`)."""
    said = Said.NOTHING if f.stated == "none" else Said(f.stated)
    named = said in (Said.VERSION, Said.PICKED)
    return Stated(said=said, variant=VariantId("v0") if named else None)


def lookup_of(f: VersionFacts) -> Lookup:
    if f.lookup == "not_found":
        return NotFound()
    if f.lookup == "wrong_generation":
        return WrongGeneration(detail="years")
    if f.lookup == "all_rejected":
        return AllRejected()
    source = Source.CATALOGUE if f.in_catalog else Source.RESOLVER
    return Found(variants=tuple(variant(f"v{i}") for i in range(f.candidates)), source=source, lead=Lead(f.lead))


@pytest.mark.parametrize(
    "given",
    all_fact_sets(),
    ids=lambda f: f"{f.state}-{f.lookup}-{f.candidates}-{f.lead}-{f.used}-{f.in_catalog}-{f.stated}",
)
def test_every_grid_point_runs_through_the_case(rules: ZenDecisionEngine, given: VersionFacts) -> None:
    car = Car(
        key=TUCSON,
        make="Hyundai",
        model="Tucson",
        condition=Condition.USED if given.used else Condition.NEW,
        version=STATE_OF[given.state],
        stated=stated_of(given),
    )
    case, lookup = Case.start(CASE, (car,)), {TUCSON: lookup_of(given)}
    (facts,) = case.version_facts(lookup)
    assert facts.model_copy(update={"car": given.car}) == given  # the case hands the table this very point
    verdict = rules.decide(VERSION_DECISION, facts).value.verdict
    others = rules.decide(VERSION_ALTERNATIVES, facts).value
    after, _ = propose(case, lookup, {TUCSON: verdict}, others)
    assert after.car(TUCSON).version.kind == AFTER.get(verdict, given.state)


# --- alternatives (spec 019 §3.5): the table says how many, from where, how far; the domain keeps its concept ------
def gen(vid: str, years: tuple[int, int]) -> VariantRef:
    return VariantRef(id=VariantId(vid), label=vid.upper(), years_from=years[0], years_to=years[1])


OLD, NOW = (2015, 2020), (2021, 2026)
P = VersionVerdict.PROPOSE


def alternatives_shown(lookup: Lookup, decided: AlternativesDecision) -> list[str]:
    case, _ = propose(two_cars(), {TUCSON: lookup}, {TUCSON: P}, decided)
    version = case.car(TUCSON).version
    assert isinstance(version, Proposed)
    return [v.id for v in version.alternatives]


def test_alternatives_stay_in_the_proposals_generation() -> None:
    lookup = Found(variants=(gen("a", OLD), gen("b", NOW), gen("c", OLD), gen("d", OLD)), lead=Lead.CLEAR)
    decided = AlternativesDecision(alternatives=3, pool=Pool.CANDIDATES, circle=Circle.SAME_GENERATION)
    assert alternatives_shown(lookup, decided) == ["c", "d"]  # b is another generation; fewer than 3 is fine


def test_the_tables_number_is_a_ceiling_and_same_model_takes_any_generation() -> None:
    lookup = Found(variants=(gen("a", OLD), gen("b", NOW), gen("c", OLD), gen("d", OLD)), lead=Lead.NARROW)
    decided = AlternativesDecision(alternatives=2, pool=Pool.CANDIDATES, circle=Circle.SAME_MODEL)
    assert alternatives_shown(lookup, decided) == ["b", "c"]


def test_siblings_feed_a_single_candidate_and_never_repeat_the_proposal() -> None:
    siblings = (gen("a", OLD), gen("s1", OLD), gen("s2", NOW), gen("s1", OLD))
    lookup = Found(variants=(gen("a", OLD),), siblings=siblings)
    decided = AlternativesDecision(alternatives=3, pool=Pool.SIBLINGS, circle=Circle.SAME_GENERATION)
    assert alternatives_shown(lookup, decided) == ["s1"]


def test_no_pool_shows_no_alternatives() -> None:
    lookup = Found(variants=(gen("a", OLD), gen("b", OLD)))
    decided = AlternativesDecision(alternatives=0, pool=Pool.NONE, circle=Circle.NONE)
    assert alternatives_shown(lookup, decided) == []


def test_a_decision_is_none_or_all() -> None:
    with pytest.raises(ValueError, match="pool none"):
        AlternativesDecision(alternatives=3, pool=Pool.NONE, circle=Circle.SAME_MODEL)


def test_found_keeps_its_lead_honest() -> None:
    assert Found(variants=(variant("a"),)).lead is Lead.SINGLE
    assert Found(variants=(variant("a"), variant("b"))).lead is Lead.NARROW  # unranked: the person chooses
    with pytest.raises(InvariantViolated, match="lead"):
        Found(variants=(variant("a"),), lead=Lead.CLEAR)
    with pytest.raises(InvariantViolated, match="resolver"):
        Found(variants=(variant("a"), variant("b")), source=Source.RESOLVER, lead=Lead.CLEAR)


def test_alternatives_must_cover_the_same_cars() -> None:
    with pytest.raises(InvariantViolated, match="alternatives for"):
        two_cars().propose_versions({TUCSON: found("t1")}, {TUCSON: P}, {})
