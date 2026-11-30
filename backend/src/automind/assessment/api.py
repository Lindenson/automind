"""Public API of the assessment context: assess(case, facts, config) -> Assessment, information_value(case, facts) ->
VoIPlan.

Every function takes and returns frozen types of `api_types` and lists its outcomes as a union (ADR-043). The
functions arrive with the phase that builds them; this module is the only entry other contexts may call.
"""

__all__: list[str] = []
