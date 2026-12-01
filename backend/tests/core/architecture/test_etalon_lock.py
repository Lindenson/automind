"""P1: no protected file changed since the lock was written (guard/etalon.lock)."""

from __future__ import annotations

import subprocess
import sys

from tests.core.architecture.conftest import REPO


def test_the_reference_slice_is_unchanged() -> None:
    run = subprocess.run(
        [sys.executable, "tools/etalon_lock.py", "--verify"], cwd=REPO, capture_output=True, text=True, check=False
    )
    assert run.returncode == 0, run.stderr
