"""Draft RL/DL app-local CRT stage only; no freezer, MSIX, signing or upload.

Reuse the repository's guarded normalization primitives, not their legacy
repacking CLI. This route remains conditional on reviewed rights and
actual win32App suitability; do not invoke on existing Store installations.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

from cp314_pack_only import (
    APP,
    fingerprint,
    json_bytes,
    ledger,
    plain,
    require_hash,
    separate,
    validate_manifest,
)

ROOT = Path(__file__).resolve().parent
REFERENCE = ROOT / "windows-redist-reference.json"
ALIAS_REFERENCE = ROOT / "crt-alias-requirements.json"
VERSION = [14, 52, 37029, 0]


def native_tools():
    """Only import the reviewed existing Store primitives, never their CLI."""
    sys.path.insert(0, str(ROOT.parents[1] / "scripts"))
    from inspect_vclibs import canonical, inspect_pe, wheel_loader_references
    from probe_win32_runtime import normalize
    from runtime_review import NOTICE, modification_notice
    from system_runtime import remove_system_copies

    return (
        canonical,
        inspect_pe,
        wheel_loader_references,
        normalize,
        NOTICE,
        modification_notice,
        remove_system_copies,
    )


def check_provider(redist: Path, inspect_pe, reference: dict) -> dict:
    """Check all exact owner-reported provider bytes and current PE metadata."""
    plain(redist, directory=True)
    expected = reference["files"]
    dlls = {p.name: p for p in redist.iterdir() if p.suffix.lower() == ".dll"}
    if set(dlls) != set(expected):
        raise ValueError("REDIST DLL roster differs from reviewed reference")
    result = {}
    from cp314_pack_only import file_sha

    for name, path in sorted(dlls.items()):
        plain(path)
        require_hash(file_sha(path), expected[name], name)
        info = inspect_pe(path.read_bytes(), exports=True)
        if info["machine"] != 0x8664 or info["version"] != VERSION:
            raise ValueError(f"Incorrect REDIST architecture/version: {name}")
        if name == "msvcp140.dll" and not set(
            reference["msvcp140_required_alias_symbols"]
        ) <= set(info["exports"]):
            raise ValueError("REDIST missing reviewed alias symbols")
        result[name] = {"sha256": expected[name], "version": VERSION}
    return result


def check_alias_input(files: dict, app: str, canonical, reference: dict) -> dict:
    alias = reference["alias"]
    providers = []
    matches = {}
    for path, row in files.items():
        name = Path(path).name.casefold()
        crt = canonical(name)
        if not crt or crt == name:
            continue
        if name != alias:
            raise ValueError(f"Unexpected CRT alias: {path}")
        permitted = [
            p["sha256"]
            for p in reference["providers"]
            if app == "rl" or p["wheel"].startswith("numpy-")
        ]
        if row["sha256"] not in permitted:
            raise ValueError(f"Unexpected aliased provider bytes: {path}")
        providers.append(path)
    if len(providers) > (2 if app == "rl" else 1):
        raise ValueError("Unexpected number of aliased provider copies")
    if not providers:
        raise ValueError(
            "Reviewed alias absent; re-evaluate actual stage, do not normalize blindly"
        )
    expected = {
        row["member"]: row["sha256"]
        for row in reference["literal_members"]
        if row["classification"] == "pe-consumer"
        and (app == "rl" or row["wheel"].startswith("numpy-"))
    }
    for member, digest in expected.items():
        paths = [p for p in files if p.endswith("/" + member) or p == member]
        if len(paths) != 1 or files[paths[0]]["sha256"] != digest:
            raise ValueError(
                f"Consumer absent or differs from reviewed wheel: {member}"
            )
        matches[paths[0]] = digest
    return matches


def stage(
    source: Path,
    destination: Path,
    redist: Path,
    app: str,
    version: str,
    expected_stage: str,
) -> dict:
    if os.environ.get("STORE_CP314_NATIVE_STAGE_AUTHORIZED") != "1":
        raise ValueError(
            "Separate explicit private native staging authorization required"
        )
    # Same conventional Windows runtime check as the packaging gate, without setting
    # or requiring its separate pack authorization variable.
    import platform
    import struct
    import sysconfig

    if (
        sys.platform != "win32"
        or platform.python_implementation() != "CPython"
        or sys.version_info[:3] != (3, 14, 11)
        or sys.version_info.releaselevel != "final"
        or struct.calcsize("P") != 8
        or platform.machine().lower() not in ("amd64", "x86_64")
        or sysconfig.get_config_var("Py_GIL_DISABLED")
    ):
        raise ValueError("Reviewed conventional Windows x64 CP314.11 required")
    separate(source, destination, redist)
    original = ledger(source)
    require_hash(fingerprint(original), expected_stage, "source stage")
    manifest = (source / "AppxManifest.xml").read_bytes()
    validate_manifest(manifest, app, version, "app-local")
    if "licenses/native/OpenBLAS/ATTRIBUTION.json" not in original:
        raise ValueError("Use the reviewed independent staging path first")
    canonical, inspect_pe, loader, normalize, notice_path, notice, remove_system = (
        native_tools()
    )
    provider = json.loads(REFERENCE.read_bytes())["provider"]
    checked = check_provider(redist, inspect_pe, provider)
    expected_consumers = check_alias_input(
        original, app, canonical, json.loads(ALIAS_REFERENCE.read_bytes())
    )
    if notice_path in original:
        raise ValueError("Refusing to overwrite previous binary modification notice")
    shutil.copytree(source, destination)
    if ledger(destination) != original or ledger(source) != original:
        raise ValueError("Stage copy differs before normalization")
    report = normalize(destination, redist)
    edited = {row["path"]: row["before"] for row in report["edited_consumers"]}
    if edited != expected_consumers:
        raise ValueError("Actual consumer edits differ from exact reviewed wheel set")
    # Do not publish host paths, and ensure the actual copied providers match
    # the exact inspected Microsoft REDIST reference.
    for row in report["runtime"]:
        name = row["name"]
        if (
            name not in checked
            or row["sha256"] != checked[name]["sha256"]
            or row["version"] != VERSION
        ):
            raise ValueError("Normalized provider differs from reviewed bytes")
        row.pop("source", None)
    if not report["runtime"]:
        raise ValueError("Missing selected CRT")
    report["system_runtime"] = remove_system(destination, manifest, check_loader=loader)
    path = destination / notice_path
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as file:
        file.write(notice(report))
    final = ledger(destination)
    if ledger(source) != original:
        raise ValueError("Original stage changed")
    for row in report["runtime"]:
        name = row["name"]
        matches = [p for p in final if Path(p).name.casefold() == name.casefold()]
        if (
            matches != [f"_internal/{name}"]
            or final[matches[0]]["sha256"] != row["sha256"]
        ):
            raise ValueError(f"Missing, duplicate or changed official REDIST: {name}")
    for path in final:
        name = Path(path).name.casefold()
        if canonical(name) and canonical(name) != name:
            raise ValueError("Alias still present after normalization")
    allowed = (
        set(edited)
        | {p for p in original if canonical(Path(p).name)}
        | {f"_internal/{row['name']}" for row in report["runtime"]}
        | {row["path"] for row in report["system_runtime"]["removed"]}
        | {notice_path}
    )
    changed = {
        p for p in original.keys() | final.keys() if original.get(p) != final.get(p)
    }
    if changed - allowed:
        raise ValueError(f"Unexpected stage changes: {sorted(changed - allowed)}")
    report.update(
        {
            "scope": "private staged CRT adjustment only; not ABI, minimum-OS or rights clearance",
            "original_stage_sha256": expected_stage,
            "normalized_stage_sha256": fingerprint(final),
            "app": app,
            "version": version,
        }
    )
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--redist", type=Path, required=True)
    parser.add_argument("--app", choices=APP, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--stage-sha256", required=True)
    args = parser.parse_args()
    result = stage(
        args.source,
        args.destination,
        args.redist,
        args.app,
        args.version,
        args.stage_sha256,
    )
    print(json_bytes(result).decode("utf-8"), end="")


if __name__ == "__main__":
    main()
