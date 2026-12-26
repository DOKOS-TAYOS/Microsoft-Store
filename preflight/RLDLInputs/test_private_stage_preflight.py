from argparse import Namespace
from unittest.mock import Mock

import pytest

import private_stage_preflight as stage


def args(tmp_path):
    return Namespace(
        app="dl",
        source=tmp_path / "source",
        raw=tmp_path / "raw",
        redist=tmp_path / "redist",
        runtime=tmp_path / "runtime",
        wheels=tmp_path / "wheels",
        raw_sha256="a" * 64,
        entry_sha256="b" * 64,
        stage=False,
        initial=None,
        final=None,
    )


def test_default_does_not_stage(tmp_path, monkeypatch):
    item = args(tmp_path)
    preflight = Mock(return_value=({"version": "1.1.0.0"}, {}, {}))
    monkeypatch.setattr(stage, "preflight", preflight)
    copy = Mock()
    monkeypatch.setattr(stage.gate, "stage_copy", copy)
    assert stage.execute(item) == {"version": "1.1.0.0"}
    preflight.assert_called_once()
    copy.assert_not_called()


def test_staging_requires_authorization_before_preflight(tmp_path, monkeypatch):
    item = args(tmp_path)
    item.stage = True
    monkeypatch.delenv("STORE_CP314_NATIVE_STAGE_AUTHORIZED", raising=False)
    preflight = Mock()
    monkeypatch.setattr(stage, "preflight", preflight)
    with pytest.raises(ValueError, match="authorization"):
        stage.execute(item)
    preflight.assert_not_called()


def test_staging_requires_independent_unused_destinations(tmp_path, monkeypatch):
    item = args(tmp_path)
    item.stage = True
    item.initial = item.raw / "sub"
    item.final = tmp_path / "final"
    monkeypatch.setenv("STORE_CP314_NATIVE_STAGE_AUTHORIZED", "1")
    with pytest.raises(ValueError, match="separate"):
        stage.execute(item)
    item.initial = tmp_path / "initial"
    item.initial.mkdir()
    with pytest.raises(ValueError, match="unused"):
        stage.execute(item)


def test_failed_preflight_creates_no_stages(tmp_path, monkeypatch):
    item = args(tmp_path)
    item.stage = True
    item.initial, item.final = tmp_path / "initial", tmp_path / "final"
    monkeypatch.setenv("STORE_CP314_NATIVE_STAGE_AUTHORIZED", "1")
    monkeypatch.setattr(stage, "preflight", Mock(side_effect=ValueError("bad input")))
    with pytest.raises(ValueError, match="bad input"):
        stage.execute(item)
    assert not item.initial.exists() and not item.final.exists()
