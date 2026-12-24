"""Private development freeze with the exact R4 wheel closure; not an MSIX recipe.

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
REPORT = EVIDENCE / "frozen-report.json"
PINS = {
    PRE / "preflight.py": "41e239941beb4d6a6f7f42e3d53d60cdc7ce7fdd523f11fe8ce2726f62a127a4",
    PRE / "launcher.py": "3dd0af115ae8f23514cd088d74dc221c45680544b98c16cb2e074fec0137ac34",
    PRE / "source_pin.json": "6200dad986d0440e74148d5a1372e8c8981ebdd982a9045d852964b1d290f298",
    HUB / "preflight/TransToolsMSIX/record_wheelhouse.py": "1f8fe44d65c2f5328b6db62d83ec6520d91e13397d3ce7e57782552b093e4737",
    HUB / "release/TransTools/final_file_ledger.py": "a84a211593614e810656b8a42c775b544444737a01762e79d92dc041f64258f0",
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


def verify_wheels(directory: Path, records: list[dict]) -> None:
    expected = {r["filename"]: (r["bytes"], r["sha256"]) for r in records}
    if len(expected) != len(records) or len(expected) != 34:
        raise ValueError("Unexpected reviewed wheel count")
    items = list(directory.iterdir())
    if {p.name for p in items} != set(expected):
        raise ValueError("Wheelhouse differs from R4 reviewed closure")
    for item in items:
        if (not item.is_file() or item.is_symlink()
                or (item.stat().st_size, digest(item)) != expected[item.name]):
            raise ValueError(f"Wheel bytes differ: {item.name}")


def clean_pip_env() -> dict[str, str]:
    result = {k: v for k, v in os.environ.items()
              if not k.upper().startswith("PIP_")
              and k.upper() not in ("PYTHONPATH", "PYTHONHOME", "PYTHONUSERBASE")}
    result.update(PIP_CONFIG_FILE=os.devnull, PIP_DISABLE_PIP_VERSION_CHECK="1",
                  PIP_NO_INPUT="1", PYTHONNOUSERSITE="1", PYTHONDONTWRITEBYTECODE="1")
    return result


def run(work: Path) -> None:
    if (sys.platform != "win32" or platform.python_version() != "3.14.11"
            or platform.python_implementation() != "CPython"
            or platform.machine().lower() not in ("amd64", "x86_64")
            or struct.calcsize("P") != 8 or sysconfig.get_config_var("Py_GIL_DISABLED")):
        raise ValueError("Use trusted conventional Windows x64 CPython 3.14.11")
    verify_pins()
    work = work.absolute()
    if work.resolve() != work or HUB in (work, *work.parents) or work in HUB.parents:
        raise ValueError("Use a fresh private directory separate from the hub, not a link")
    work.mkdir(parents=False, exist_ok=False)
    env = clean_pip_env()
    seed = work / "download-venv"
    subprocess.run([sys.executable, "-B", "-m", "venv", str(seed)], env=env, check=True, timeout=180)
    wheelhouse = work / "reviewed-wheelhouse"
    wheelhouse.mkdir()
    record = json.loads(INVENTORY.read_text(encoding="utf-8"))
    subprocess.run([str(seed / "Scripts/python.exe"), "-B", "-m", "pip", "download",
                    "--index-url", "https://pypi.org/simple", "--no-cache-dir",
                    "--only-binary=:all:", "--require-hashes", "--dest", str(wheelhouse),
                    "-r", str(LOCK)], env=env, check=True, timeout=480)
    verify_wheels(wheelhouse, record["wheels"])
    # The existing recipe must resolve/install only from these already verified
    # wheel bytes. The index is disabled for both of its pip operations.
    env.update(PIP_NO_INDEX="1", PIP_FIND_LINKS=wheelhouse.as_uri(), PIP_NO_CACHE_DIR="1")
    freeze = work / "freeze"
    subprocess.run([sys.executable, "-B", str(PRE / "preflight.py"), "--work", str(freeze),
                    "--scope", "google"], env=env, check=True, timeout=1080)
    verify_wheels(freeze / "wheelhouse", record["wheels"])
    if digest(freeze / "evidence/requirements.lock.txt") != PINS[LOCK]:
        raise ValueError("Resolved lock differs from the reviewed R4 lock")
    actual_inventory = json.loads((freeze / "evidence/wheel-inventory.json").read_text(encoding="utf-8"))
    if actual_inventory != record:
        raise ValueError("Resolved inventory differs from the reviewed R4 input")
    report = json.loads((freeze / "evidence/frozen-report.json").read_text(encoding="utf-8"))
    reference = json.loads(REPORT.read_text(encoding="utf-8"))
    for key in ("source", "scope", "resource_hashes", "wheel_lock_sha256"):
        if report[key] != reference[key]:
            raise ValueError(f"Private freeze differs from reviewed input: {key}")
    if (report["source_desktop_tests"] != "PASS" or report["http_worker_policy"] != "PASS"
            or report["smoke"] != reference["smoke"] or report["msix"] != "NOT BUILT"):
        raise ValueError("Private freeze diagnostic differs")
    # Reuse the shared TransTools closed-tree ledger, not the runner's file
    # count or executable hash. No artifact rights inferred from matching inputs.
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HUB / "release/TransTools"))
    from final_file_ledger import capture_tree, encode_ledger, canonical_rows
    ledger = capture_tree(freeze / "dist/MarketingWebAnalytics")
    if ledger != canonical_rows(report["frozen"]):
        raise ValueError("Retained tree does not match local diagnostic report")
    raw = encode_ledger(ledger)
    (work / "retained-file-ledger.json").write_bytes(raw)
    (work / "retention-status.json").write_text(json.dumps({
        "status": "PRIVATE DEVELOPMENT FREEZE ONLY",
        "scope": "google", "ledger_sha256": hashlib.sha256(raw).hexdigest(),
        "files": len(ledger), "bytes": sum(row["bytes"] for row in ledger),
        "exe": next(row for row in ledger if row["path"] == "MarketingWebAnalytics.exe"),
        "rights": "PENDING", "msix": "NOT BUILT", "live_google": "NOT TESTED",
        "gui": "NOT TESTED", "installed": "NOT TESTED",
    }, indent=2) + "\n", encoding="utf-8", newline="\n")
    print("Private freeze retained. Do not copy, install, sign, pack or publish without review.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--owner-authorized-private-test", action="store_true", required=True)
    args = parser.parse_args()
    run(args.work)


if __name__ == "__main__":
    main()
