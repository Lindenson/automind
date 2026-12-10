"""Spec 015 T205: the new `decide` decides as the old chain did (`legacy_policy`, frozen at main 422c89a) on random
valid situations — the whole `Action` but its free-text `reason`. `check.sh` runs 500 derandomized examples;
`POLICY_REGRESSION_EXAMPLES=10000` runs the PR's large sample. Removed at PL5, the first behaviour change.

Spec 013 T041 changed two outcomes on purpose, and only these (`_changed_on_purpose`): a message that only talks
(general question, chitchat) while the intake still asks about the cars is answered and asked again
(`ANSWER_AND_REASK`), and a correction before any report is never "nothing new" (live miss eb81dd90 t2). Spec 019 1b
gave the versions to the core (`_changed_on_purpose`)."""

from __future__ import annotations

import os
from typing import Any

from hypothesis import HealthCheck, given, settings

from automind.chat.dialog.policy import Decision
from automind.chat.domain.decision import Action

from . import legacy_policy
from .builder import decision
from .strategies import old_arguments

EXAMPLES = int(os.environ.get("POLICY_REGRESSION_EXAMPLES", "500"))
LARGE = EXAMPLES > 500


@settings(max_examples=EXAMPLES, derandomize=not LARGE, deadline=None, database=None,
          suppress_health_check=[HealthCheck.too_slow, HealthCheck.data_too_large])  # fmt: skip
@given(old_arguments())
def test_new_policy_decides_as_the_old_chain(args: dict[str, Any]) -> None:
    case, request, cars = args.pop("case"), args.pop("request"), args.pop("cars")
    old = legacy_policy.decide(case, request, cars, **args)
    d = decision(case, request, cars, **args)
    if _changed_on_purpose(d, old, request, args):
        return
    new = d.action
    assert new.model_dump(exclude={"reason"}) == old.model_dump(exclude={"reason"})
    assert new.reason == old.reason  # the reasons were ported word for word


def _changed_on_purpose(d: Decision, old: Action, request: str, args: dict[str, Any]) -> bool:
    """The outcomes spec 013 T041 changed (module doc), and spec 019 1b: the versions of the cars are the core's
    (rule `versions` in place of `variants`: every version not settled or only proposed goes to the core's table)."""
    if d.decided_by == "versions" or old.kind == "CONFIRM_VARIANTS":
        return True
    if d.decided_by == "answer_and_reask":
        return request in ("general_question", "chitchat") and old.kind == "ANSWER_GENERAL"
    correction_before_report = request == "correction" and args["last_fingerprint"] is None
    return correction_before_report and old.nothing_new and not d.action.nothing_new
