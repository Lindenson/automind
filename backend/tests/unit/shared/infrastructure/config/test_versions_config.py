"""config/versions.yaml (spec 019 §3.5, C4, C5): checked at load, carried with the hash of its text."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest
from pydantic import ValidationError

from automind.shared.infrastructure.config import loader


def test_the_shipped_file_loads_with_the_hash_of_its_text() -> None:
    cfg = loader.versions_config()
    text = (loader.config_dir() / "versions.yaml").read_text(encoding="utf-8")
    assert cfg.lead.clear_margin == 5.0
    assert cfg.digest == hashlib.sha256(text.encode()).hexdigest()[:12]


@pytest.mark.parametrize(
    "body",
    ["lead: {clear_margin: 0}", "lead: {clear_margin: 101}", "lead: {clear_margin: 5, margin: 5}", "lead: {}", ""],
    ids=["zero", "over-100", "unknown-key", "no-margin", "empty"],
)
def test_a_wrong_file_is_refused_at_load(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, body: str) -> None:
    (tmp_path / "versions.yaml").write_text(body, encoding="utf-8")
    monkeypatch.setattr(loader, "config_dir", lambda: tmp_path)
    with pytest.raises(ValidationError):
        loader.versions_config()
