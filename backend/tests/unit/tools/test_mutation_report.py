"""Spec 018 T313: the mutation report (scripts/mutation_report.py) scores each package and counts the marks."""

import importlib.util
import sys
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "mutation_report", Path(__file__).resolve().parents[4] / "scripts" / "mutation_report.py"
)
mr = importlib.util.module_from_spec(_SPEC)
sys.modules["mutation_report"] = mr
_SPEC.loader.exec_module(mr)

LINES = """
    automind.shared.extract.numbers.x__read__mutmut_1: killed
    automind.shared.extract.numbers.x__read__mutmut_2: killed
    automind.shared.extract.numbers.x__read__mutmut_3: survived
    automind.shared.extract.span.xǁSpanǁ__post_init____mutmut_4: no tests
    automind.shared.extract.span.xǁSpanǁ__post_init____mutmut_5: skipped
    automind.shared.kernel.money.xǁMoneyǁeur__mutmut_1: killed
    automind.shared.kernel.money.xǁMoneyǁeur__mutmut_2: timeout
not a result line
""".splitlines()


def test_scores_per_package_count_no_tests_as_survivors_and_leave_skipped_out(tmp_path: Path) -> None:
    pkg = tmp_path / "automind" / "shared" / "extract"
    pkg.mkdir(parents=True)
    (pkg / "a.py").write_text("x = 1  # pragma: no mutate\ny = 2  #pragma:no mutate\n", encoding="utf-8")
    report = mr.report(LINES, tmp_path / "automind")
    extract = report["packages"]["automind.shared.extract"]
    assert extract["score"] == 0.5  # 2 killed of 4 counted (skipped left out)
    assert (extract["survived"], extract["no_tests"], extract["equivalent_marks"]) == (1, 1, 2)
    assert not extract["meets_goal"]
    kernel = report["packages"]["automind.shared.kernel"]
    assert (kernel["score"], kernel["timeout"], kernel["equivalent_marks"]) == (0.5, 1, 0)


def test_survivors_are_listed_per_package() -> None:
    assert mr.survivors(LINES) == {
        "automind.shared.extract": [
            "automind.shared.extract.numbers.x__read__mutmut_3: survived",
            "automind.shared.extract.span.xǁSpanǁ__post_init____mutmut_4: no tests",
        ]
    }
