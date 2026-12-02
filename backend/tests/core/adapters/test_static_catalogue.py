"""`StaticCatalogue`, the reference `VersionCatalogue`: it matches rejections on the aspect every adapter must match,
VERSION (a version's id or label); its versions carry no other attribute, so other aspects are kept. The real adapter
(T402) matches every aspect, with a test per aspect."""

from __future__ import annotations

import pytest

from automind.core.adapters.memory import StaticCatalogue
from automind.core.domain.case import AllRejected, Aspect, Car, Found, Rejected
from automind.core.kernel import CarKey
from tests.core.conftest import found

TABLE = {("Kia", "Sportage"): found("s1", "s2")}


def sportage(*rejected: Rejected) -> Car:
    return Car(key=CarKey("car1"), make="kia", model="SPORTAGE", rejected=rejected)


async def test_a_version_rejection_is_always_excluded_by_id_or_label() -> None:
    catalogue = StaticCatalogue(TABLE)
    by_id = await catalogue.lookup(sportage(Rejected(aspect=Aspect.VERSION, value="s1")))
    by_label = await catalogue.lookup(sportage(Rejected(aspect=Aspect.VERSION, value="S1")))
    assert isinstance(by_id, Found) and [v.id for v in by_id.variants] == ["s2"]
    assert by_label == by_id


@pytest.mark.parametrize("aspect", [a for a in Aspect if a is not Aspect.VERSION])
async def test_aspects_the_reference_adapter_cannot_match_are_kept(aspect: Aspect) -> None:
    lookup = await StaticCatalogue(TABLE).lookup(sportage(Rejected(aspect=aspect, value="s1")))
    assert lookup == TABLE[("Kia", "Sportage")]


async def test_every_version_rejected_is_all_rejected() -> None:
    both = (Rejected(aspect=Aspect.VERSION, value="s1"), Rejected(aspect=Aspect.VERSION, value="s2"))
    assert await StaticCatalogue(TABLE).lookup(sportage(*both)) == AllRejected()
