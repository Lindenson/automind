"""Persona prompts of the reporters."""

from automind.chat.dialog.agents import prompt_name
from automind.chat.dialog.prompts import load_all


def test_persona_prompts_exist_and_format():
    prompts = load_all()
    for persona in ("EXPERT", "PERFORMANCE", "BUYER", "UNKNOWN"):
        text = prompts[prompt_name("reporter", persona)]
        assert "{case_summary}" in text and text.format(case_summary="x", language="ru", persona=persona)
