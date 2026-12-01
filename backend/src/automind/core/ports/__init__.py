"""Ports: what use cases need from the outside, as Protocols. Implemented in `automind.core.adapters`, faked in tests.
A port speaks domain types only (no dict, no JSON, no rows)."""

from automind.core.ports.cases import CaseRepository, VersionConflict
from automind.core.ports.catalogue import VersionCatalogue
from automind.core.ports.decisions import Decided, DecisionEngine, DecisionTable, RuleTrace

__all__ = [
    "CaseRepository",
    "Decided",
    "DecisionEngine",
    "DecisionTable",
    "RuleTrace",
    "VersionCatalogue",
    "VersionConflict",
]
