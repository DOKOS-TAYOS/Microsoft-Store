"""Read-only vulnerability surveillance of recorded Store input snapshots."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.error import URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
OSV = "https://api.osv.dev/v1/querybatch"
NVD = "https://services.nvd.nist.gov/rest/json/cves/2.0"
APPS = {
    "RegressionLab", "DifferentialLab", "Tensor Network Editor", "TransTools",
    "Marketing Web Analytics", "Message Extraction Pipeline",
}
STAGES = {"published_reference", "certified_reference", "private_reference", "diagnostic_reference", "proposed", "published_verified", "private_verified", "certified_verified"}
ROLES = {"environment_or_candidate", "build_or_freezer_environment", "payload_verified"}
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+!-]*\Z")
HEX = re.compile(r"[0-9a-f]{64}\Z")
SHA = re.compile(r"[0-9a-f]{40}\Z")
ADVISORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,100}\Z")
Pair = tuple[str, str]
Fetch = Callable[[str, dict[str, Any] | None], dict[str, Any]]


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def validate(data: dict[str, Any]) -> None:
    require(data.get("schema") == 1, "Unsupported inventory schema")
    seen: set[str] = set()
    covered: set[str] = set()
    for row in data["snapshots"]:
        ident = row["id"]
        require(bool(TOKEN.fullmatch(ident)) and ident not in seen, "Invalid/duplicate snapshot ID")
        seen.add(ident)
        covered.add(row["app"])
        require(row["stage"] in STAGES, f"Invalid snapshot stage: {ident}")
        require(bool(row["version"] and row["sources"] and row["evidence_scope"]), f"Missing provenance: {ident}")
        for source in row["sources"]:
            require(bool(SHA.fullmatch(source["ref"]) and HEX.fullmatch(source["sha256"])), f"Unbound source: {ident}")
            path = Path(source["path"])
            require(not path.is_absolute() and ".." not in path.parts, f"Invalid source path: {ident}")
        require(bool(row["packages"] and row["native"]), f"Empty inventory: {ident}")
        names: set[str] = set()
        for package in row["packages"]:
            name, version = package["name"], package["version"]
            require(bool(TOKEN.fullmatch(name) and TOKEN.fullmatch(version)), f"Invalid pin: {ident}")
            require(name == re.sub(r"[-_.]+", "-", name).lower() and name not in names, f"Noncanonical or duplicate package: {ident}")
            require(package["role"] in ROLES, f"Invalid package role: {ident}")
            names.add(name)
        cpes: set[str] = set()
        for native in row["native"]:
            cpe = native["cpe"]
            parts = cpe.split(":")
            require(len(parts) == 13 and parts[:3] == ["cpe", "2.3", "a"] and parts[5] == native["version"] and bool(TOKEN.fullmatch(parts[5])), f"Invalid native pin: {ident}")
            require(cpe not in cpes, f"Duplicate CPE: {ident}")
            cpes.add(cpe)
        require(isinstance(row["gaps"], list), f"Missing coverage declaration: {ident}")
        if row["stage"].endswith("_reference") or row["stage"] == "proposed":
            require(bool(row["gaps"]), f"Reference must declare coverage gaps: {ident}")
    require(APPS <= covered, "A registered Store application is missing")
    for watch in data["release_watch"]:
        require(bool(TOKEN.fullmatch(watch["name"]) and TOKEN.fullmatch(watch["version"])), "Invalid release watch")
        require(bool(watch["abi"]) and all(re.fullmatch(r"cp[0-9]+", abi) for abi in watch["abi"]), "Invalid target ABI")


def request_json(url: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    body = json.dumps(payload).encode() if payload is not None else None
    req = Request(url, data=body, headers={"Content-Type": "application/json", "User-Agent": "Store-maintenance-monitor/1.0"})
    # No credentials, uploads, downloads of package bytes, or subprocesses.
    with urlopen(req, timeout=30) as response:
        raw = response.read(16 * 1024 * 1024 + 1)
    require(len(raw) <= 16 * 1024 * 1024, "Advisory response too large")
    result = json.loads(raw)
    require(isinstance(result, dict), "Invalid advisory response")
    return result


def osv_query(pairs: list[Pair], fetch: Fetch = request_json) -> dict[Pair, list[str]]:
    results: dict[Pair, set[str]] = {pair: set() for pair in pairs}
    for start in range(0, len(pairs), 100):
        pending = [(pair, None) for pair in pairs[start : start + 100]]
        for _ in range(10):
            queries = []
            for (name, version), page in pending:
                query = {"package": {"name": name, "ecosystem": "PyPI"}, "version": version}
                if page:
                    query["page_token"] = page
                queries.append(query)
            response = fetch(OSV, {"queries": queries})
            rows = response.get("results")
            require(isinstance(rows, list) and len(rows) == len(pending), "OSV returned incomplete results")
            next_pending = []
            for (pair, previous), row in zip(pending, rows, strict=True):
                require(isinstance(row, dict) and set(row) <= {"vulns", "next_page_token"}, "Unexpected OSV result schema")
                for item in row.get("vulns", []):
                    ident = item["id"]
                    require(bool(ADVISORY.fullmatch(ident)), "Invalid OSV ID")
                    results[pair].add(ident)
                token = row.get("next_page_token")
                if token:
                    require(isinstance(token, str) and token != previous, "Repeated OSV page token")
                    next_pending.append((pair, token))
            pending = next_pending
            if not pending:
                break
        require(not pending, "OSV pagination exceeded bounded limit")
    return {pair: sorted(ids) for pair, ids in results.items()}


def nvd_query(cpes: list[str], fetch: Fetch = request_json, pause: Callable[[float], None] = time.sleep) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {}
    for cpe in cpes:
        ids: set[str] = set()
        offset = 0
        for _ in range(10):
            params = urlencode({"cpeName": cpe, "resultsPerPage": 1000, "startIndex": offset}) + "&isVulnerable"
            response = fetch(f"{NVD}?{params}", None)
            # Public API pacing, including between distinct component queries.
            pause(6.5)
            rows = response["vulnerabilities"]
            total = response["totalResults"]
            require(isinstance(total, int) and total >= 0 and response["startIndex"] == offset and isinstance(rows, list), "Invalid NVD pagination")
            for row in rows:
                ident = row["cve"]["id"]
                require(bool(re.fullmatch(r"CVE-[0-9]{4}-[0-9]+", ident)), "Invalid CVE ID")
                ids.add(ident)
            offset += len(rows)
            if offset >= total:
                break
            require(bool(rows), "Incomplete NVD result")
        require(offset >= total, "NVD pagination exceeded bounded limit")
        result[cpe] = sorted(ids)
    return result


def release_watch(watches: list[dict[str, Any]], fetch: Fetch = request_json) -> list[dict[str, Any]]:
    results = []
    for watch in watches:
        name, version = watch["name"], watch["version"]
        # Project-level metadata avoids treating a 404 for an unpublished version as a clean check.
        data = fetch(f"https://pypi.org/pypi/{quote(name)}/json", None)
        releases = data["releases"]
        require(isinstance(releases, dict), "Invalid PyPI release metadata")
        files = releases.get(version, [])
        found = []
        for abi in watch["abi"]:
            if any(not f.get("yanked", True) and f.get("filename", "").endswith(f"-{abi}-{abi}-win_amd64.whl") for f in files):
                found.append(abi)
        results.append({"name": name, "version": version, "expected_abis": watch["abi"], "available_abis": found, "ready_for_review": bool(found)})
    return results


def scan(data: dict[str, Any], include_native: bool, fetch: Fetch = request_json, pause: Callable[[float], None] = time.sleep) -> dict[str, Any]:
    validate(data)
    pairs: dict[Pair, list[dict[str, str]]] = defaultdict(list)
    cpes: dict[str, list[str]] = defaultdict(list)
    coverage = []
    for snapshot in data["snapshots"]:
        for p in snapshot["packages"]:
            pairs[(p["name"], p["version"])].append({"snapshot": snapshot["id"], "role": p["role"]})
        for n in snapshot["native"]:
            cpes[n["cpe"]].append(snapshot["id"])
        coverage.append({k: snapshot[k] for k in ("id", "app", "stage", "version", "evidence_scope", "gaps")})
    report: dict[str, Any] = {"created_utc": datetime.now(timezone.utc).isoformat(), "coverage": coverage, "unique_pypi_pairs": len(pairs), "unique_native_cpes": len(cpes), "native_check": "not_scheduled", "errors": [], "pypi_matches": [], "native_matches": [], "release_watch": []}
    try:
        results = osv_query(sorted(pairs), fetch)
        report["osv_check"] = "completed"
        report["pypi_matches"] = [{"name": name, "version": version, "advisories": ids, "snapshots": pairs[(name, version)]} for (name, version), ids in results.items() if ids]
    except (OSError, URLError, ValueError, KeyError, TypeError) as exc:
        report["osv_check"] = "incomplete"
        report["errors"].append(f"OSV: {type(exc).__name__}")
    if include_native:
        try:
            native_results = nvd_query(sorted(cpes), fetch, pause)
            report["native_check"] = "completed"
            report["native_matches"] = [{"cpe": cpe, "advisories": ids, "snapshots": cpes[cpe]} for cpe, ids in native_results.items() if ids]
        except (OSError, URLError, ValueError, KeyError, TypeError) as exc:
            report["native_check"] = "incomplete"
            report["errors"].append(f"NVD: {type(exc).__name__}")
    try:
        report["release_watch"] = release_watch(data["release_watch"], fetch)
    except (OSError, URLError, ValueError, KeyError, TypeError) as exc:
        report["errors"].append(f"PyPI release watch: {type(exc).__name__}")
    return report


def summary(report: dict[str, Any]) -> str:
    lines = ["# Store security surveillance", "", "Version matches require applicability review; no package is rebuilt or changed.", "", f"OSV: **{report['osv_check']}** — {report['unique_pypi_pairs']} unique version pairs. NVD: **{report['native_check']}** — {report['unique_native_cpes']} registered CPEs.", "", "## Advisory matches (not confirmed exploitation)"]
    for row in report["pypi_matches"]:
        ids = ", ".join(row["advisories"])
        snapshots = ", ".join(f"{s['snapshot']} ({s['role']})" for s in row["snapshots"])
        lines.append(f"- {row['name']} {row['version']}: {ids} — {snapshots}")
    for row in report["native_matches"]:
        lines.append(f"- {row['cpe']}: {', '.join(row['advisories'])} — {', '.join(row['snapshots'])}")
    if not report["pypi_matches"] and not report["native_matches"]:
        lines.append("No matches returned by completed queries; incomplete/unqueried surfaces are not cleared.")
    lines.extend(["", "## Fixed-release watch"])
    for row in report["release_watch"]:
        abis = ", ".join(row["available_abis"]) or "none"
        lines.append(f"- {row['name']} {row['version']}: compatible named Windows wheel tags seen: {abis}; review only, no automatic adoption.")
    lines.extend(["", "## Coverage and outstanding gaps"])
    for row in report["coverage"]:
        lines.append(f"- {row['id']} — {row['stage']}: {row['evidence_scope']}")
        for gap in row["gaps"]:
            lines.append(f"  - {gap}")
    if report["errors"]:
        lines.extend(["", "## Incomplete checks", *[f"- {error}" for error in report["errors"]]])
    return "\n".join(lines) + "\n"


def result_code(report: dict[str, Any]) -> int:
    if report["errors"]:
        return 2
    if report["pypi_matches"] or report["native_matches"] or any(r["ready_for_review"] for r in report["release_watch"]):
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate", action="store_true", help="Offline inventory validation only")
    parser.add_argument("--native", action="store_true", help="Also query NVD for registered exact CPE versions")
    parser.add_argument("--out", type=Path, default=Path("security-report.json"))
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args()
    raw = (ROOT / "inventory.json").read_bytes()
    data = json.loads(raw)
    validate(data)
    if args.validate:
        print(f"Validated {len(data['snapshots'])} snapshots across {len({s['app'] for s in data['snapshots']})} applications")
        return 0
    report = scan(data, args.native)
    report["inventory_sha256"] = hashlib.sha256(raw).hexdigest()
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    rendered = summary(report)
    if args.summary:
        with args.summary.open("a", encoding="utf-8") as file:
            file.write(rendered)
    print(rendered)
    return result_code(report)


if __name__ == "__main__":
    sys.exit(main())
