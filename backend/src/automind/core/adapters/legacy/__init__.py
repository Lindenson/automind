"""Adapters over the legacy code (spec 018 §G5): the core's ports served by today's catalogue, resolver and case
file while a slice rolls out behind its flag."""

from automind.core.adapters.legacy.catalogue import LegacyCatalogue, legacy_catalogue

__all__ = ["LegacyCatalogue", "legacy_catalogue"]
