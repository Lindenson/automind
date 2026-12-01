"""The decision tables of the feature, with the types they read and write (spec R2, R3)."""

from automind.core.domain.case import VersionDecision, VersionFacts
from automind.core.ports import DecisionTable

VERSION_DECISION: DecisionTable[VersionFacts, VersionDecision] = DecisionTable(
    name="version_decision",
    package=__name__,
    resource="version_decision.json",
    input=VersionFacts,
    output=VersionDecision,
)

TABLES = (VERSION_DECISION,)
