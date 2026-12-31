"""Read-only inventory of a conventional CPython 3.14.11 Windows x64 runtime.

Run with the already selected interpreter. No app, wheel installation, freeze,
MakeAppx, GUI window, or runtime mutation. Output is private reference evidence,
not a final payload, proof of signature/entitlement, or a release approval.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import struct
import sys
import sysconfig
from pathlib import Path

EXPECTED = (3, 14, 11)
AMD64 = 0x8664


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pe_machine(path: Path) -> int | None:
    with path.open("rb") as stream:
        header = stream.read(64)
        if len(header) != 64 or header[:2] != b"MZ":
            return None
        offset = int.from_bytes(header[60:64], "little")
        if offset < 64 or offset > path.stat().st_size - 6:
            return None
        stream.seek(offset)
        pe = stream.read(6)
    return int.from_bytes(pe[4:6], "little") if pe[:4] == b"PE\0\0" else None


def file_record(root: Path, path: Path) -> dict:
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Unexpected linked runtime entry: {path.name}")
    return {"path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size,
            "sha256": digest(path)}


def inventory(root: Path) -> dict:
    native = []
    for path in sorted([*root.glob("*.dll"), *root.glob("*.exe"),
                        *(root / "DLLs").rglob("*")], key=lambda x: x.as_posix().lower()):
        if not path.is_file() or path.suffix.lower() not in {".dll", ".pyd", ".exe"}:
            continue
        item = file_record(root, path)
        machine = pe_machine(path)
        item["machine"] = f"0x{machine:04x}" if machine is not None else "unidentified"
        native.append(item)
    markers = {}
    for component, version_file in (("tcl", "init.tcl"), ("tk", "tk.tcl")):
        candidates = sorted((root / "tcl").glob(f"{component}*/{version_file}"))
        values = []
        for path in candidates:
            item = file_record(root, path)
            text = path.read_text(encoding="utf-8", errors="replace")
            pattern = rf"^\s*package require -exact {component}[ \t]+([\d.]+)\s*$"
            item["versions"] = re.findall(pattern, text, re.MULTILINE | re.IGNORECASE)
            values.append(item)
        markers[component] = values
    notices = []
    paths = [root / "LICENSE.txt", *(root / "tcl").rglob("license.terms")]
    for path in sorted(paths, key=lambda x: x.as_posix().lower()):
        if path.is_file():
            notices.append(file_record(root, path))
    return {"native_files": native, "tcltk_script_markers": markers,
            "installed_notice_files": notices}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New private JSON file; never overwritten")
    args = parser.parse_args()
    if (sys.platform != "win32" or platform.python_implementation() != "CPython"
        or sys.version_info[:3] != EXPECTED or struct.calcsize("P") != 8
        or platform.machine().lower() not in {"amd64", "x86_64"}
        or sysconfig.get_config_var("Py_GIL_DISABLED")):
        parser.error("Use conventional CPython 3.14.11 Windows x64 (not free-threaded).")

    import _tkinter
    import sqlite3
    import ssl
    import tkinter
    import xml.parsers.expat as expat
    import zlib

    root = Path(sys.base_prefix)
    inv = inventory(root)
    tcl_patch = str(tkinter.Tcl().eval("info patchlevel"))
    refs = {"python": platform.python_version(), "openssl": ssl.OPENSSL_VERSION,
            "expat": expat.EXPAT_VERSION, "sqlite": sqlite3.sqlite_version,
            "zlib_compiled": zlib.ZLIB_VERSION, "zlib_runtime": zlib.ZLIB_RUNTIME_VERSION,
            "zlib_ng": getattr(zlib, "ZLIBNG_VERSION", None),
            "tcl_patchlevel": tcl_patch, "tk_header": _tkinter.TK_VERSION}
    issues = []
    if tcl_patch != "9.0.5":
        issues.append("Tcl patchlevel differs from the official reference 9.0.5")
    for comp, items in inv["tcltk_script_markers"].items():
        if len(items) != 1 or items[0]["versions"] != ["9.0.5"]:
            issues.append(f"{comp}: verify actual installed script version/layout")
    if not any(n["path"] == "LICENSE.txt" for n in inv["installed_notice_files"]):
        issues.append("CPython LICENSE.txt missing")
    if not any(n["path"].casefold() == "python314.dll" for n in inv["native_files"]):
        issues.append("python314.dll not located in base runtime")
    out = {"scope": "installed CPython runtime reference only; not final frozen inclusion",
           "expected_installer_sha256": "6151191bc5710e215e92edd214056313415330105e563c8028b78054539dabae",
           "expected_installer_sbom_sha256": "a44861a76619a099eb5bd66c19adc30ec0ffac14edd92dbba17756768bf964f6",
           "versions": refs, "inventory": inv, "issues": issues}
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(out, stream, indent=2)
        stream.write("\n")
    print(f"Recorded {len(inv['native_files'])} native files and {len(inv['installed_notice_files'])} installed notices.")
    print("Review items:", len(issues))
    if issues:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
