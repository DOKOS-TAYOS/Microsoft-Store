"""Experimental app-local CRT normalization for the Store candidate PR only."""

from __future__ import annotations

import argparse
import csv
import io
import hashlib
import json
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any

import pefile
from inspect_vclibs import canonical, inspect_pe, wheel_loader_references
from runtime_review import NOTICE, modification_notice
from system_runtime import remove_system_copies

FOUNDATION = "http://schemas.microsoft.com/appx/manifest/foundation/windows10"
UAP = "http://schemas.microsoft.com/appx/manifest/uap/windows10"
UAP10 = UAP + "/10"
RESCAP = FOUNDATION + "/restrictedcapabilities"
NATIVE = {".dll", ".pyd", ".exe"}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def replace_name(data: bytearray, offset: int, old: bytes, new: bytes) -> None:
    """Change only an existing NUL-terminated import name, without shifting bytes."""
    if len(new) > len(old) or data[offset:offset + len(old) + 1] != old + b"\0":
        raise ValueError("Import string does not match the expected PE layout")
    data[offset:offset + len(old)] = new.ljust(len(old), b"\0")


def rewrite_imports(data: bytes, aliases: dict[str, str]) -> bytes:
    """Reject signed/bound/delay cases instead of rewriting unknown PE layouts."""
    info = inspect_pe(data)
    selected = [i for i in info["imports"] if i["dll"] in aliases]
    if not selected:
        return data
    if any(i["delay"] for i in selected):
        raise ValueError("Delay-import aliases require a separate implementation")
    pe = pefile.PE(data=data, fast_load=True)
    try:
        for name in ("IMAGE_DIRECTORY_ENTRY_SECURITY", "IMAGE_DIRECTORY_ENTRY_BOUND_IMPORT"):
            index = pefile.DIRECTORY_ENTRY[name]
            if pe.OPTIONAL_HEADER.DATA_DIRECTORY[index].Size:
                raise ValueError(f"Refusing to edit a PE with {name}")
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
        edited = bytearray(data)
        for entry in pe.DIRECTORY_ENTRY_IMPORT:
            old = entry.dll
            target = aliases.get(old.decode("ascii").lower())
            if target:
                if entry.struct.TimeDateStamp:
                    raise ValueError("Refusing to edit a bound import descriptor")
                replace_name(edited, pe.get_offset_from_rva(entry.struct.Name), old, target.encode("ascii"))
        expected = sorted((aliases.get(i["dll"], i["dll"]), i["delay"], tuple(i["symbols"])) for i in info["imports"])
        actual = inspect_pe(bytes(edited))
        if sorted((i["dll"], i["delay"], tuple(i["symbols"])) for i in actual["imports"]) != expected:
            raise ValueError("PE import verification failed")
        return bytes(edited)
    finally:
        pe.close()


def change_manifest(data: bytes) -> bytes:
    for prefix, uri in (("", FOUNDATION), ("uap", UAP), ("uap10", UAP10), ("rescap", RESCAP)):
        ET.register_namespace(prefix, uri)
    root = ET.fromstring(data)
    ns = {"f": FOUNDATION}
    app = root.find("f:Applications/f:Application", ns)
    target = root.find("f:Dependencies/f:TargetDeviceFamily", ns)
    if app is None or app.get("EntryPoint") != "Windows.FullTrustApplication" or target is None:
        raise ValueError("Unexpected activation manifest")
    if tuple(map(int, target.attrib["MinVersion"].split("."))) < (10, 0, 19041, 0):
        raise ValueError("uap10 requires Windows 10 build 19041")
    del app.attrib["EntryPoint"]
    app.set(f"{{{UAP10}}}RuntimeBehavior", "win32App")
    app.set(f"{{{UAP10}}}TrustLevel", "mediumIL")
    root.set("IgnorableNamespaces", " ".join(dict.fromkeys(root.get("IgnorableNamespaces", "").split() + ["uap10"])))
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def record_aliases(path: Path, data: bytes, old: list[Path], aliases: dict[str, str]) -> list[str]:
    """Recognize original wheel inventory rows, not executable loader references."""
    if path.name != "RECORD" or not path.parent.name.endswith(".dist-info"):
        raise ValueError(f"Not wheel inventory metadata: {path}")
    distribution = path.parent.name.split("-", 1)[0].casefold()
    known = {p.relative_to(path.parent.parent).as_posix().casefold()
             for p in old if p.is_relative_to(path.parent.parent)
             and p.parent.name.casefold() == distribution + ".libs"
             and p.name.lower() in aliases}
    matches = []
    if b"\0" in data:
        raise ValueError(f"Unexpected binary data in RECORD: {path}")
    for row in csv.reader(io.StringIO(data.decode("utf-8"), newline=""), strict=True):
        if len(row) != 3:
            raise ValueError(f"Invalid RECORD row: {path}")
        if not any(a in field.casefold() for a in aliases for field in row):
            continue
        if row[0].casefold() not in known or any(a in field.casefold() for a in aliases for field in row[1:]):
            raise ValueError(f"Unrecognized CRT alias in RECORD: {path}: {row[0]}")
        matches.append(row[0])
    if not matches:
        raise ValueError(f"Unrecognized alias encoding in RECORD: {path}")
    return sorted(matches)


def normalize(frozen: Path, redist: Path) -> dict[str, Any]:
    native = sorted(p for p in frozen.rglob("*") if p.is_file() and p.suffix.lower() in NATIVE)
    old = [p for p in native if canonical(p.name)]
    aliases = {p.name.lower(): canonical(p.name) for p in old if p.name.lower() != canonical(p.name)}
    if not old or not aliases:
        raise ValueError("Expected the previously observed CRT files and aliases")
    references = wheel_loader_references(set(aliases))
    if any(i["aliases"] for i in references):
        raise ValueError(f"Wheel loader still references CRT aliases: {references}")
    needed = {canonical(p.name) for p in old}
    requirements: dict[str, set[str]] = {}
    original_versions: dict[str, list[int]] = {}
    changes = []
    edits = {}
    for path in native:
        data = path.read_bytes()
        info = inspect_pe(data)
        name = canonical(path.name)
        if name:
            if info["version"] is None:
                raise ValueError(f"Missing CRT file version: {path}")
            original_versions[name] = max(original_versions.get(name, []), info["version"])
            continue
        for entry in info["imports"]:
            target = canonical(entry["dll"])
            needed.add(target)
            requirements.setdefault(target, set()).update(entry["symbols"])
        edited = rewrite_imports(data, aliases)
        if edited != data:
            edits[path] = edited
            changes.append({"path": path.relative_to(frozen).as_posix(), "before": digest(data), "after": digest(edited)})
    available = {p.name.lower(): p for p in redist.glob("*.dll") if canonical(p.name)}
    chosen = {}
    while needed - chosen.keys():
        name = sorted(needed - chosen.keys())[0]
        if name not in available:
            raise ValueError(f"Missing REDIST DLL: {name}")
        path = available[name]
        data = path.read_bytes()
        info = inspect_pe(data, exports=True)
        if info["machine"] != 34404 or info["version"] is None or info["version"] < original_versions.get(name, []):
            raise ValueError(f"Incompatible REDIST version or architecture: {path}")
        chosen[name] = (path, info, data)
        for entry in info["imports"]:
            target = canonical(entry["dll"])
            if target != entry["dll"]:
                raise ValueError("Official CRT contains an unexpected alias")
            needed.add(target)
            requirements.setdefault(target, set()).update(entry["symbols"])
    for name, symbols in requirements.items():
        missing = symbols - set(chosen[name][1]["exports"])
        if missing:
            raise ValueError(f"Missing REDIST exports for {name}: {sorted(missing)}")
    # Preserve original wheel RECORD metadata as historical provenance only. It is
    # not an inventory of the frozen application; package hashes are recorded separately.
    encodings = [a.encode(enc) for a in aliases for enc in ("ascii", "utf-16le")]
    historical_records = []
    unresolved = []
    for path in sorted(frozen.rglob("*")):
        if not path.is_file() or path in old:
            continue
        data = edits[path] if path in edits else path.read_bytes()
        if not any(a in data.lower() for a in encodings):
            continue
        if path.name == "RECORD" and path.parent.parent == frozen / "_internal" and path.parent.name.endswith(".dist-info"):
            try:
                rows = record_aliases(path, data, old, aliases)
                historical_records.append({"path": path.relative_to(frozen).as_posix(),
                                           "sha256": digest(data), "original_alias_rows": rows})
                continue
            except (ValueError, csv.Error) as exc:
                unresolved.append(str(exc))
                continue
        unresolved.append(path.relative_to(frozen).as_posix())
    if unresolved:
        raise ValueError(f"Unresolved CRT aliases: {unresolved}")
    for path, data in edits.items():
        path.write_bytes(data)
    for path in old:
        path.unlink()
    runtime = []
    for name, (source, info, data) in sorted(chosen.items()):
        target = frozen / "_internal" / source.name
        if target.exists():
            raise ValueError(f"Unexpected destination: {target}")
        shutil.copy2(source, target)
        if target.read_bytes() != data:
            raise ValueError(f"REDIST bytes changed: {target}")
        runtime.append({"name": source.name, "sha256": digest(data), "version": info["version"], "source": str(source)})
    return {"aliases": aliases, "edited_consumers": changes, "runtime": runtime,
            "previous_versions": original_versions, "loader_references": references,
            "historical_wheel_records": historical_records}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--app", required=True, choices=("RegressionLab", "DifferentialLab"))
    parser.add_argument("--redist", type=Path, required=True)
    parser.add_argument("--makeappx", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    package = args.package.resolve()
    frozen = package.parent / args.app
    if not (frozen / f"{args.app}.exe").is_file():
        raise ValueError("Frozen distribution not found next to MSIX")
    report = {"original_sha256": digest(package.read_bytes()), "status": "experimental-only"}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(prefix="win32-probe-") as temp:
            staging = Path(temp) / "stage"
            shutil.copytree(frozen, staging)
            with zipfile.ZipFile(package) as archive:
                for name in archive.namelist():
                    if name.startswith("Assets/") and not name.endswith("/"):
                        archive.extract(name, staging)
                manifest = change_manifest(archive.read("AppxManifest.xml"))
            (staging / "AppxManifest.xml").write_bytes(manifest)
            report.update(normalize(staging, args.redist))
            report["system_runtime"] = remove_system_copies(
                staging, manifest, check_loader=wheel_loader_references
            )
            notice = staging / NOTICE
            notice.parent.mkdir(parents=True, exist_ok=True)
            if notice.exists():
                raise ValueError("Unexpected existing binary modification notice")
            notice.write_bytes(modification_notice(report))
            candidate = Path(temp) / "candidate.msix"
            subprocess.run([str(args.makeappx), "pack", "/d", str(staging), "/p", str(candidate)], check=True)
            with zipfile.ZipFile(candidate) as archive:
                if archive.testzip() is not None:
                    raise ValueError("Repacked MSIX failed archive validation")
                if archive.read("AppxManifest.xml") != manifest:
                    raise ValueError("Repacked manifest differs")
            # Keep the frozen evidence tree identical to the new package payload.
            (staging / "AppxManifest.xml").unlink()
            shutil.rmtree(staging / "Assets")
            shutil.rmtree(frozen)
            shutil.copytree(staging, frozen)
            shutil.copy2(candidate, package)
            report["candidate_sha256"] = digest(package.read_bytes())
            report["status"] = "built-experimental-only"
            package.with_suffix(".msix.sha256").write_text(f"{report['candidate_sha256']}  {package.name}\n", encoding="ascii")
    except Exception as exc:
        report["error"] = str(exc)
        raise
    finally:
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
