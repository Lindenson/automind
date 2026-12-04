"""The dependency container and the pipeline of the turn."""

from __future__ import annotations

from automind.core.app.board import TurnBoard
from automind.core.board import AnswerWait, Pipeline
from automind.core.features.version_confirmation.nodes import NODES as VERSION_NODES
from automind.core.features.version_confirmation.usecases import AnswerVersions, ConfirmCars, ProposeVersions
from automind.core.ports import CaseRepository, DecisionEngine, VersionCatalogue


def container(
    cases: CaseRepository, catalogue: VersionCatalogue, rules: DecisionEngine, wait: AnswerWait
) -> dict[type, object]:
    """Dependency type → instance, as nodes declare them."""
    return {
        ProposeVersions: ProposeVersions(cases, catalogue, rules),
        AnswerVersions: AnswerVersions(cases),
        ConfirmCars: ConfirmCars(cases),
        AnswerWait: wait,
    }


def pipeline(deps: dict[type, object]) -> Pipeline:
    """Every node of the turn bound to the board; raises ContractError at start-up for any broken contract."""
    return Pipeline(TurnBoard, VERSION_NODES, deps)
