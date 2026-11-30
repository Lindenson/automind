"""Spec 018 T313: the regex linter (scripts/lint_regex.py) finds nested quantifiers without an anchor."""

import importlib.util
import re
import sys
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    "lint_regex", Path(__file__).resolve().parents[4] / "scripts" / "lint_regex.py"
)
lr = importlib.util.module_from_spec(_SPEC)
sys.modules["lint_regex"] = lr
_SPEC.loader.exec_module(lr)


@pytest.mark.parametrize(
    "pattern",
    [
        r"(a+)+",
        r"(\d+)*",
        r"(?:\w+\s?)+",
        r"(?:\d{1,3}[ ]?)+",
        r"(?:a|b+)*c",
        r"(.*a){5}",
        r"(?:x*y*)+",
        r"(?:(?:ab)+)+",
        r"(?i)(?:[a-z]+A)+",  # the anchor A is a letter [a-z] matches once case is ignored
        r"(?:[^,]+[^.])+",
    ],
)
def test_a_nested_quantifier_without_an_anchor_is_a_finding(pattern: str) -> None:
    assert lr.problems(pattern)


@pytest.mark.parametrize(
    "pattern",
    [
        r"\d+(?:[.,]\d+)*",
        r"(?:\s+\w+)*",
        r"(?i)(?:x\d+)+",
        r"(?:[^,]+,)+",
        r"(?:[ ][0-9]{3})+(?![0-9])",
        r"(?:a\d?)+",  # no nested repeat: `?` is at most once
        r"[0-9]{1,3}(?:[  ][0-9]{3})+",
        r"(?:\D+\d)+",
        r"(?<!\w)(?:не\s+нужен|не)(?!\w)",
    ],
)
def test_an_anchored_or_flat_pattern_is_clean(pattern: str) -> None:
    assert lr.problems(pattern) == []


def test_a_compiled_pattern_keeps_its_flags() -> None:
    assert lr.problems(re.compile(r"(?:[a-z]+A)+")) == []
    assert lr.problems(re.compile(r"(?:[a-z]+A)+", re.I))


def test_the_extractor_packages_are_clean_and_their_patterns_are_found() -> None:
    found = dict(lr.module_patterns("automind.shared.extract"))
    assert "automind.shared.extract.numbers._NUMBER_RUN" in found
    assert "automind.shared.extract.negation._BREAK" in found
    assert lr.main() == 0
    assert list(lr.module_patterns("automind.no_such_package")) == []
