from unittest.mock import Mock
from zipfile import ZipFile

import cp314_pack_only as gate
import pytest


def manifest(app="rl", version="1.1.6.0", route="app-local"):
    name = gate.APP[app][0]
    dep = (
        f'<PackageDependency Name="{gate.VCLIBS}" Publisher="{gate.MS_PUBLISHER}" MinVersion="14.0.33728.0"/>'
        if route == "vclibs"
        else ""
    )
    return f'''<Package xmlns="{gate.F[1:-1]}"
        xmlns:uap10="{gate.UAP10[1:-1]}" xmlns:rescap="{gate.RESCAP[1:-1]}">
      <Identity Name="Alejandro-Mata-Ali.{name}" Publisher="{gate.PUBLISHER}"
        Version="{version}" ProcessorArchitecture="x64"/>
      <Dependencies><TargetDeviceFamily Name="Windows.Desktop" MinVersion="10.0.19041.0"/>{dep}</Dependencies>
      <Applications><Application Id="App" Executable="{name}.exe" uap10:RuntimeBehavior="win32App" uap10:TrustLevel="mediumIL"/></Applications>
      <Capabilities><rescap:Capability Name="runFullTrust"/></Capabilities>
    </Package>'''.encode()


@pytest.fixture
def prepared(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    raw.mkdir()
    ref = tmp_path / "reference"
    ref.mkdir()
    notice = b"synthetic notice bytes\r\n"
    (ref / "openblas-win-amd64-LICENSE.txt").write_bytes(notice)
    reference = {}
    for abi in ("ilp64", "lp64"):
        payload = abi.encode()
        path = raw / "_internal" / f"openblas-{abi}.dll"
        path.parent.mkdir(exist_ok=True)
        path.write_bytes(payload)
        reference[abi] = {
            "consumer_wheel": {"dll_member": path.name},
            "reference_wheel": {
                "filename": abi + ".whl",
                "sha256": "a" * 64,
                "dll_sha256": gate.sha(payload),
                "dll_bytes": len(payload),
            },
        }
    (ref / "source-and-notice-evidence.json").write_bytes(gate.json_bytes(reference))
    monkeypatch.setattr(gate, "REFERENCE", ref)
    monkeypatch.setattr(gate, "NOTICE_SHA", gate.sha(notice))
    (raw / "RegressionLab.exe").write_bytes(b"synthetic fixture only")
    expected = gate.fingerprint(gate.ledger(raw))
    stage = tmp_path / "stage"
    gate.stage_copy(raw, stage, expected)
    (stage / "AppxManifest.xml").write_bytes(manifest())
    (stage / "Assets").mkdir()
    for name in ("StoreLogo", "Square150x150Logo", "Square44x44Logo"):
        (stage / "Assets" / f"{name}.png").write_bytes(b"synthetic icon")
    return raw, stage, expected


def test_stage_copy_and_review(prepared):
    raw, stage, expected = prepared
    report = gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)
    assert report["raw_sha256"] == expected
    assert len(report["change"]) == 7
    assert gate.fingerprint(gate.ledger(raw)) == expected
    assert (stage / "licenses/native/OpenBLAS/ilp64/LICENSE.txt").is_file()
    assert not (raw / "licenses").exists()


def test_refuse_mutated_raw(prepared):
    raw, stage, expected = prepared
    (raw / "RegressionLab.exe").write_bytes(b"changed")
    with pytest.raises(ValueError, match="raw"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)


def test_refuse_notice_or_dll_changes(prepared):
    raw, stage, expected = prepared
    path = stage / "licenses/native/OpenBLAS/lp64/LICENSE.txt"
    path.write_bytes(b"changed")
    with pytest.raises(ValueError, match="license"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)
    (stage / "_internal/openblas-ilp64.dll").write_bytes(b"changed")
    with pytest.raises(ValueError, match="DLL bytes"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)


def test_stage_refuses_nested_destination(prepared):
    raw, _, expected = prepared
    with pytest.raises(ValueError, match="separate"):
        gate.stage_copy(raw, raw / "nested", expected)


def test_ledger_refuses_link_and_windows_names(tmp_path):
    payload = tmp_path / "payload"
    payload.mkdir()
    (payload / "file").write_bytes(b"model")
    (payload / "link").symlink_to(payload / "file")
    with pytest.raises(ValueError, match="Linked"):
        gate.ledger(payload)
    assert not gate.safe_path("a/../file")
    assert not gate.safe_path("a/CON.txt")
    assert not gate.safe_path("a/file:stream")


def test_manifest_routes():
    gate.validate_manifest(manifest(), "rl", "1.1.6.0", "app-local")
    gate.validate_manifest(
        manifest("dl", "1.0.3.0", "vclibs"), "dl", "1.0.3.0", "vclibs"
    )
    with pytest.raises(ValueError, match="identity"):
        gate.validate_manifest(manifest(), "dl", "1.0.3.0", "app-local")
    with pytest.raises(ValueError, match="monotonically"):
        gate.validate_manifest(manifest(), "rl", "1.1.5.0", "app-local")
    with pytest.raises(ValueError, match="activation"):
        gate.validate_manifest(
            manifest().replace(b"mediumIL", b"appContainer"),
            "rl",
            "1.1.6.0",
            "app-local",
        )
    with pytest.raises(ValueError, match="dependency"):
        gate.validate_manifest(manifest(route="vclibs"), "rl", "1.1.6.0", "app-local")


def test_archive_fixture_exact_bytes(tmp_path):
    # This is an ordinary synthetic ZIP, not an actual app/MSIX construction.
    expected = {"a.txt": {"bytes": 2, "sha256": gate.sha(b"ok")}}
    archive = tmp_path / "fixture.zip"
    with ZipFile(archive, "w") as file:
        file.writestr("a.txt", b"ok")
        for name in gate.METADATA:
            file.writestr(name, b"fixture")
    gate.verify_archive(archive, expected)
    with ZipFile(archive, "a") as file:
        file.writestr("unexpected.txt", b"extra")
    with pytest.raises(ValueError, match="Unreviewed"):
        gate.verify_archive(archive, expected)


def test_refuse_pack_without_authorization(prepared, tmp_path, monkeypatch):
    raw, stage, expected = prepared
    monkeypatch.delenv("STORE_CP314_PACK_AUTHORIZED", raising=False)
    run = Mock()
    monkeypatch.setattr(gate.subprocess, "run", run)
    with pytest.raises(ValueError, match="authorization"):
        gate.pack(
            raw,
            stage,
            tmp_path / "out",
            "rl",
            "1.1.6.0",
            "app-local",
            expected,
            "0" * 64,
            tmp_path / "MakeAppx.exe",
            "0" * 64,
        )
    run.assert_not_called()


def test_pack_validates_before_single_mocked_sdk_call(prepared, tmp_path, monkeypatch):
    raw, stage, expected = prepared
    sdk = tmp_path / "MakeAppx.exe"
    sdk.write_bytes(b"NOT an executable")
    monkeypatch.setattr(gate, "require_pack_host", lambda: None)
    run = Mock(side_effect=RuntimeError("simulated SDK stop"))
    monkeypatch.setattr(gate.subprocess, "run", run)
    args = raw, stage, tmp_path / "out", "rl", "1.1.6.0", "app-local", expected
    with pytest.raises(ValueError, match="final stage"):
        gate.pack(*args, "0" * 64, sdk, gate.file_sha(sdk))
    run.assert_not_called()
    actual = gate.fingerprint(gate.ledger(stage))
    with pytest.raises(RuntimeError, match="simulated SDK"):
        gate.pack(*args, actual, sdk, gate.file_sha(sdk))
    run.assert_called_once()
    assert run.call_args.args[0][1] == "pack"
