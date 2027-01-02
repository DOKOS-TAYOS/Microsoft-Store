"""Read-only, candidate-specific VC145 preflight; never write a payload or MSIX."""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Callable
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
HUB = HERE.parent.parent
RAW_LEDGER_SHA256 = "2b5700045b56528ed310861ee4f2a705fae944d4827e4b27223cf0cdcc594d87"
WHEEL_SHA256 = "e2b762c7cb3e73c1cecc3234ae1138b562fa2a0ae3dc5ecbf01901a98f5ac101"
ALIAS = "msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll"
OLD = {
    "_internal/rapidfuzz.libs/" + ALIAS,
    "_internal/VCRUNTIME140.dll",
    "_internal/VCRUNTIME140_1.dll",
}
PROVIDERS = {
    "msvcp140.dll": (652136, "59d325227321d52b9a523ea401ce6787a5d59f78229a0ff3a6f124e5d3445685"),
    "vcruntime140.dll": (176488, "eb1ee979bf02324712346e5bdbfc59c785388bc50d18cc2688aae4b0734915a0"),
    "vcruntime140_1.dll": (50544, "a14b4a42a2c6df04d6d53a8340816023d953406f7f3d94996c7cab30c414ff63"),
}
CONSUMERS = {
    "_internal/rapidfuzz/" + name + ".cp314-win_amd64.pyd": count
    for name, count in {
        "distance/_initialize_cpp": 1,
        "distance/metrics_cpp": 6,
        "distance/metrics_cpp_x86_64_v3": 6,
        "fuzz_cpp": 6,
        "fuzz_cpp_x86_64_v3": 6,
        "process_cpp_impl": 22,
        "utils_cpp": 1,
    }.items()
}
RAW_COUNTS = {ALIAS: 48, "vcruntime140.dll": 296, "vcruntime140_1.dll": 9}
NATIVE = {".exe", ".dll", ".pyd"}
MARKERS = ("rapidfuzz.libs", "_delvewheel", "add_dll_directory", "loadlibrary", "ctypes", "windll")
EXE = "MessageExtractionPipeline.exe"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def projection(original: dict[str, str], derived: dict[str, dict]) -> tuple[list[str], list[str]]:
    """Exactly the reviewed raw survivors, plus non-native notice/evidence additions."""
    removed = {
        path for path in original if path.startswith("_internal/")
        and (Path(path).name == "ucrtbase.dll" or Path(path).name.startswith("api-ms-win-"))
        and path == "_internal/" + Path(path).name
    }
    if len(original) != 737 or len(removed) != 44 or set(original) - set(derived) != removed:
        raise ValueError("Derived candidate does not have the exact 44-file raw removal projection")
    if any(derived[path]["sha256"] != original[path] for path in set(original) - removed):
        raise ValueError("A surviving raw payload file changed")
    added = set(derived) - set(original)
    original_keys = {name.casefold() for name in original}
    if any(Path(path).suffix.lower() in NATIVE or path.casefold() in original_keys for path in added):
        raise ValueError("Unexpected added native file or case-only substitution")
    return sorted(removed), sorted(added)


def checked_edit(before: bytes, after: bytes, offset: int, old: bytes) -> None:
    """Independent byte-level proof over the single import-name field."""
    target = b"msvcp140.dll"
    if (offset < 0 or len(old) < len(target) or before[offset:offset + len(old) + 1] != old + b"\0"
            or old.lower() != ALIAS.encode("ascii")):
        raise ValueError("Unexpected original import layout")
    expected = before[:offset] + target.ljust(len(old), b"\0") + before[offset + len(old):]
    if after != expected or before == after:
        raise ValueError("Rewrite changed bytes outside the single approved field")


def markers(data: bytes, words: tuple[str, ...]) -> list[str]:
    lowered = data.lower()
    return [word for word in words if any(word.encode(enc) in lowered for enc in ("ascii", "utf-16le"))]


def pe_details(data: bytes, *, exports: bool = False) -> dict:
    """Read all normal/delay descriptors, not just the shared CRT subset."""
    import pefile

    pe = pefile.PE(data=data, fast_load=True)
    try:
        if pe.FILE_HEADER.Machine != 0x8664 or pe.OPTIONAL_HEADER.Magic != 0x20B:
            raise ValueError("Expected x64 PE32+")
        directories = ["IMAGE_DIRECTORY_ENTRY_IMPORT", "IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]
        if exports:
            directories.append("IMAGE_DIRECTORY_ENTRY_EXPORT")
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY[name] for name in directories])
        imports, spans = [], []
        for attr, delay in (("DIRECTORY_ENTRY_IMPORT", False), ("DIRECTORY_ENTRY_DELAY_IMPORT", True)):
            for entry in getattr(pe, attr, []):
                dll = entry.dll.decode("ascii").lower()
                symbols = tuple((item.name.decode("ascii") if item.name is not None else None,
                                 item.ordinal, item.hint) for item in entry.imports)
                imports.append((dll, delay, symbols))
                if dll == ALIAS:
                    if delay:
                        raise ValueError("Alias in delay-import table")
                    spans.append((pe.get_offset_from_rva(entry.struct.Name), entry.dll))
        names = set()
        if exports:
            for entry in getattr(getattr(pe, "DIRECTORY_ENTRY_EXPORT", None), "symbols", []):
                if entry.name is None or entry.forwarder:
                    raise ValueError("Unexpected ordinal-only or forwarded provider export")
                names.add(entry.name.decode("ascii"))
        return {"imports": imports, "spans": spans, "direct_exports": names}
    finally:
        pe.close()


def crt_requirements(details: dict, canonical: Callable[[str], str | None]) -> tuple[Counter, dict[str, set[str]]]:
    counts = Counter()
    required: dict[str, set[str]] = {}
    for dll, delay, symbols in details["imports"]:
        target = canonical(dll)
        if target is None:
            continue
        if target not in PROVIDERS or dll not in {ALIAS, *PROVIDERS} or delay:
            raise ValueError(f"Unexpected CRT dependency: {dll}")
        if any(name is None or ordinal is not None for name, ordinal, _ in symbols):
            raise ValueError("Unexpected CRT ordinal import")
        counts[dll] += len(symbols)
        required.setdefault(target, set()).update(name for name, _, _ in symbols)
    return counts, required


def scan_archives(root: Path, wheel: Path) -> dict:
    """Inspect decompressed code/data without importing the bundled application."""
    from PyInstaller.archive.readers import CArchiveReader

    runtime_alias, wheel_alias, loader = [], [], []

    def scan(location: str, data: bytes, hits: list[str], *, rapidfuzz: bool = False) -> None:
        if markers(data, (ALIAS,)):
            hits.append(location)
        if rapidfuzz:
            found = markers(data, MARKERS)
            if found:
                loader.append({"location": location, "markers": found})

    archive = CArchiveReader(str(root / EXE))
    if len(archive.toc) != 13 or "PYZ.pyz" not in archive.toc:
        raise ValueError("CArchive inventory differs from raw freeze")
    for name in sorted(archive.toc):
        if name != "PYZ.pyz":
            scan("CArchive:" + name, archive.extract(name), runtime_alias)
    pyz = archive.open_embedded_archive("PYZ.pyz")
    if len(pyz.toc) != 1173:
        raise ValueError("PYZ inventory differs from raw freeze")
    for name in sorted(pyz.toc):
        data = pyz.extract(name, raw=True)
        if data is not None:
            scan("PYZ:" + name, data, runtime_alias, rapidfuzz=name.startswith("rapidfuzz"))
    with zipfile.ZipFile(root / "_internal/base_library.zip") as base:
        for name in base.namelist():
            scan("base_library.zip:" + name, base.read(name), runtime_alias)
    with zipfile.ZipFile(wheel) as source:
        for name in source.namelist():
            if Path(name).suffix.lower() in NATIVE or name.endswith(".dist-info/RECORD"):
                continue  # exact original wheel; native edits and RECORD assessed separately
            scan("wheel:" + name, source.read(name), wheel_alias,
                 rapidfuzz=name.startswith("rapidfuzz/") and name.endswith(".py"))
    return {"runtime_alias_hits": sorted(runtime_alias), "wheel_non_native_alias_hits": sorted(wheel_alias),
            "rapidfuzz_loader_markers": loader, "carchive_entries": len(archive.toc), "pyz_entries": len(pyz.toc)}


def plan(args: argparse.Namespace) -> dict:
    """Bind the plan to both ledgers and exact REDIST/wheel bytes; no writes."""
    if (sys.version_info[:3] != (3, 14, 11)
            or importlib.metadata.version("PyInstaller") != "6.22.3"
            or importlib.metadata.version("pefile") != "2024.8.26"):
        raise ValueError("Use the existing pinned CPython 3.14.11/PyInstaller 6.22.3/pefile 2024.8.26 venv")
    sys.path[:0] = [str(HUB / "release" / "TransTools"), str(HUB / "scripts")]
    import final_file_ledger as ledger
    from inspect_vclibs import canonical, inspect_pe
    from probe_win32_runtime import rewrite_imports

    raw = ledger.read_pinned_json(args.original_ledger.read_bytes(), RAW_LEDGER_SHA256, label="Raw freeze ledger")
    if not isinstance(raw, dict):
        raise ValueError("Unexpected raw freeze ledger")
    derived_raw = args.derived_ledger.read_bytes()
    rows = ledger.read_ledger(derived_raw, args.derived_sha256)
    root = args.derived.absolute()
    ledger.verify_tree(root, derived_raw, args.derived_sha256)
    derived = {row["path"]: row for row in rows}
    removed, added = projection(raw, derived)
    if args.wheel.name != "rapidfuzz-4.0.1-cp314-cp314-win_amd64.whl" or digest(args.wheel.read_bytes()) != WHEEL_SHA256:
        raise ValueError("RapidFuzz wheel identity differs")
    redist = args.redist.absolute()
    if tuple(part.casefold() for part in redist.parts[-6:]) != (
            "vc", "redist", "msvc", "14.52.37025", "x64", "microsoft.vc145.crt"):
        raise ValueError("Use the reviewed local stable VC145 REDIST directory")
    provider_data, provider_details = {}, {}
    for name, (size, sha) in PROVIDERS.items():
        path = redist / name
        ledger.safe_stat(path, directory=False)
        data = path.read_bytes()
        if (len(data), digest(data)) != (size, sha) or inspect_pe(data)["version"] != [14, 52, 37029, 0]:
            raise ValueError(f"REDIST identity differs: {name}")
        provider_data[name] = data
        provider_details[name] = pe_details(data, exports=True)

    def read_row(path: str) -> bytes:
        data = (root / path).read_bytes()
        if (len(data), digest(data)) != (derived[path]["bytes"], derived[path]["sha256"]):
            raise ValueError(f"Derived row changed: {path}")
        return data

    native = {path for path in derived if Path(path).suffix.lower() in NATIVE}
    if len(native) != 44 or not OLD | set(CONSUMERS) <= native:
        raise ValueError("Unexpected derived PE roster")
    counts = Counter()
    new_counts = Counter()
    requirements: dict[str, set[str]] = {}
    edits, alias_hits = [], []

    def add_final(details: dict) -> None:
        partial, needed = crt_requirements(details, canonical)
        if ALIAS in partial:
            raise ValueError("Alias remains in proposed final imports")
        new_counts.update(partial)
        for name, symbols in needed.items():
            requirements.setdefault(name, set()).update(symbols)

    for path in sorted(derived):
        data = read_row(path)
        if path not in native:
            if path in added and data.startswith(b"MZ"):
                raise ValueError("Unexpected PE in notice additions")
            if markers(data, (ALIAS,)):
                alias_hits.append(path)
            continue
        info = pe_details(data)
        partial, _ = crt_requirements(info, canonical)
        counts.update(partial)
        if path in OLD:
            continue
        if partial.get(ALIAS, 0) != CONSUMERS.get(path, 0):
            raise ValueError(f"Unexpected alias consumer: {path}")
        if path in CONSUMERS:
            if len(info["spans"]) != 1:
                raise ValueError(f"Expected one import-name field: {path}")
            offset, old = info["spans"][0]
            edited = rewrite_imports(data, {ALIAS: "msvcp140.dll"})
            checked_edit(data, edited, offset, old)
            new = pe_details(edited)
            expected = [("msvcp140.dll" if dll == ALIAS else dll, delay, symbols)
                        for dll, delay, symbols in info["imports"]]
            if new["imports"] != expected:
                raise ValueError(f"Full PE import descriptors differ: {path}")
            edits.append({"path": path, "before": digest(data), "after": digest(edited),
                          "bytes": len(data), "offset": offset, "field_bytes": len(old),
                          "aliased_symbols": CONSUMERS[path]})
            data, info = edited, new
        if markers(data, (ALIAS,)):
            alias_hits.append(path)
        add_final(info)
    if dict(counts) != RAW_COUNTS or len(edits) != 7:
        raise ValueError("Raw CRT import-count projection differs")
    for name, details in provider_details.items():
        add_final(details)
        if markers(provider_data[name], (ALIAS,)):
            raise ValueError("Unexpected alias embedded in official provider")
    for name, symbols in requirements.items():
        if missing := symbols - provider_details[name]["direct_exports"]:
            raise ValueError(f"Missing direct exports for {name}: {sorted(missing)}")
    archives = scan_archives(root, args.wheel)
    ledger.verify_tree(root, derived_raw, args.derived_sha256)
    if digest(args.wheel.read_bytes()) != WHEEL_SHA256:
        raise ValueError("Wheel changed during review")
    blockers = sorted(alias_hits + archives["runtime_alias_hits"])
    return {
        "schema": "mep-vc145-in-memory-plan-v1",
        "status": "BLOCKED_ALIAS" if blockers else "REVIEW_REQUIRED",
        "raw_ledger_sha256": RAW_LEDGER_SHA256,
        "derived_ledger_sha256": args.derived_sha256,
        "derived_files": len(rows),
        "raw_survivors": 693,
        "excluded_host_paths": removed,
        "notice_additions": [derived[path] for path in added],
        "original_crt_import_references": dict(counts),
        "proposed_crt_import_references": dict(new_counts),
        "proposed_edits": edits,
        "remove_providers": [derived[path] for path in sorted(OLD)],
        "add_providers": [{"path": "_internal/" + name, "bytes": size, "sha256": sha,
                           "version": "14.52.37029.0"} for name, (size, sha) in sorted(PROVIDERS.items())],
        "direct_export_requirements": {name: sorted(values) for name, values in sorted(requirements.items())},
        "unexpected_payload_alias_hits": blockers,
        "archive_and_wheel_review": archives,
        "limits": "In-memory PE edits only; loader semantics, actual Authenticode, OS imports, servicing and rights "
                  "require separate review. No executable run or candidate modification.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("derived", "original-ledger", "derived-ledger", "wheel", "redist", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--derived-sha256", required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() or output.is_relative_to(args.derived.resolve()):
        raise ValueError("Choose a new report path outside the payload")
    report = plan(args)
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")


if __name__ == "__main__":
    main()
