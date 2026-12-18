"""IDENTIFY (spec 005 R1): after the reply is applied, every unsettled or changed car is identified again from its
current facts, in the same turn (the identification service); the notices and intake events follow."""

from __future__ import annotations

from automind.chat.application.services.identification import IdentificationService
from automind.chat.dialog.context import current_year
from automind.chat.dialog.contract import node
from automind.chat.dialog.identification_notes import car_notices, still_not_understood
from automind.chat.dialog.nodes.identify_io import IdentifyIn, IdentifyOut
from automind.chat.dialog.turn.context import TurnContext
from automind.chat.domain.case import MAX_CARS
from automind.core.adapters.legacy.turn import sync_cars
from automind.shared.messages import say


@node("identify", reads=IdentifyIn, writes=IdentifyOut)
async def identify_node(inp: IdentifyIn, c: TurnContext) -> IdentifyOut:
    """Every unsettled or changed car identified again from its current facts; the notices about each. The core
    first drops the version of every car the person changed (spec 019 1b)."""
    await sync_cars(c)
    case = await c.case()
    if len(case.cars) > MAX_CARS:  # which 3 to compare is asked first; nothing is looked up for a 4th car
        return IdentifyOut(not_understood=inp.not_understood or [])
    service = IdentificationService(c.ports, c.ports.lineup)
    lang = inp.language
    done = await service.identify_case(case, current_year(c), progress=lambda car: c.status(
        "resolving", say("status.resolving_car", lang, car=car.display_name), car=car.display_name))  # fmt: skip
    notices = [n for x in done.identified for n in await car_notices(c, x, inp.language)]
    if done.identified or done.changes:
        await c.save_case(case, done.changes, publish=bool(done.changes))
    delta = (inp.interpretation or {}).get("delta") or {}
    still = await still_not_understood(c, delta, inp.not_understood or [], case, done.before)
    if notices:
        return IdentifyOut(not_understood=still, notices=[*inp.notices, *notices])
    return IdentifyOut(not_understood=still)
