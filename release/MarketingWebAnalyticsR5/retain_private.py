"""Corrected private development freeze with the exact R4 wheel closure; not an MSIX recipe.

Run only after owner authorization, in a clean trusted nonconcurrent Windows
builder. No accounts, real data, GPU or model use. Preserve all output locally.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import struct
import subprocess
import sys
import sysconfig
from pathlib import Path

HERE = Path(__file__).resolve().parent
HUB = HERE.parent.parent
PRE = HUB / "preflight" / "MarketingWebAnalyticsMSIX"
EVIDENCE = HERE / "evidence"
LOCK = EVIDENCE / "requirements.lock.txt"
INVENTORY = EVIDENCE / "wheel-inventory.json"
REPORT = EVIDENCE / "r4-frozen-report.json"
SOURCE_PIN = PRE / "source_pin.json"
LEDGER = HERE / "final_file_ledger.py"
PINS = {
    PRE / "preflight.py": "41e239941beb4d6a6f7f42e3d53d60cdc7ce7fdd523f11fe8ce2726f62a127a4",
    PRE / "launcher.py": "3dd0af115ae8f23514cd088d74dc221c45680544b98c16cb2e074fec0137ac34",
    SOURCE_PIN: "217a7b2225422040f7013f34fef3f582ff4e732210645b6ea127016b43f3f47c",
    HUB / "preflight/TransToolsMSIX/record_wheelhouse.py": "1f8fe44d65c2f5328b6db62d83ec6520d91e13397d3ce7e57782552b093e4737",
    LEDGER: "202bd9dc11da787e3a9467a865b503a6c33598c43605f6f28aa1ab68c6ecceca",
    LOCK: "94cfa3a1374115229cd504c01a66a812aa789ce65bec0e6311129cec316937f9",
    INVENTORY: "2b37fa889683b5bba03ff3fff53185f566240da695f8f5d5e204fcd70cccb2c0",
    REPORT: "bf3ff164d1faea63a363df8ae5b82cf3cbeae44b4b092da9ebb04e8bf7e246a8",
}


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify_pins() -> None:
    for path, expected in PINS.items():
        if not path.is_file() or path.is_symlink() or digest(path) != expected:
            raise ValueError(f"Exact reviewed input changed: {path.name}")


def checked_directory(path: Path) -> Path:
    from final_file_ledger import safe_stat

    path = path.absolute()
    if path.resolve() != path:
        raise ValueError("Use a regular, non-linked directory")
    for ancestor in reversed(path.parents):
        safe_stat(ancestor, directory=True)
    safe_stat(path, directory=True)
    return path


def verify_wheels(directory: Path, records: list[dict]) -> None:
    from final_file_ledger import hash_regular_file

    directory = checked_directory(directory)
    expected = {r["filename"]: (r["bytes"], r["sha256"]) for r in records}
    if len(expected) != len(records) or len(expected) != 34:
        raise ValueError("Unexpected reviewed wheel count")
    items = list(directory.iterdir())
    if {p.name for p in items} != set(expected):
        raise ValueError("Wheelhouse differs from R4 reviewed closure")
    for item in items:
        if hash_regular_file(item) != expected[item.name]:
            raise ValueError(f"Wheel bytes differ: {item.name}")


def clean_pip_env() -> dict[str, str]:
    result = {k: v for k, v in os.environ.items()
              if not k.upper().startswith("PIP_")
              and k.upper() not in ("PYTHONPATH", "PYTHONHOME", "PYTHONUSERBASE")}
    result.update(PIP_CONFIG_FILE=os.devnull, PIP_DISABLE_PIP_VERSION_CHECK="1",
                  PIP_NO_INPUT="1", PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1")
    return result


def verify_report(report: dict, reference: dict, source: dict) -> None:
    """Compare only the inputs and oracles that should be unchanged from R4."""
    if report["source"] != source or report["python"] != source["python"]:
        raise ValueError("Private freeze source/runtime differs from corrected pin")
    for key in ("scope", "resource_hashes", "wheel_lock_sha256"):
        if report[key] != reference[key]:
            raise ValueError(f"Private freeze differs from reviewed input: {key}")
    if (report["source_desktop_tests"] != "PASS" or report["http_worker_policy"] != "PASS"
            or report["smoke"] != reference["smoke"] or report["msix"] != "NOT BUILT"):
        raise ValueError("Private freeze diagnostic differs")


def retain(work: Path, report: dict) -> None:
    from final_file_ledger import capture_tree, encode_ledger, canonical_rows

    candidate = checked_directory(work / "freeze/dist/MarketingWebAnalytics")
    ledger = capture_tree(candidate)
    if ledger != canonical_rows(report["frozen"]):
        raise ValueError("Retained tree does not match local diagnostic report")
    write_retention(work, ledger, encode_ledger(ledger))


def write_retention(work: Path, ledger: list[dict], raw: bytes) -> None:
    from final_file_ledger import read_ledger

    ledger_path = work / "retained-file-ledger.json"
    status_path = work / "retention-status.json"
    if os.path.lexists(ledger_path) or os.path.lexists(status_path):
        raise ValueError("Retention output already exists; preserve and inspect it")
    sha = hashlib.sha256(raw).hexdigest()
    status = {
        "status": "PRIVATE DEVELOPMENT FREEZE ONLY",
        "scope": "google", "source": json.loads(SOURCE_PIN.read_text(encoding="utf-8")),
        "ledger_sha256": sha,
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
    if read_ledger(ledger_path.read_bytes(), sha) != ledger:
        raise ValueError("Final ledger readback differs")
    status_raw = (json.dumps(status, indent=2) + "\n").encode("utf-8")
    with status_path.open("xb") as stream:
        stream.write(status_raw)
        stream.flush()
        os.fsync(stream.fileno())
    if status_path.read_bytes() != status_raw:
        raise ValueError("Retention status readback differs")


def run(work: Path, wheelhouse: Path) -> None:
    if (sys.platform != "win32" or platform.python_version() != "3.14.11"
            or platform.python_implementation() != "CPython"
            or platform.machine().lower() not in ("amd64", "x86_64")
            or struct.calcsize("P") != 8 or sysconfig.get_config_var("Py_GIL_DISABLED")):
        raise ValueError("Use trusted conventional Windows x64 CPython 3.14.11")
    verify_pins()
    sys.dont_write_bytecode = True
    work = work.absolute()
    wheelhouse = checked_directory(wheelhouse)
    checked_directory(work.parent)
    if (work.resolve() != work or HUB in (work, *work.parents) or work in HUB.parents
            or wheelhouse.parent in (work, *work.parents) or work in wheelhouse.parent.parents
            or HUB in (wheelhouse, *wheelhouse.parents) or wheelhouse in HUB.parents):
        raise ValueError("Use fresh private work separate from the hub and original R4 work")
    record = json.loads(INVENTORY.read_text(encoding="utf-8"))
    verify_wheels(wheelhouse, record["wheels"])
    work.mkdir(parents=False, exist_ok=False)
    env = clean_pip_env()
    # Read the already verified wheelhouse in place. The private recipe copies
    # the closure to its own wheelhouse, resolving/installing with no index.
    env.update(PIP_NO_INDEX="1", PIP_FIND_LINKS=wheelhouse.as_uri(), PIP_NO_CACHE_DIR="1")
    freeze = work / "freeze"
    subprocess.run([sys.executable, "-B", str(PRE / "preflight.py"), "--work", str(freeze),
                    "--scope", "google"], env=env, check=True, timeout=1080)
    verify_wheels(wheelhouse, record["wheels"])
    verify_wheels(freeze / "wheelhouse", record["wheels"])
    if digest(freeze / "evidence/requirements.lock.txt") != PINS[LOCK]:
        raise ValueError("Resolved lock differs from the reviewed R4 lock")
    actual_inventory = json.loads((freeze / "evidence/wheel-inventory.json").read_text(encoding="utf-8"))
    if actual_inventory != record:
        raise ValueError("Resolved inventory differs from the reviewed R4 input")
    report = json.loads((freeze / "evidence/frozen-report.json").read_text(encoding="utf-8"))
    reference = json.loads(REPORT.read_text(encoding="utf-8"))
    source = json.loads(SOURCE_PIN.read_text(encoding="utf-8"))
    verify_report(report, reference, source)
    retain(work, report)
    print("Private corrected freeze retained. Do not copy, install, sign, pack or publish without review.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--reviewed-wheelhouse", type=Path, required=True)
    parser.add_argument("--owner-authorized-private-test", action="store_true", required=True)
    args = parser.parse_args()
    run(args.work, args.reviewed_wheelhouse)


if __name__ == "__main__":
    main()
