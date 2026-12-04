"""Properties over any sequence of proposals and answers: invariants hold, nothing is confirmed unasked."""

from __future__ import annotations

from hypothesis import given, settings
from hypothesis import strategies as st

from automind.core.domain.case import (
    Case,
    ConfirmAll,
    Confirmed,
    FreeText,
    NotFound,
    PickVariant,
    RemoveCar,
    Skip,
    VersionsAnswer,
    VersionVerdict,
)
from automind.core.kernel import DomainError, QuestionId, VariantId
from tests.core.conftest import SPORTAGE, TUCSON, found, propose, two_cars

answers = st.one_of(
    st.just(ConfirmAll()),
    st.just(ConfirmAll(chosen_for_me=True)),
    st.just(Skip()),
    st.sampled_from([TUCSON, SPORTAGE]).map(lambda k: RemoveCar(car=k)),
    st.tuples(st.sampled_from([TUCSON, SPORTAGE]), st.sampled_from(["t1", "t2", "s1", "zz"])).map(
        lambda kv: PickVariant(car=kv[0], variant=VariantId(kv[1]))
    ),
    st.just(FreeText(text="hm")),
)
verdicts = st.sampled_from(list(VersionVerdict))
step = st.one_of(
    st.tuples(st.just("propose"), verdicts, verdicts), st.tuples(st.just("answer"), answers, st.booleans())
)


def _propose(case: Case, a: VersionVerdict, b: VersionVerdict) -> Case:
    lookups = {
        k: (found("t1", "t2") if k == TUCSON else found("s1"))
        for k in (TUCSON, SPORTAGE)
        if k in {c.key for c in case.cars}
    }
    lookups = {
        k: (NotFound() if verdict is VersionVerdict.ASK_MODEL else lk)
        for (k, lk), verdict in zip(lookups.items(), (a, b), strict=False)
    }
    chosen = dict(zip(lookups, (a, b), strict=False))
    return propose(case, lookups, chosen)[0]


def _answer(case: Case, answer: VersionsAnswer, stale: bool) -> Case:
    q = QuestionId("stale") if stale or case.question is None else case.question.id
    return case.answer_versions(q, answer)[0]


@settings(max_examples=300, deadline=None)
@given(st.lists(step, max_size=8))
def test_any_sequence_keeps_invariants_and_never_confirms_unasked(steps: list[tuple]) -> None:
    case = two_cars()
    for kind, x, y in steps:
        before = {c.key: c.version.kind for c in case.cars}
        try:
            case = _propose(case, x, y) if kind == "propose" else _answer(case, x, y)
        except DomainError:
            continue  # a refused change leaves the case as it was: that is the point
        for car in case.cars:
            if isinstance(car.version, Confirmed) and before.get(car.key) != "confirmed":
                assert before[car.key] in ("proposed", "auto_matched"), "confirmed without being offered"
        assert Case.model_validate(dict(case)) == case  # the invariants still hold
