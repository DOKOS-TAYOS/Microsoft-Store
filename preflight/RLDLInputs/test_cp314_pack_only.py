from unittest.mock import Mock
from zipfile import ZipFile

import cp314_pack_only as gate
import pytest
import verify_release_notices as notices
import verify_stage_delta as delta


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
            "source": {
                "commit": "1" * 40,
                "git_tree": "2" * 40,
                "archive_sha256": "3" * 64,
            },
            "wrapper": {
                "commit": "4" * 40,
                "git_tree": "5" * 40,
                "archive_sha256": "6" * 64,
                "gitlinks": [
                    {
                        "path": "OpenBLAS",
                        "mode": "160000",
                        "type": "commit",
                        "sha": "1" * 40,
                    }
                ],
            },
            "source_archive_url": "https://codeload.github.com/OpenMathLib/OpenBLAS/tar.gz/"
            + "1" * 40,
            "wrapper_archive_url": "https://codeload.github.com/MacPython/openblas-libs/tar.gz/"
            + "4" * 40,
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
    supplemental = {
        path: f"synthetic {path}".encode() for path in gate.COMPILER_NOTICES
    }
    for path, content in supplemental.items():
        target = ref / "compiler-notices" / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    monkeypatch.setattr(
        gate, "COMPILER_NOTICES", {p: gate.sha(c) for p, c in supplemental.items()}
    )
    crt = {"msvcp140.dll": b"synthetic msvcp", "vcruntime140.dll": b"synthetic runtime"}
    crt_ref = ref / "crt.json"
    crt_ref.write_bytes(
        gate.json_bytes(
            {"provider": {"files": {p: gate.sha(c) for p, c in crt.items()}}}
        )
    )
    monkeypatch.setattr(gate, "CRT_REFERENCE", crt_ref)
    (raw / "RegressionLab.exe").write_bytes(b"synthetic fixture only")
    # Synthetic project and wheel notice references exercise the real gate.
    root = tmp_path / "notice-reference"
    spec = root / "integrated/RegressionLab/source.json"
    spec.parent.mkdir(parents=True)
    (raw / "licenses/runtime").mkdir(parents=True)
    (raw / "licenses/dependencies/PyInstaller").mkdir(parents=True)
    project = {}
    for name in ("LICENSE", "NOTICE", "THIRD_PARTY_LICENSES.md"):
        content = name.encode()
        project[name] = gate.sha(content)
        (raw / "licenses" / name).write_bytes(content)
    spec.write_bytes(
        gate.json_bytes(
            {
                "proposed_store_version": "1.1.6.0",
                "project_notice_sha256": project,
            }
        )
    )
    runtime = b"synthetic runtime notice"
    (raw / "licenses/runtime/LICENSE").write_bytes(runtime)
    index = gate.json_bytes(
        {
            "status": "NOT_APPROVED_FOR_BUILD",
            "files": [
                {"path": "LICENSE", "sha256": gate.sha(runtime), "bytes": len(runtime)}
            ],
        }
    )
    (raw / "licenses/runtime/REFERENCE_INDEX.json").write_bytes(index)
    wheel = b"synthetic wheel notice"
    (raw / "licenses/dependencies/PyInstaller/COPYING.txt").write_bytes(wheel)
    (root / "wheel-notice-gate.json").write_bytes(
        gate.json_bytes(
            {
                "status": "REFERENCE_NOT_CLEARANCE",
                "wheel_notice_preview_sha256": notices.WHEEL_PREVIEW_SHA,
                "groups": {
                    "rl": [],
                    "tools": [
                        {
                            "name": "pyinstaller",
                            "notices": [
                                {
                                    "member": "COPYING.txt",
                                    "sha256": gate.sha(wheel),
                                    "bytes": len(wheel),
                                }
                            ],
                        }
                    ],
                },
            }
        )
    )
    monkeypatch.setattr(notices, "ROOT", root)
    monkeypatch.setattr(notices, "RUNTIME_PREVIEW_SHA", gate.sha(index))
    monkeypatch.setattr(
        notices, "WHEEL_GATE_SHA", gate.file_sha(root / "wheel-notice-gate.json")
    )
    consumer_records = []
    for i, wheel_name in enumerate(
        ("numpy-fixture.whl", "numpy-fixture.whl", "pandas-fixture.whl")
    ):
        path = f"_internal/consumer_{i}.pyd"
        before, after = b"before", b"after!"
        (raw / path).write_bytes(before)
        consumer_records.append(
            {
                "wheel": wheel_name,
                "member": f"consumer_{i}.pyd",
                "bytes": len(before),
                "preimage_sha256": gate.sha(before),
                "expected_postimage_sha256": gate.sha(after),
            }
        )
    alias = "msvcp140-" + "0" * 32 + ".dll"
    alias_path = raw / "_internal" / alias
    alias_path.write_bytes(b"synthetic alias")
    (ref / "windows-redist-reference.json").write_bytes(crt_ref.read_bytes())
    (ref / "crt-alias-requirements.json").write_bytes(
        gate.json_bytes(
            {
                "alias": alias,
                "providers": [
                    {
                        "wheel": "numpy-fixture.whl",
                        "sha256": gate.sha(alias_path.read_bytes()),
                    }
                ],
            }
        )
    )
    monkeypatch.setattr(delta, "ROOT", ref)
    monkeypatch.setattr(
        delta, "reference", lambda: {"records": consumer_records, "alias": alias}
    )
    # The import locates the actual system allowlist from the repository.
    monkeypatch.syspath_prepend(
        str(gate.Path(__file__).resolve().parents[2] / "scripts")
    )
    expected = gate.fingerprint(gate.ledger(raw))
    stage = tmp_path / "stage"
    gate.stage_copy(raw, stage, expected)
    for i in range(3):
        (stage / "_internal" / f"consumer_{i}.pyd").write_bytes(b"after!")
    (stage / "_internal" / alias).unlink()
    (stage / delta.MODIFICATION_NOTICE).write_bytes(b"fixture binary notice")
    for name, content in crt.items():
        (stage / "_internal" / name).write_bytes(content)
    (stage / "AppxManifest.xml").write_bytes(manifest())
    (stage / "Assets").mkdir()
    for name in ("StoreLogo", "Square150x150Logo", "Square44x44Logo"):
        (stage / "Assets" / f"{name}.png").write_bytes(b"synthetic icon")
    return raw, stage, expected


def test_stage_copy_and_review(prepared):
    raw, stage, expected = prepared
    report = gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)
    assert report["raw_sha256"] == expected
    assert len(report["change"]) == 20
    assert len(report["openblas_compiler_notice_files"]) == 5
    assert set(report["official_app_local_crt"]) == {"msvcp140.dll", "vcruntime140.dll"}
    assert gate.fingerprint(gate.ledger(raw)) == expected
    assert (stage / "licenses/native/OpenBLAS/ilp64/LICENSE.txt").is_file()
    assert not (raw / "licenses/native/OpenBLAS").exists()
    text = (stage / "licenses/native/OpenBLAS/SOURCE_REFERENCES.md").read_text()
    assert "https://codeload.github.com/OpenMathLib/OpenBLAS/tar.gz/" + "1" * 40 in text
    assert "3" * 64 in text and "6" * 64 in text
    assert "not a representation of complete corresponding" in text
    assert "gcc-10.3.0.tar.xz SHA-256: " in text
    assert "acc9b9d9eb63a13d8122cbac4882eb5f4ee2f679" in text
    assert "c5344cc8c7e310ee4eee513b2381af2e75d65cb9" in text
    assert "not an attested" in text
    assert report["notice_review"]["project_files"] == 3
    assert report["notice_review"]["wheel_notice_files"]["tools"] == 1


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


def test_refuse_missing_or_changed_openblas_source_references(prepared):
    raw, stage, expected = prepared
    reference = stage / "licenses/native/OpenBLAS/SOURCE_REFERENCES.md"
    reference.write_text("changed")
    with pytest.raises(ValueError, match="source references"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)
    reference.unlink()
    with pytest.raises(ValueError, match="source references"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)


def test_refuse_nonimmutable_source_reference(prepared):
    raw, _, _ = prepared
    path = gate.REFERENCE / "source-and-notice-evidence.json"
    import json

    data = json.loads(path.read_bytes())
    data["lp64"]["source_archive_url"] = (
        "https://github.com/OpenMathLib/OpenBLAS/archive/main.tar.gz"
    )
    path.write_bytes(gate.json_bytes(data))
    with pytest.raises(ValueError, match="source reference"):
        gate.openblas_notice_rows(gate.ledger(raw))


def test_refuse_mismatched_openblas_wrapper_gitlink(prepared):
    import json

    raw, _, _ = prepared
    path = gate.REFERENCE / "source-and-notice-evidence.json"
    data = json.loads(path.read_bytes())
    data["lp64"]["wrapper"]["gitlinks"][0]["sha"] = "0" * 40
    path.write_bytes(gate.json_bytes(data))
    with pytest.raises(ValueError, match="gitlink"):
        gate.openblas_notice_rows(gate.ledger(raw))


def test_stage_refuses_nested_destination(prepared):
    raw, _, expected = prepared
    with pytest.raises(ValueError, match="separate"):
        gate.stage_copy(raw, raw / "nested", expected)


def test_ledger_refuses_link(tmp_path):
    payload = tmp_path / "payload"
    payload.mkdir()
    (payload / "file").write_bytes(b"model")
    try:
        (payload / "link").symlink_to(payload / "file")
    except OSError as exc:
        if getattr(exc, "winerror", None) == 1314:
            pytest.skip("Windows symlink creation requires a privilege unavailable here")
        raise
    with pytest.raises(ValueError, match="Linked"):
        gate.ledger(payload)


def test_plain_rejects_windows_reparse_attribute():
    # Exercise the actual guard even when Windows cannot create a symlink.
    path = Mock()
    path.lstat.return_value = Mock(st_file_attributes=0x400, st_mode=0o100644)
    with pytest.raises(ValueError, match="Linked"):
        gate.plain(path)


def test_ledger_refuses_windows_names():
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


def test_manifest_broker_worker():
    previous = manifest("dl", "1.1.0.0")
    with pytest.raises(ValueError, match="activation"):
        gate.validate_manifest(previous, "dl", "1.1.0.0", "app-local")
    worker = (
        '<Application Id="CalculationWorker" Executable="DifferentialLab.exe" '
        'uap10:RuntimeBehavior="win32App" uap10:TrustLevel="mediumIL">'
        f'<VisualElements xmlns="{gate.UAP[1:-1]}" AppListEntry="none"/>'
        "</Application>"
    ).encode()
    corrected = previous.replace(b"</Applications>", worker + b"</Applications>")
    gate.validate_manifest(corrected, "dl", "1.1.0.0", "app-local")
    for modified in (
        corrected.replace(b'AppListEntry="none"', b'AppListEntry="default"'),
        corrected.replace(b'Id="CalculationWorker"', b'Id="UnexpectedWorker"'),
        corrected.replace(b'Executable="DifferentialLab.exe"', b'Executable="Other.exe"'),
        corrected.replace(b"</Applications>", worker + b"</Applications>"),
    ):
        with pytest.raises(ValueError, match="activation"):
            gate.validate_manifest(modified, "dl", "1.1.0.0", "app-local")
    rl = manifest("rl", "1.2.0.0")
    gate.validate_manifest(rl, "rl", "1.2.0.0", "app-local")
    with pytest.raises(ValueError, match="activation"):
        gate.validate_manifest(
            rl.replace(b"</Applications>", worker + b"</Applications>"),
            "rl",
            "1.2.0.0",
            "app-local",
        )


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


@pytest.mark.parametrize("stored", ["tz/GMT%2B0", "tz/GMT%2b0", "tz/GMT+0"])
def test_archive_sdk_encoded_plus(tmp_path, stored):
    expected = {"tz/GMT+0": {"bytes": 2, "sha256": gate.sha(b"ok")}}
    archive = tmp_path / "fixture.zip"
    with ZipFile(archive, "w") as file:
        file.writestr(stored, b"ok")
        for name in gate.METADATA:
            file.writestr(name, b"fixture")
    gate.verify_archive(archive, expected)


@pytest.mark.parametrize(
    "stored",
    [
        "tz/GMT%252B0",
        "tz%2FGMT%2B0",
        "tz%5cGMT%2B0",
        "%2e%2e/GMT%2B0",
        "tz/GMT%200",
        "tz/GMT%2",
        "tz/../GMT+0",
        "tz/GMT%00%2B0",
    ],
)
def test_archive_refuses_unreviewed_escapes(tmp_path, stored):
    archive = tmp_path / "fixture.zip"
    with ZipFile(archive, "w") as file:
        file.writestr(stored, b"ok")
    with pytest.raises(ValueError, match="unsafe archive path"):
        gate.verify_archive(archive, {})


@pytest.mark.parametrize("duplicate", ["tz/GMT+0", "tz/gmt%2b0", "tz/GMT%2b0"])
def test_archive_refuses_decoded_collisions(tmp_path, duplicate):
    expected = {"tz/GMT+0": {"bytes": 2, "sha256": gate.sha(b"ok")}}
    archive = tmp_path / "fixture.zip"
    with ZipFile(archive, "w") as file:
        file.writestr("tz/GMT%2B0", b"ok")
        file.writestr(duplicate, b"ok")
        for name in gate.METADATA:
            file.writestr(name, b"fixture")
    with pytest.raises(ValueError, match="duplicate"):
        gate.verify_archive(archive, expected)


@pytest.mark.parametrize("failure", ["wrong-bytes", "missing", "signed", "wrong-case"])
def test_archive_decoding_does_not_weaken_payload_checks(tmp_path, failure):
    expected = {"tz/GMT+0": {"bytes": 2, "sha256": gate.sha(b"ok")}}
    archive = tmp_path / "fixture.zip"
    with ZipFile(archive, "w") as file:
        if failure != "missing":
            name = "tz/gmt%2B0" if failure == "wrong-case" else "tz/GMT%2B0"
            file.writestr(name, b"no" if failure == "wrong-bytes" else b"ok")
        for name in gate.METADATA:
            file.writestr(name, b"fixture")
        if failure == "signed":
            file.writestr("AppxSignature.p7x", b"signature")
    with pytest.raises(ValueError):
        gate.verify_archive(archive, expected)


def test_review_existing_package_without_pack(prepared, tmp_path, monkeypatch):
    raw, stage, expected = prepared
    package = tmp_path / "fixture.msix"
    report_path = tmp_path / "review.json"
    files = gate.ledger(stage)
    with ZipFile(package, "w") as file:
        for path in files:
            file.write(stage / path, path)
        for name in gate.METADATA:
            file.writestr(name, b"fixture")
    package_sha = gate.file_sha(package)
    exclusions = Mock(return_value={"assessment": "NOT_FOUND"})
    monkeypatch.setattr(gate, "require_exclusions", exclusions)
    run = Mock(side_effect=AssertionError("Must not call SDK"))
    monkeypatch.setattr(gate.subprocess, "run", run)
    monkeypatch.delenv("STORE_CP314_PACK_AUTHORIZED", raising=False)
    args = raw, stage, package, report_path, "rl", "1.1.6.0", "app-local", expected
    with pytest.raises(ValueError, match="existing MSIX"):
        gate.review_package(*args, gate.fingerprint(files), "0" * 64)
    with pytest.raises(ValueError, match="final stage"):
        gate.review_package(*args, "0" * 64, package_sha)
    assert not report_path.exists()
    result = gate.review_package(*args, gate.fingerprint(files), package_sha)
    assert result["operation"] == "review-existing-unsigned-package"
    assert result["makeappx_invoked"] is False
    assert result["package_sha256"] == package_sha == gate.file_sha(package)
    assert result["package_bytes"] == package.stat().st_size
    assert result["raw_sha256"] == gate.fingerprint(gate.ledger(raw))
    assert result["stage"] == gate.ledger(stage)
    assert report_path.read_bytes() == gate.json_bytes(result)
    exclusions.assert_called_once()
    with pytest.raises(ValueError, match="new private report"):
        gate.review_package(*args, gate.fingerprint(files), package_sha)
    run.assert_not_called()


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
    exclusions = Mock(side_effect=ValueError("Final exclusion scan requires review"))
    monkeypatch.setattr(gate, "require_exclusions", exclusions)
    with pytest.raises(ValueError, match="exclusion"):
        gate.pack(*args, actual, sdk, gate.file_sha(sdk))
    run.assert_not_called()
    assert not (tmp_path / "out").exists()
    exclusions.side_effect = None
    exclusions.return_value = {"assessment": "NOT_FOUND"}
    with pytest.raises(RuntimeError, match="simulated SDK"):
        gate.pack(*args, actual, sdk, gate.file_sha(sdk))
    run.assert_called_once()
    assert run.call_args.args[0][1] == "pack"


def test_refuse_missing_project_notice(prepared):
    raw, stage, expected = prepared
    (stage / "licenses/NOTICE").unlink()
    with pytest.raises(ValueError, match="Raw notice was removed"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)


def test_refuse_missing_reviewed_wheel_even_if_absent_from_raw(prepared):
    raw, stage, _ = prepared
    for root in (raw, stage):
        (root / "licenses/dependencies/PyInstaller/COPYING.txt").unlink()
    expected = gate.fingerprint(gate.ledger(raw))
    with pytest.raises(ValueError, match="Missing wheel notice"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)


def test_accept_missing_raw_notice_supplied_as_exact_stage_addition(prepared):
    raw, stage, _ = prepared
    (raw / "licenses/dependencies/PyInstaller/COPYING.txt").unlink()
    expected = gate.fingerprint(gate.ledger(raw))
    report = gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)
    assert report["notice_review"]["wheel_notice_files"]["tools"] == 1


def test_refuse_modified_notice_reference(prepared, monkeypatch):
    raw, stage, expected = prepared
    p = notices.ROOT / "wheel-notice-gate.json"
    p.write_bytes(p.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="reference hash"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)


def test_refuse_compiler_notice_loss_or_substitution(prepared):
    raw, stage, expected = prepared
    relative = next(
        path for path in gate.COMPILER_NOTICES if path.endswith("rwlock.c.LICENSE.txt")
    )
    path = stage / gate.COMPILER_DESTINATION / relative
    before = path.read_bytes()
    path.unlink()
    with pytest.raises(ValueError, match="compiler notice"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)
    path.write_bytes(before + b"changed")
    with pytest.raises(ValueError, match="compiler notice"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)


def test_refuse_changed_compiler_reference_before_staging(prepared, tmp_path):
    raw, _, expected = prepared
    relative = next(iter(gate.COMPILER_NOTICES))
    (gate.REFERENCE / "compiler-notices" / relative).write_bytes(b"changed")
    target = tmp_path / "new-stage"
    with pytest.raises(ValueError, match="Compiler notice"):
        gate.stage_copy(raw, target, expected)
    assert not target.exists()


def test_refuse_final_crt_alias_duplicate_missing_and_substituted(prepared):
    raw, stage, expected = prepared
    local = stage / "_internal" / "msvcp140.dll"
    before = local.read_bytes()
    alias = local.with_name("msvcp140-" + "0" * 32 + ".dll")
    alias.write_bytes(before)
    with pytest.raises(ValueError, match="CRT path or alias"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)
    alias.unlink()
    duplicate = stage / "msvcp140.dll"
    duplicate.write_bytes(before)
    with pytest.raises(ValueError, match="CRT path or alias"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)
    duplicate.unlink()
    local.unlink()
    with pytest.raises(ValueError, match="Missing selected official"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)
    local.write_bytes(b"changed")
    with pytest.raises(ValueError, match="Official CRT"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)
    local.write_bytes(before)
    with pytest.raises(ValueError, match="Unexpected app-local CRT"):
        gate.review_final_crt(gate.ledger(stage), "vclibs")
    assert gate.review_final_crt({}, "vclibs") == {}


def test_refuse_arbitrary_stage_change(prepared):
    raw, stage, expected = prepared
    (stage / "RegressionLab.exe").write_bytes(b"unexpected change")
    with pytest.raises(ValueError, match="Unexpected app-local stage change"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)


def test_refuse_unreviewed_consumer_postimage(prepared):
    raw, stage, expected = prepared
    (stage / "_internal/consumer_0.pyd").write_bytes(b"bad change")
    with pytest.raises(ValueError, match="consumer postimage"):
        gate.review(raw, stage, "rl", "1.1.6.0", "app-local", expected)
