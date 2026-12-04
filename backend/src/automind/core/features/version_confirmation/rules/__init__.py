"""The decision tables of the feature, with the types they read and write (spec R2, R3)."""

from automind.core.domain.case import AlternativesDecision, VersionDecision, VersionFacts
from automind.core.ports import DecisionTable

VERSION_DECISION: DecisionTable[VersionFacts, VersionDecision] = DecisionTable(
    name="version_decision",
    package=__name__,
    resource="version_decision.json",
    input=VersionFacts,
    output=VersionDecision,
)

VERSION_ALTERNATIVES: DecisionTable[VersionFacts, AlternativesDecision] = DecisionTable(
    name="version_alternatives",
    package=__name__,
    resource="version_alternatives.json",
    input=VersionFacts,
    output=AlternativesDecision,
)

TABLES = (VERSION_DECISION, VERSION_ALTERNATIVES)
