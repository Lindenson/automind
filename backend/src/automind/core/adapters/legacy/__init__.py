"""Adapters over the legacy code (spec 018 §G5): the core's ports served by today's catalogue, resolver and case
file while a slice rolls out behind its flag."""

from automind.core.adapters.legacy.agreeing import Agreeing
from automind.core.adapters.legacy.cases import CaseFiles, LegacyCases, Mode
from automind.core.adapters.legacy.catalogue import LegacyCatalogue, legacy_catalogue
from automind.core.adapters.legacy.replies import LeaveCard, Reply, reply

__all__ = [
    "Agreeing",
    "CaseFiles",
    "LeaveCard",
    "LegacyCases",
    "LegacyCatalogue",
    "Mode",
    "Reply",
    "legacy_catalogue",
    "reply",
]
