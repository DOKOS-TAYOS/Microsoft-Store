"""Recovery and pre-freeze guard fixture tests; no freeze or app execution."""

import json
from unittest.mock import Mock

import private_candidate_preflight as guard
import pytest
from cp314_pack_only import fingerprint, ledger


def test_recovery_adds_only_notices(tmp_path):
    raw, notices, recovered = (tmp_path / name for name in ("raw", "notices", "copy"))
    (raw / "licenses").mkdir(parents=True)
    (raw / "app.exe").write_bytes(b"synthetic")
    (raw / "licenses/NOTICE").write_bytes(b"original")
    (notices / "licenses").mkdir(parents=True)
    (notices / "licenses/NOTICE").write_bytes(b"original")
    (notices / "licenses/additional.txt").write_bytes(b"new")
    before = ledger(raw)
    result = guard.copy_recovered(raw, recovered, notices, fingerprint(before))
    assert result["added"] == ["licenses/additional.txt"]
    assert ledger(raw) == before
    assert (recovered / "app.exe").read_bytes() == b"synthetic"
    assert result["recovered_sha256"] == fingerprint(ledger(recovered))


def test_recovery_refuses_raw_mismatch(tmp_path):
    raw, notices, recovered = (tmp_path / name for name in ("raw", "notices", "copy"))
    raw.mkdir()
    (raw / "app.exe").write_bytes(b"synthetic")
    notices.mkdir()
    (notices / "notice.txt").write_bytes(b"new")
    with pytest.raises(ValueError, match="raw"):
        guard.copy_recovered(raw, recovered, notices, "0" * 64)
    assert not recovered.exists()


def test_preserve_existing_notice_case_and_bytes(tmp_path):
    old = tmp_path / "licenses/dependencies/Example/a.txt"
    old.parent.mkdir(parents=True)
    old.write_bytes(b"existing")
    guard.add_notices(tmp_path, {"licenses/dependencies/example/a.txt": b"existing"})
    assert len(ledger(tmp_path)) == 1
    with pytest.raises(ValueError, match="Conflicting"):
        guard.add_notices(tmp_path, {"licenses/dependencies/example/a.txt": b"changed"})


def test_missing_local_metadata_rejected(tmp_path, monkeypatch):
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname="regressionlab"\nversion="1.2.0"\n', encoding="utf-8"
    )
    monkeypatch.setattr(guard, "ROOT", tmp_path)
    for group in ("rl", "tools"):
        lock = tmp_path / f"{group}-evidence/requirements.lock.txt"
        lock.parent.mkdir()
        lock.write_text(f"{group}==1 --hash=sha256:{'a' * 64}\n", encoding="utf-8")

    def dist(name, version):
        return Mock(metadata={"Name": name}, version=version)

    distributions = [dist("rl", "1"), dist("tools", "1")]
    monkeypatch.setattr(guard.md, "distributions", lambda: distributions)
    with pytest.raises(ValueError, match="regressionlab"):
        guard.require_metadata("rl", tmp_path)
    local = dist("regressionlab", "1.2.0")
    local.read_text.return_value = json.dumps(
        {"url": tmp_path.as_uri(), "dir_info": {}}
    )
    distributions.append(local)
    monkeypatch.setattr(guard.md, "distribution", lambda _: local)
    guard.require_metadata("rl", tmp_path)
    local.read_text.return_value = '{"url": "file:///wrong"}'
    with pytest.raises(ValueError, match="exact non-editable"):
        guard.require_metadata("rl", tmp_path)


def test_launch_guard_and_attempt_record(tmp_path, monkeypatch):
    source, runtime = tmp_path / "source", tmp_path / "runtime"
    source.mkdir()
    runtime.mkdir()
    record = tmp_path / "attempt.txt"
    run = Mock(return_value=Mock(returncode=1))
    monkeypatch.setattr(guard.subprocess, "run", run)
    monkeypatch.delenv("STORE_CP314_CONSTRUCTION_AUTHORIZED", raising=False)
    with pytest.raises(ValueError, match="authorization"):
        guard.launch_once(source, runtime, record)
    run.assert_not_called()
    monkeypatch.setenv("STORE_CP314_CONSTRUCTION_AUTHORIZED", "1")
    assert guard.launch_once(source, runtime, record) == 1
    run.assert_called_once()
    assert run.call_args.args[0][-1] == "--freeze-only"
    assert (
        run.call_args.kwargs["env"]["STORE_CP314_NOTICE_PREVIEW_SHA256"]
        == guard.RUNTIME_PREVIEW_SHA
    )
    assert "RETURN_CODE=1" in record.read_text()
    with pytest.raises(FileExistsError):
        guard.launch_once(source, runtime, record)
    run.assert_called_once()


def test_historical_recovery_refused_by_new_recipe(tmp_path, monkeypatch):
    import sys

    monkeypatch.setattr(
        guard, "check_source", lambda *_: {"proposed_store_version": "1.1.1.0"}
    )
    prepare = Mock()
    monkeypatch.setattr(guard, "prepared_notices", prepare)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "guard",
            "--app",
            "dl",
            "--source",
            str(tmp_path),
            "--runtime-preview",
            str(tmp_path),
            "--wheel-preview",
            str(tmp_path),
            "--raw",
            str(tmp_path),
            "--raw-sha256",
            "0" * 64,
            "--entry-sha256",
            "0" * 64,
            "--recover-to",
            str(tmp_path / "new"),
        ],
    )
    with pytest.raises(SystemExit) as exc:
        guard.main()
    assert exc.value.code == 2
    prepare.assert_not_called()
    assert not (tmp_path / "new").exists()
