"""Deterministic notices and review gates for the Win32 app-local Store build."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from system_runtime import SYSTEM_NAMES

NOTICE = "licenses/THIRD_PARTY_BINARY_MODIFICATIONS.txt"
INPUTS = (
    ".github/workflows/store-build.yml",
    "scripts/inspect_vclibs.py",
    "scripts/probe_win32_runtime.py",
    "scripts/runtime_review.py",
    "scripts/release_evidence.py",
    "scripts/test_msix_install.ps1",
    "scripts/system_runtime.py",
    "scripts/installed_workflow.py",
)


def modification_notice(report: dict[str, Any]) -> bytes:
    """Describe the actual modifications, without machine-specific paths or dates."""
    lines = [
        "THIRD-PARTY BINARY MODIFICATIONS",
        "",
        "The following third-party binaries were modified for this Windows package.",
        "Only PE import library names were adapted to the original Microsoft Visual",
        "C++ Runtime filenames. No intentional numerical algorithm changes were made.",
        "Upstream license and attribution texts are retained in the package.",
        "The Microsoft REDIST binaries listed below were copied without modification.",
        "This notice does not grant rights to the Microsoft binaries.",
        "",
        "Modified third-party files:",
    ]
    for item in sorted(report["edited_consumers"], key=lambda x: x["path"]):
        lines.extend((item["path"], f"  Original SHA-256: {item['before']}",
                      f"  Modified SHA-256: {item['after']}"))
    lines.extend(("", "Original Microsoft REDIST binaries:"))
    for item in sorted(report["runtime"], key=lambda x: x["name"]):
        lines.append(f"{item['name']} {'.'.join(map(str, item['version']))} SHA-256: {item['sha256']}")
    lines.extend(("", "The original wheel RECORD files describe upstream distributions, not the",
                  "modified frozen application. See the modification list above.", ""))
    return "\n".join(lines).encode("utf-8")


def runtime_scope(package: dict[str, Any], output: Path, root: Path) -> dict[str, Any]:
    """Bind actual package contents, original REDIST identity and recipe to review."""
    report = json.loads((output / "win32-runtime-probe.json").read_text(encoding="utf-8"))
    signatures = json.loads((output / "redist-signatures.json").read_text(encoding="utf-8-sig"))
    if report["status"] != "built-experimental-only" or report["candidate_sha256"] != package["sha256"]:
        raise ValueError("Runtime report does not match final MSIX")
    files = {item["path"]: item for item in package["files"]}
    system = report["system_runtime"]
    removed = [item["path"] for item in system["removed"]]
    if len(removed) != len(set(removed)) or any(
            path != f"_internal/{Path(path).name}" or Path(path).name.lower() not in SYSTEM_NAMES
            for path in removed):
        raise ValueError("Invalid removed system-runtime inventory")
    if any(Path(path).name.lower() == "ucrtbase.dll" or Path(path).name.lower().startswith("api-ms-win-")
           for path in files):
        raise ValueError("Unexpected bundled Windows system runtime")
    notice_hash = hashlib.sha256(modification_notice(report)).hexdigest()
    if files[NOTICE]["sha256"] != notice_hash:
        raise ValueError("Missing or inconsistent binary modification notice")
    signed = {item["name"].lower(): item for item in signatures}
    runtime = []
    for item in report["runtime"]:
        name = item["name"]
        sig = signed[name.lower()]
        if (sig["status"] != "Valid" or sig["sha256"].lower() != item["sha256"]
                or files[f"_internal/{name}"]["sha256"] != item["sha256"]
                or not re.search(r"^CN=Microsoft (Corporation|Windows|Windows Software Compatibility Publisher)(,|$)", sig["signer"])
                or not re.search(r"(?:^|, )O=Microsoft Corporation(?:,|$)", sig["signer"])):
            raise ValueError(f"REDIST signature or hash evidence differs: {name}")
        runtime.append({"name": name, "version": item["version"], "sha256": item["sha256"],
                        "signer": sig["signer"]})
    for item in report["edited_consumers"]:
        if files[item["path"]]["sha256"] != item["after"]:
            raise ValueError(f"Modified binary differs: {item['path']}")
    for item in report["historical_wheel_records"]:
        if files[item["path"]]["sha256"] != item["sha256"]:
            raise ValueError(f"Original wheel metadata differs: {item['path']}")
    return {
        "manifest": dict(files["AppxManifest.xml"]),
        "packaging_inputs": {path: hashlib.sha256((root / path).read_bytes()).hexdigest() for path in INPUTS},
        "modification_notice": dict(files[NOTICE]),
        "runtime": sorted(runtime, key=lambda x: x["name"]),
        "modified_consumers": sorted(report["edited_consumers"], key=lambda x: x["path"]),
        "original_wheel_records": sorted(report["historical_wheel_records"], key=lambda x: x["path"]),
        "system_runtime_policy": {"minimum_windows": system["minimum_windows"], "removed_paths": sorted(removed)},
    }


def verify_wack(path: Path) -> None:
    """Reject incomplete reports and mandatory failures; retain warnings for review."""
    root = ET.parse(path).getroot()
    if (root.tag != "REPORT" or root.get("PARTIAL_RUN") != "FALSE"
            or root.get("OVERALL_RESULT") not in {"PASS", "WARNING"}):
        raise ValueError("Incomplete or unsuccessful WACK report")
    tests = root.findall("./REQUIREMENTS/REQUIREMENT/TEST")
    mandatory = [t for t in tests if t.get("OPTIONAL") == "FALSE"]
    if not mandatory or any(t.get("OPTIONAL") not in {"TRUE", "FALSE"} for t in tests):
        raise ValueError("Missing mandatory WACK results")
    failed = [t.get("NAME") for t in mandatory if t.findtext("RESULT") not in {"PASS", "WARNING"}]
    if failed:
        raise ValueError(f"Mandatory WACK checks did not pass: {failed}")
    print(f"Mandatory WACK checks: {len(mandatory)}; warnings: "
          f"{[t.get('NAME') for t in mandatory if t.findtext('RESULT') == 'WARNING']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wack", type=Path, required=True)
    verify_wack(parser.parse_args().wack)
