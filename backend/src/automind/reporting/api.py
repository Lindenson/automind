"""Public API of the reporting context: compose(assessment, lang, persona) -> Report, answer_from(report, question) ->
Reply.

Every function takes and returns frozen types of `api_types` and lists its outcomes as a union (ADR-043). The
functions arrive with the phase that builds them; this module is the only entry other contexts may call.
"""

__all__: list[str] = []
