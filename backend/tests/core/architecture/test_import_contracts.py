"""K1-K3, F2, G1: the import contracts of `.importlinter` hold — extended to every feature and every module of the
aggregate that exists now, so a new feature or a new module of the case is checked without editing the protected
contract file."""

from __future__ import annotations

import configparser
import os
import subprocess
from pathlib import Path

from tests.core.architecture.conftest import CORE, ROOT


def _features() -> list[str]:
    return sorted(
        f"automind.core.features.{p.name}"
        for p in (CORE / "features").iterdir()
        if p.is_dir() and not p.name.startswith("_") and (p / "__init__.py").exists()
    )


def _case_modules() -> list[str]:
    return sorted(
        f"automind.core.domain.case.{p.stem}" for p in (CORE / "domain" / "case").glob("*.py") if p.stem != "__init__"
    )


def _contracts(tmp: Path) -> Path:
    config = configparser.ConfigParser()
    config.read(ROOT / "core.importlinter")
    config["importlinter:contract:feature-shape"]["containers"] = "\n" + "\n".join(_features())
    config["importlinter:contract:case-is-one-aggregate"]["forbidden_modules"] = "\n" + "\n".join(_case_modules())
    config["importlinter:contract:features-independent"]["modules"] = "\n" + "\n".join(_features())
    out = tmp / "contracts.ini"
    with out.open("w") as f:
        config.write(f)
    return out


def test_import_contracts_are_kept(tmp_path: Path) -> None:
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    run = subprocess.run(
        ["lint-imports", "--no-cache", "--config", str(_contracts(tmp_path))],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0, run.stdout + run.stderr


def test_the_protected_contract_file_still_names_every_contract() -> None:
    config = configparser.ConfigParser()
    config.read(ROOT / "core.importlinter")
    names = {s.split(":")[-1] for s in config.sections() if s.startswith("importlinter:contract:")}
    assert names == {
        "layers",
        "feature-shape",
        "case-is-one-aggregate",
        "pure-core",
        "legacy-uses-the-api",
        "features-independent",
    }
