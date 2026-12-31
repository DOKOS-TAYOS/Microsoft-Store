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


def test_stage_only_metadata_subprocess_and_final_review(tmp_path, monkeypatch):
    item = args(tmp_path)
    item.stage = True
    item.initial, item.final = tmp_path / "initial", tmp_path / "final"
    monkeypatch.setenv("STORE_CP314_NATIVE_STAGE_AUTHORIZED", "1")
    monkeypatch.setattr(
        stage, "preflight", Mock(return_value=({"version": "1.1.0.0"}, {}, {}))
    )
    item.initial.parent.mkdir(exist_ok=True)
    copy = Mock(side_effect=lambda *unused: item.initial.mkdir())
    monkeypatch.setattr(stage.gate, "stage_copy", copy)
    monkeypatch.setattr(stage, "add_notices", Mock())

    def metadata(*a, **kw):
        (item.initial / "AppxManifest.xml").write_bytes(b"synthetic")

    run = Mock(side_effect=metadata)
    monkeypatch.setattr(stage.subprocess, "run", run)
    monkeypatch.setattr(stage.gate, "ledger", Mock(return_value={}))
    monkeypatch.setattr(stage, "review_notices", Mock())
    monkeypatch.setattr(stage.gate, "validate_manifest", Mock())
    native = Mock(return_value={"normalized_stage_sha256": "c" * 64})
    monkeypatch.setattr(stage.native, "stage", native)
    monkeypatch.setattr(stage.gate, "review", Mock(return_value={"stage": {}}))
    exclusions = Mock(return_value={"assessment": "NOT_FOUND"})
    monkeypatch.setattr(stage.gate, "require_exclusions", exclusions)
    result = stage.execute(item)
    copy.assert_called_once()
    native.assert_called_once()
    run.assert_called_once()
    assert run.call_args.args[0][-2:] == [
        "--stage-metadata",
        str(item.initial.resolve()),
    ]
    assert run.call_args.kwargs["env"]["STORE_CP314_PACK_AUTHORIZED"] == "0"
    assert run.call_args.kwargs["stdout"] is stage.sys.stderr
    exclusions.assert_called_once()
    assert result["stage_review"]["final_exclusions"]["assessment"] == "NOT_FOUND"
