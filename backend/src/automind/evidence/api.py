"""Public API of the evidence context: facts_for(variant, attributes) -> FactSet, run_research(plan) ->
ResearchOutcome, challenge(fact_id) -> ChallengeOutcome.

Every function takes and returns frozen types of `api_types` and lists its outcomes as a union (ADR-043). The
functions arrive with the phase that builds them; this module is the only entry other contexts may call.
"""

__all__: list[str] = []
