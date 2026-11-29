"""Policy bugs seen live on pre-prod, kept as strict expected failures until the step that fixes them.

A test here that starts passing fails the gate: remove its mark in the PR that fixed it."""

from .builder import act as decide
from .test_policy import NEW_GOLF, case, ready


def test_correction_without_any_report_is_never_nothing_new():
    """Fixed by spec 013 T041 (chat eb81dd90 turn 2, 2026-11-27): a complaint read as 'correction' with an unchanged
    case answered 'nothing changed since the last report' before any report existed."""
    c = case(NEW_GOLF)
    a = decide(c, "correction", ready(c), cost_estimate_eur=None, last_fingerprint=None, case_changed=False)
    assert not a.nothing_new
