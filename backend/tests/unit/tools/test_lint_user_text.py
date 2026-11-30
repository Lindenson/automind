"""Spec 018 T314: the user-text linter (scripts/lint_user_text.py) finds text written in status() and notice() calls,
and the code base has none."""

import importlib.util
import sys
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "lint_user_text", Path(__file__).resolve().parents[4] / "scripts" / "lint_user_text.py"
)
lu = importlib.util.module_from_spec(_SPEC)
sys.modules["lint_user_text"] = lu
_SPEC.loader.exec_module(lu)


@pytest.mark.parametrize(
    "code",
    [
        'await c.status("done", "Done")',
        'await c.status("researching", f"Researching {n} car(s)")',
        'await c.status("composing", text="Answering")',
        'await c.status("x", "Correcting " + str(n))',
        'await c.status("x", "{} left".format(n))',
        'await c.status("x", "a" if ok else msg)',
        'notice("Not assessable with data: " + ", ".join(wishes))',
        'notice(f"{car}: {e}. Please tell me the generation or year.", "warning")',
        'notices.append(blocks.notice(text="Look out", level="warning"))',
    ],
)
def test_written_text_is_a_finding(code: str) -> None:
    [finding] = lu.findings(code, "m.py")
    assert finding.startswith("m.py:1: ") and "say a locales message instead" in finding


@pytest.mark.parametrize(
    "code",
    [
        'await c.status("done", say("status.done", lang))',
        'await c.status("estimating", str(payload["text"]))',
        "await self.events.status(stage, text, car=label)",
        'notice(words.t("short_data", lang, car=car), "warning")',
        'notice(say("notice.resolver_note", lang, car=car, note=note))',
        'await c.status("x", "—")',
        "window = await service.status(name)",  # another status: a service's, by name
        "status(incentive, today)",
    ],
)
def test_a_message_or_a_variable_is_not(code: str) -> None:
    assert lu.findings(code, "m.py") == []


def test_the_code_base_has_no_written_status_or_notice_text() -> None:
    assert lu.main() == 0
