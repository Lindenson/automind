"""The one writer of a legacy car's version fields (`resolution`, `variant_id`, with `label` and `alternatives` beside
them) until slice S0 goes live (spec 019 §3.4, step 1b-0).

Every place that decides a car's version says what it means by calling one of the intents below; nothing else assigns
those fields (`tests/unit/chat/domain/case/test_version_writes.py`, an AST check over the whole source tree; the
bridge's projection `core_projection` is the other allowed writer). The cut-over (step 1b) replaces each intent by a
`Case` method or a fact of `CarIdentity` and deletes this module (plan: `specs/019-flexibility/plan-1b.md`).

    intent            resolution after          who calls it today
    propose           PROPOSED                  the versions card, a version chip on the intake card
    propose_found     PROPOSED (CONFIRMED       the identification ladder (sourced versions, the resolver)
                      after "choose for me")
    take              AUTO_OK                   assess (a clear new car), the catalogue rows of the ladder
    confirm_proposed  PROPOSED → CONFIRMED      the versions card, a typed yes to it
    confirm_card      any set → CONFIRMED       the intake card's yes
    pick              CONFIRMED                 a picked choice, the gearbox the person named (revalidation)
    replace           unchanged                 a version option pressed on the versions card (confirmed after)
    unknown_model     UNKNOWN_MODEL             the versions card when the catalogue and the resolver know no model
    drop              UNRESOLVED                every reset: a changed identity, a contradiction, a typed no
    forget            UNRESOLVED, no models     a correction or a rejection of the car (the models offered go too)
"""

from __future__ import annotations

from automind.chat.domain.case.car import CaseCar


def propose(car: CaseCar, variant_id: str, label: str | None) -> None:
    """The version is offered to the person, who confirms or changes it."""
    car.variant_id, car.label, car.resolution = variant_id, label, "PROPOSED"


def propose_found(car: CaseCar, variant_id: str, label: str) -> None:
    """A version the ladder found: proposed, or taken without a second question after "choose for me"."""
    car.variant_id, car.label = variant_id, label
    car.resolution = "CONFIRMED" if car.chosen_for_me else "PROPOSED"


def take(car: CaseCar, variant_id: str, label: str) -> None:
    """The version is taken without asking (one clear catalogue row of a new car)."""
    car.variant_id, car.label, car.resolution = variant_id, label, "AUTO_OK"


def confirm_proposed(car: CaseCar) -> bool:
    """A proposed version confirmed by the person; True when the car had one."""
    if car.resolution != "PROPOSED" or not car.variant_id:
        return False
    car.resolution = "CONFIRMED"
    return True


def confirm_card(car: CaseCar) -> None:
    """The intake card's yes: a car with a version proposed, taken or not settled yet is confirmed."""
    if car.variant_id and car.resolution in ("PROPOSED", "AUTO_OK", "UNRESOLVED"):
        car.resolution = "CONFIRMED"


def pick(car: CaseCar, variant_id: str, label: str) -> None:
    """The person picked this version (or named what makes it this one): confirmed."""
    car.variant_id, car.label, car.resolution = variant_id, label, "CONFIRMED"


def replace(car: CaseCar, variant_id: str, label: str) -> None:
    """Another version in place of the one offered, its state unchanged (the card confirms it next)."""
    car.variant_id, car.label = variant_id, label


def unknown_model(car: CaseCar, closest: list[str]) -> None:
    """Neither the catalogue nor the resolver knows the model: asked about, never proposed."""
    car.resolution, car.alternatives = "UNKNOWN_MODEL", [{"model": m} for m in closest]


def drop(car: CaseCar) -> None:
    """The car has no version any more: it is identified again."""
    car.variant_id, car.label, car.resolution = None, None, "UNRESOLVED"


def forget(car: CaseCar) -> None:
    """A correction or a rejection changed the car: no version, and the models offered for an unknown one are gone."""
    drop(car)
    car.alternatives = []
