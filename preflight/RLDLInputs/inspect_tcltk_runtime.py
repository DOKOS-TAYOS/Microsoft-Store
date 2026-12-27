"""Read-only, focused Tcl/Tk 9 reference check; no GUI, freeze or extraction.

Inspect the known runtime directories and embedded DLL ZIP archives. A positive
result identifies script bytes in this runtime, not a future frozen payload.
The output contains no absolute filesystem paths. Run on conventional CPython
3.14.11 Windows x64, with the same base interpreter as the first inspection.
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
import zipfile
from pathlib import Path, PurePosixPath

EXPECTED = "9.0.5"
MAX_ENTRY = 1024 * 1024
COMPONENTS = {
    "tcl": ("init.tcl", "tcl90.dll", "tcl_library"),
    "tk": ("tk.tcl", "tcl9tk90.dll", "tk_library"),
}


def digest_file(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def relative(root: Path, path: Path) -> str:
    if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("linked/outside runtime entry")
    return path.relative_to(root).as_posix()


def marker_versions(data: bytes, comp: str) -> list[str]:
    # Match each physical line; CRLF and LF differ in bytes but not marker syntax.
    pattern = re.compile(
        rf"[ \t]*package[ \t]+require[ \t]+-exact[ \t]+{comp}[ \t]+([0-9.]+)[ \t]*",
        re.IGNORECASE,
    )
    return [
        match.group(1)
        for line in data.decode("utf-8-sig").splitlines()
        if (match := pattern.fullmatch(line))
    ]


def record(
    comp: str, container: str, member: str | None, data: bytes, kind: str
) -> dict:
    item = {
        "component": comp,
        "container": container,
        "member": member,
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "kind": kind,
    }
    if kind == "marker":
        item["versions"] = marker_versions(data, comp)
    return item


def scan_archive(root: Path, path: Path, comp: str) -> list[dict]:
    marker, _, library = COMPONENTS[comp]
    name = relative(root, path)
    result = []
    with zipfile.ZipFile(path) as archive:
        seen = set()
        for item in archive.infolist():
            member = PurePosixPath(item.filename)
            if member.is_absolute() or ".." in member.parts or "\\" in item.filename:
                raise ValueError("unsafe archive member")
            if item.is_dir():
                continue
            if member.name not in {marker, "license.terms", "LICENSE", "LICENSE.txt"}:
                continue
            # The core script must be at the archive root or inside its core library.
            if (
                member.name == marker
                and len(member.parts) > 1
                and member.parent.name
                not in {
                    library,
                    f"{comp}9.0",
                }
            ):
                continue
            if item.filename in seen or item.file_size > MAX_ENTRY:
                raise ValueError("duplicate or oversized relevant archive member")
            seen.add(item.filename)
            data = archive.read(item)
            result.append(
                record(
                    comp,
                    name,
                    item.filename,
                    data,
                    "marker" if member.name == marker else "notice",
                )
            )
    return result


def inspect(root: Path) -> dict:
    evidence, containers, issues = [], [], []
    for comp, (marker, dll, _) in COMPONENTS.items():
        dll_paths = [root / "DLLs" / dll, root / dll]
        companions = sorted(
            {
                *root.glob(f"lib{comp}9*.zip"),
                *(root / "DLLs").glob(f"lib{comp}9*.zip"),
                *(root / "tcl").glob(f"lib{comp}9*.zip"),
                *(root / "tcl").glob(f"{comp}9*/lib{comp}9*.zip"),
            }
        )
        for path in [*dll_paths, *companions]:
            if not path.is_file():
                continue
            name = relative(root, path)
            has_zip = zipfile.is_zipfile(path)
            containers.append(
                {
                    "component": comp,
                    "path": name,
                    "bytes": path.stat().st_size,
                    "sha256": digest_file(path),
                    "zip": has_zip,
                }
            )
            if has_zip:
                try:
                    evidence.extend(scan_archive(root, path, comp))
                except (
                    ValueError,
                    UnicodeError,
                    zipfile.BadZipFile,
                    RuntimeError,
                ) as exc:
                    issues.append(
                        f"{comp}: unreadable or ambiguous archive ({type(exc).__name__})"
                    )
            elif path.suffix.casefold() == ".zip":
                issues.append(f"{comp}: invalid companion ZIP")
        for directory in sorted((root / "tcl").glob(f"{comp}9*")):
            if not directory.is_dir():
                continue
            for filename in (marker, "license.terms"):
                path = directory / filename
                if path.is_file():
                    name = relative(root, path)
                    if path.stat().st_size > MAX_ENTRY:
                        issues.append(f"{comp}: oversized loose file")
                        continue
                    evidence.append(
                        record(
                            comp,
                            name,
                            None,
                            path.read_bytes(),
                            "marker" if filename == marker else "notice",
                        )
                    )
        markers = [
            x for x in evidence if x["component"] == comp and x["kind"] == "marker"
        ]
        # CPython Windows can ship the same library in a DLL ZIP and a
        # companion ZIP. Keep both records; reject actual content divergence.
        marker_hashes = {item["sha256"] for item in markers}
        if len(marker_hashes) != 1 or any(
            item["versions"] != [EXPECTED] for item in markers
        ):
            issues.append(
                f"{comp}: expected one distinct, exact {EXPECTED} core script"
            )
    return {"containers": containers, "evidence": evidence, "issues": issues}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new private JSON, never overwritten")
    parser.add_argument(
        "--prior-reference", type=Path, help="optional previous runtime JSON, read only"
    )
    args = parser.parse_args()
    if (
        sys.platform != "win32"
        or platform.python_implementation() != "CPython"
        or sys.version_info[:3] != (3, 14, 11)
        or struct.calcsize("P") != 8
        or platform.machine().lower() not in {"amd64", "x86_64"}
        or sysconfig.get_config_var("Py_GIL_DISABLED")
    ):
        parser.error("Use conventional CPython 3.14.11 Windows x64")
    import _tkinter
    import tkinter

    root = Path(sys.base_prefix)
    output = inspect(root)
    tcl = tkinter.Tcl()
    version = str(tcl.eval("info patchlevel"))
    library = str(tcl.eval("info library"))
    if library.startswith("//zipfs:/"):
        library_kind = "embedded_zipfs"
    elif Path(library).resolve().is_relative_to(root.resolve()):
        library_kind = "runtime_directory"
    else:
        library_kind = "outside_runtime"
    output.update(
        {
            "scope": "reference runtime only; no GUI and no final payload claim",
            "python": platform.python_version(),
            "tcl_patchlevel": version,
            "tcl_library_kind": library_kind,
            "tk_header": _tkinter.TK_VERSION,
        }
    )
    if (
        version != EXPECTED
        or _tkinter.TK_VERSION != "9.0"
        or library_kind == "outside_runtime"
    ):
        output["issues"].append(
            "loaded Tcl or Tk header/library origin does not match reference"
        )
    if args.prior_reference is not None:
        previous = json.loads(args.prior_reference.read_text(encoding="utf-8-sig"))
        prior = {x["path"]: x["sha256"] for x in previous["inventory"]["native_files"]}
        recorded = {x["path"]: x["sha256"] for x in output["containers"]}
        names = ("DLLs/tcl90.dll", "DLLs/tcl9tk90.dll")
        output["prior_report_dll_hashes_match"] = all(
            name in prior and prior[name] == recorded.get(name) for name in names
        )
        if not output["prior_report_dll_hashes_match"]:
            output["issues"].append("runtime DLLs differ from previous reference")
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(output, stream, indent=2)
        stream.write("\n")
    print(
        f"Recorded {len(output['evidence'])} script/notice references; review items: {len(output['issues'])}"
    )
    if output["issues"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
