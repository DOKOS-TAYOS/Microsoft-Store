"""Passively join the retained MEP diagnostic wheel and frozen payload evidence.

No re-freeze, installation, binary execution, personal state access or legal
decision. Exact hashes are evidence, not redistribution authorization.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import sys

HERE = Path(__file__).resolve().parent
# Reuse the generic, already tested wheel inspection without modifying TT.
sys.path.insert(0, str(HERE.parent / "TransToolsMSIX"))
from inspect_locked_wheels import inspect  # noqa: E402

RECEIPT = json.loads((HERE / "windows_diagnostic_receipt.json").read_text(encoding="utf-8"))
REPORTS = {
    "frozen_inventory": "freeze/frozen-sha256.json",
    "wheel_lock": "wheel-evidence/requirements.lock.txt",
    "wheel_inventory": "wheel-evidence/wheel-inventory.json",
    "installed_versions": "freeze/installed-versions.json",
    "plan": "freeze/plan.json",
    "pip_inspect": "pip-inspect-build.json",
}
BUNDLE = "freeze/dist/MessageExtractionPipeline"
EXE = "MessageExtractionPipeline.exe"
NATIVE = {".dll", ".pyd", ".exe", ".lib", ".a", ".so", ".dylib"}
NOTICE = re.compile(r"(^|/)(licen[cs]es?|copying|notice|copyright|authors?)([._/-]|$)", re.I)
DIGEST = re.compile(r"[0-9a-f]{64}")


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path: Path):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def regular(path: Path, *, directory: bool = False) -> None:
    info = path.lstat()
    if (path.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400
            or not (stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode))):
        raise ValueError("Nonregular, symlink or reparse-point input")


def checked(path: Path, expected: str) -> None:
    regular(path)
    if not DIGEST.fullmatch(expected) or sha(path) != expected:
        raise ValueError(f"Hash mismatch: {path.name}")


def safe_relative(value: str) -> bool:
    p = PurePosixPath(value)
    return (
        bool(p.parts) and not p.is_absolute() and p.as_posix() == value
        and not any(part in ("", ".", "..") or ":" in part or "\\" in part
                    for part in p.parts)
    )


def frozen_files(bundle: Path, expected: dict[str, str]) -> dict[str, dict]:
    regular(bundle, directory=True)
    if not isinstance(expected, dict) or not expected:
        raise ValueError("Empty or invalid frozen inventory")
    if len({p.casefold() for p in expected}) != len(expected):
        raise ValueError("Case-insensitive path collision in inventory")
    if any(not safe_relative(p) or not isinstance(d, str) or not DIGEST.fullmatch(d)
           for p, d in expected.items()):
        raise ValueError("Unsafe path or digest in frozen inventory")
    actual = {}
    pending = [bundle]
    while pending:
        for path in pending.pop().iterdir():
            if path.is_dir():
                regular(path, directory=True)
                pending.append(path)
                continue
            relative = path.relative_to(bundle).as_posix()
            if relative not in expected:
                raise ValueError(f"Unexpected frozen file: {relative}")
            checked(path, expected[relative])
            with path.open("rb") as stream:
                pe_candidate = stream.read(2) == b"MZ"
            actual[relative] = {
                "sha256": expected[relative], "bytes": path.stat().st_size,
                "native_candidate": pe_candidate or path.suffix.lower() in NATIVE,
                "notice_candidate": bool(NOTICE.search(relative)),
            }
    if set(actual) != set(expected):
        raise ValueError("Missing frozen files")
    return dict(sorted(actual.items()))


def correlate(files: dict, wheels: dict) -> dict:
    by_hash = {}
    for wheel in wheels["wheels"]:
        for category in ("native", "notices"):
            for member in wheel[category]:
                by_hash.setdefault((category, member["sha256"]), []).append({
                    "distribution": wheel["name"], "version": wheel["version"],
                    "member": member["member"],
                })
    native, notices = [], []
    for path, info in files.items():
        for category, flag, output in (
            ("native", "native_candidate", native), ("notices", "notice_candidate", notices)
        ):
            if info[flag]:
                output.append({
                    "path": path, "sha256": info["sha256"], "bytes": info["bytes"],
                    "exact_wheel_matches": by_hash.get((category, info["sha256"]), []),
                })
    return {"native_candidates": native, "notice_candidates": notices}


def audit(work: Path, requirements: Path, receipt: dict = RECEIPT) -> tuple[dict, dict]:
    reports = {name: work / relative for name, relative in REPORTS.items()}
    for name, path in reports.items():
        checked(path, receipt["sha256"][name])
    plan = read_json(reports["plan"])
    pin = plan["pin"]
    for field, expected in (("commit", receipt["source_commit"]),
                            ("tree", receipt["source_tree"]),
                            ("python", receipt["python"]),
                            ("freezer", receipt["freezer"])):
        if pin[field] != expected:
            raise ValueError(f"Diagnostic pin mismatch: {field}")
    checked(requirements, plan["dependency_inputs_sha256"]["requirements.txt"])
    expected = read_json(reports["frozen_inventory"])
    files = frozen_files(work / BUNDLE, expected)
    if files[EXE]["sha256"] != receipt["sha256"]["frozen_executable"]:
        raise ValueError("Executable hash mismatch")
    if len(files) != receipt["frozen_files"] or sum(
        p.lower().endswith(".dll") for p in files
    ) != receipt["frozen_dlls"]:
        raise ValueError("Frozen file/DLL count mismatch")
    wheel_report = inspect(work / "wheelhouse", requirements, reports["wheel_lock"])
    retained = read_json(reports["wheel_inventory"])
    recorded = {(w["name"], w["version"], w["sha256"]) for w in retained["wheels"]}
    inspected = {(w["name"], w["version"], w["wheel_sha256"]) for w in wheel_report["wheels"]}
    if recorded != inspected:
        raise ValueError("Wheel report differs from retained inventory")
    matches = correlate(files, wheel_report)
    result = {
        "scope": "exact private diagnostic only; not a redistribution decision",
        "verified_receipt": receipt,
        "frozen_files_verified": len(files),
        "wheel_count": len(inspected),
        "wheel_metadata": [
            {key: w[key] for key in ("name", "version", "sha256", "license_expression",
                                    "metadata_license", "license_file_fields")}
            for w in retained["wheels"]
        ],
        **matches,
        "limitations": [
            "Unmatched native/notice files require origin review, not automatic exclusion.",
            "Exact matching bytes do not prove source or redistribution entitlement.",
            "Wheel metadata and file names are candidates, not license conclusions.",
            "Tool/dependency wheels are not necessarily in the frozen archive.",
            "Embedded Python archive, CPython/Tcl/Tk, bootloader, CRT, native imports, "
            "notices, source obligations, installed behavior and Store terms need review.",
        ],
    }
    return result, wheel_report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True, help="Retained private diagnostic root")
    parser.add_argument("--requirements", type=Path, required=True, help="Pinned source requirements")
    parser.add_argument("--output", type=Path, required=True, help="New directory outside the inputs")
    args = parser.parse_args()
    work, source, output = (p.resolve() for p in (args.work, args.requirements, args.output))
    if output.exists() or output == work or work in output.parents or output in work.parents:
        parser.error("Use a new disjoint output directory")
    if output == source or output in source.parents or source.parent in output.parents:
        parser.error("Keep output separate from pinned source")
    result, wheels = audit(work, source)
    output.mkdir()
    for name, record in (("diagnostic-audit.json", result), ("wheel-notice-native.json", wheels)):
        with (output / name).open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(record, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
    print(f"Verified {result['frozen_files_verified']} frozen files and {result['wheel_count']} locked wheels.")
    print("Private evidence only; no installation, re-freeze or legal conclusion.")


if __name__ == "__main__":
    main()
