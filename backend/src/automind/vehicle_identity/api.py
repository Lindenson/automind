"""Public API of the vehicle_identity context: identify(car_description) -> IdentifyOutcome, variant(id) -> Variant,
applicability_of(variant) -> ApplicabilityKey.

Every function takes and returns frozen types of `api_types` and lists its outcomes as a union (ADR-043). The
functions arrive with the phase that builds them; this module is the only entry other contexts may call.
"""

__all__: list[str] = []
