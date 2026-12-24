"""Recover an already-built, unretained R4 private freeze; never build or launch.

Use the original clean, exact build checkout and a separate reviewed recovery
checkout. All expected local hashes come from the owner's private evidence.
No network, package operations, accounts, or uploads.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import struct
import subprocess
import sys
import sysconfig
from pathlib import Path

HUB = Path(__file__).resolve().parents[2]
ORIGINAL_COMMIT = "c79ac97bdd9274b3c15689d185fc2e08f60c1e57"
ORIGINAL_WRAPPER_SHA = "a0440e399b48d15612970ec48e60e03b34739365ee42f1a2abacc026f1ec56dc"
CORRECTED_LEDGER_SHA = "202bd9dc11da787e3a9467a865b503a6c33598c43605f6f28aa1ab68c6ecceca"


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def load_exact(name: str, path: Path, expected: str):
    if path.is_symlink() or digest(path) != expected:
        raise ValueError(f"Recovery code identity differs: {path.name}")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError("Cannot load reviewed verifier")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def git_read(hub: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(hub), *args], text=True, timeout=30
    ).strip()


def separate(a: Path, b: Path) -> bool:
    return a != b and a not in b.parents and b not in a.parents


def checked_directory(path: Path, verifier) -> Path:
    path = path.absolute()
    if path.resolve() != path:
        raise ValueError(f"Unsafe directory: {path.name}")
    for ancestor in reversed(path.parents):
        verifier.safe_stat(ancestor, directory=True)
    verifier.safe_stat(path, directory=True)
    return path


def verify_candidate(verifier, root: Path, report: dict, provisional: bytes,
                     expected_ledger_sha: str) -> tuple[list[dict], bytes]:
    reviewed = verifier.read_ledger(provisional, expected_ledger_sha)
    if reviewed != verifier.canonical_rows(report["frozen"]):
        raise ValueError("Provisional ledger differs from original local report")
    actual = verifier.capture_tree(root)
    if actual != reviewed:
        raise ValueError("Candidate differs from the original report/provisional ledger")
    raw = verifier.encode_ledger(actual)
    if raw != provisional:
        raise ValueError("Canonical capture differs from provisional ledger")
    return actual, raw


def write_retention(work: Path, verifier, ledger: list[dict], raw: bytes) -> None:
    ledger_path = work / "retained-file-ledger.json"
    status_path = work / "retention-status.json"
    if os.path.lexists(ledger_path) or os.path.lexists(status_path):
        raise ValueError("Retention output already exists; preserve and inspect it")
    sha = hashlib.sha256(raw).hexdigest()
    status = {
        "status": "PRIVATE DEVELOPMENT FREEZE ONLY",
        "scope": "google", "ledger_sha256": sha,
        "files": len(ledger), "bytes": sum(row["bytes"] for row in ledger),
        "exe": next(row for row in ledger if row["path"] == "MarketingWebAnalytics.exe"),
        "rights": "PENDING", "msix": "NOT BUILT", "live_google": "NOT TESTED",
        "gui": "NOT TESTED", "installed": "NOT TESTED",
    }
    # Exclusive creation: never overwrite existing evidence. A failed write is
    # not success; preserve any partial output and stop for review.
    with ledger_path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    if verifier.read_ledger(ledger_path.read_bytes(), sha) != ledger:
        raise ValueError("Final ledger readback differs")
    status_raw = (json.dumps(status, indent=2) + "\n").encode("utf-8")
    with status_path.open("xb") as stream:
        stream.write(status_raw)
        stream.flush()
        os.fsync(stream.fileno())
    if status_path.read_bytes() != status_raw:
        raise ValueError("Retention status readback differs")


def recover(original_hub: Path, work: Path, provisional_path: Path,
            report_sha: str, ledger_sha: str) -> None:
    if (sys.platform != "win32" or platform.python_version() != "3.14.11"
            or platform.python_implementation() != "CPython"
            or platform.machine().lower() not in ("amd64", "x86_64")
            or struct.calcsize("P") != 8 or sysconfig.get_config_var("Py_GIL_DISABLED")):
        raise ValueError("Use trusted conventional Windows x64 CPython 3.14.11")
    sys.dont_write_bytecode = True
    verifier = load_exact("recovery_ledger", HUB / "release/TransTools/final_file_ledger.py",
                          CORRECTED_LEDGER_SHA)
    original_hub = checked_directory(original_hub, verifier)
    work = checked_directory(work, verifier)
    if not all(separate(a, b) for a, b in ((original_hub, HUB), (work, HUB),
                                            (work, original_hub))):
        raise ValueError("Use separate original, recovery and private work directories")
    if (git_read(original_hub, "rev-parse", "HEAD") != ORIGINAL_COMMIT
            or git_read(original_hub, "status", "--porcelain")
            or git_read(original_hub, "config", "--get", "core.autocrlf") != "false"
            or git_read(HUB, "status", "--porcelain")):
        raise ValueError("Original/recovery checkout identity or cleanliness differs")
    original = load_exact("original_retainer",
                          original_hub / "release/MarketingWebAnalytics/retain_private.py",
                          ORIGINAL_WRAPPER_SHA)
    original.verify_pins()
    for name in ("retained-file-ledger.json", "retention-status.json"):
        if os.path.lexists(work / name):
            raise ValueError("Retention output already exists; preserve and inspect it")
    freeze = checked_directory(work / "freeze", verifier)
    candidate = checked_directory(freeze / "dist/MarketingWebAnalytics", verifier)
    provisional_path = provisional_path.absolute()
    checked_directory(provisional_path.parent, verifier)
    verifier.safe_stat(provisional_path, directory=False)
    if any(p == provisional_path or p in provisional_path.parents
           for p in (candidate, original_hub, HUB)):
        raise ValueError("Keep provisional evidence outside candidate and checkouts")
    if provisional_path.stat().st_size > verifier.MAX_LEDGER_BYTES:
        raise ValueError("Provisional ledger exceeds bounds")
    report_path = freeze / "evidence/frozen-report.json"
    checked_directory(report_path.parent, verifier)
    verifier.safe_stat(report_path, directory=False)
    if report_path.stat().st_size > verifier.MAX_LEDGER_BYTES:
        raise ValueError("Original local report exceeds bounds")
    report = verifier.read_pinned_json(report_path.read_bytes(), report_sha,
                                      label="Original local R4 report")
    reference = json.loads(original.REPORT.read_text(encoding="utf-8"))
    record = json.loads(original.INVENTORY.read_text(encoding="utf-8"))
    original.verify_wheels(work / "reviewed-wheelhouse", record["wheels"])
    original.verify_wheels(freeze / "wheelhouse", record["wheels"])
    if digest(freeze / "evidence/requirements.lock.txt") != original.PINS[original.LOCK]:
        raise ValueError("Resolved lock differs from the reviewed R4 lock")
    actual_inventory = json.loads((freeze / "evidence/wheel-inventory.json").read_text(encoding="utf-8"))
    if actual_inventory != record:
        raise ValueError("Resolved inventory differs from the reviewed R4 input")
    for key in ("source", "scope", "resource_hashes", "wheel_lock_sha256"):
        if report[key] != reference[key]:
            raise ValueError(f"Private freeze differs from reviewed input: {key}")
    if (report["source_desktop_tests"] != "PASS" or report["http_worker_policy"] != "PASS"
            or report["smoke"] != reference["smoke"] or report["msix"] != "NOT BUILT"):
        raise ValueError("Private freeze diagnostic differs")
    ledger, raw = verify_candidate(verifier, candidate, report,
                                  provisional_path.read_bytes(), ledger_sha)
    write_retention(work, verifier, ledger, raw)
    print("Private freeze retained. No build, launch, package, signing or publication performed.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original-hub", required=True, type=Path)
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--provisional-ledger", required=True, type=Path)
    parser.add_argument("--report-sha256", required=True)
    parser.add_argument("--ledger-sha256", required=True)
    parser.add_argument("--owner-authorized-private-test", action="store_true", required=True)
    args = parser.parse_args()
    recover(args.original_hub, args.work, args.provisional_ledger,
            args.report_sha256, args.ledger_sha256)


if __name__ == "__main__":
    main()
