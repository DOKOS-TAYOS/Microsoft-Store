"""Read-only evidence for an already staged RL/DL candidate. Never stage or pack."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

import cp314_pack_only as gate
from cp314_recipe_preflight import WHEEL_FILES, require_target, safe_path, verified

NATIVE = {".exe", ".dll", ".pyd"}
ROOT = Path(__file__).resolve().parent


def report_binding(report, app, raw, stage, entry, raw_sha, stage_sha):
    review = report["stage_review"]
    if (
        report["app"] != app
        or review["app"] != app
        or review["provider_route"] != "app-local"
    ):
        raise ValueError("Unexpected report app/provider")
    for value, expected, label in (
        (report["raw_sha256"], raw_sha, "reported raw"),
        (review["raw_sha256"], raw_sha, "reviewed raw"),
        (gate.fingerprint(raw), raw_sha, "physical raw"),
        (review["stage_sha256"], stage_sha, "reviewed stage"),
        (gate.fingerprint(stage), stage_sha, "physical stage"),
        (report["entry_sha256"], entry, "reported executable"),
        (stage[f"{gate.APP[app][0]}.exe"]["sha256"], entry, "physical executable"),
    ):
        gate.require_hash(value, expected, label)
    if review["raw"] != raw or review["stage"] != stage:
        raise ValueError("Report ledger differs from physical copy")
    if review["final_exclusions"]["assessment"] != "NOT_FOUND":
        raise ValueError("Final exclusion report not cleared")
    return review


def wheel_origins(wheel_root: Path, app: str) -> dict:
    by_sha = defaultdict(list)
    for group in (app, "tools"):
        inventory_sha, lock_sha = WHEEL_FILES[group]
        evidence = ROOT / f"{group}-evidence"
        verified(evidence / "requirements.lock.txt", lock_sha)
        rows = json.loads(verified(evidence / "wheel-inventory.json", inventory_sha))[
            "wheels"
        ]
        for row in rows:
            path = safe_path(wheel_root / group, row["filename"])
            gate.plain(path)
            gate.require_hash(gate.file_sha(path), row["sha256"], path.name)
            if path.stat().st_size != row["bytes"]:
                raise ValueError("Unexpected wheel size")
            with ZipFile(path) as wheel:
                for member in wheel.infolist():
                    if Path(member.filename).suffix.lower() not in NATIVE:
                        continue
                    with wheel.open(member) as stream:
                        digest = hashlib.file_digest(stream, "sha256").hexdigest()
                    origin = {"wheel": row["filename"], "member": member.filename}
                    if origin not in by_sha[digest]:
                        by_sha[digest].append(origin)
    return dict(by_sha)


def runtime_origins(base: Path) -> dict:
    """Matching bytes in the selected installed runtime, not upstream proof."""
    by_sha = defaultdict(list)
    for directory in (base, base / "DLLs"):
        gate.plain(directory, directory=True)
        for path in directory.iterdir():
            if path.suffix.lower() not in NATIVE:
                continue
            gate.plain(path)
            by_sha[gate.file_sha(path)].append(path.relative_to(base).as_posix())
    return dict(by_sha)


def classify(path, digest, review, wheel, runtime):
    name = Path(path).name.casefold()
    if name == f"{gate.APP[review['app']][0].lower()}.exe":
        return {"kind": "reviewed_entry"}
    if (
        review["official_app_local_crt"].get(name) == digest
        and path == f"_internal/{name}"
    ):
        return {"kind": "reviewed_redistributable"}
    if review["app_local_stage_delta"]["consumer_postimages"].get(path) == digest:
        before = review["raw"][path]["sha256"]
        if before not in wheel:
            raise ValueError(f"No wheel origin for reviewed postimage: {path}")
        return {
            "kind": "reviewed_consumer_edit",
            "original_sha256": before,
            "wheel": wheel[before],
        }
    if digest in wheel:
        return {"kind": "exact_wheel_member", "wheel": wheel[digest]}
    if digest in runtime:
        return {"kind": "matching_installed_runtime", "runtime": runtime[digest]}
    return {"kind": "unattributed"}


def review_materials(args):
    require_target()
    gate.separate(args.raw, args.stage, args.report)
    raw, final = gate.ledger(args.raw), gate.ledger(args.stage)
    gate.plain(args.report)
    report_bytes = args.report.read_bytes()
    gate.require_hash(gate.sha(report_bytes), args.report_sha256, "stage report")
    report = json.loads(report_bytes)
    review = report_binding(
        report,
        args.app,
        raw,
        final,
        args.entry_sha256,
        args.raw_sha256,
        args.stage_sha256,
    )
    wheel = wheel_origins(args.wheel_root, args.app)
    runtime = runtime_origins(Path(sys.base_prefix))
    # Read PE metadata only. No imports or execution from the candidate.
    from stage_app_local_crt import native_tools

    _, inspect_pe, *_ = native_tools()
    rows = []
    for path, digest in sorted(final.items()):
        if Path(path).suffix.lower() not in NATIVE:
            continue
        data = (args.stage / path).read_bytes()
        gate.require_hash(gate.sha(data), digest["sha256"], path)
        info = inspect_pe(data)
        if info["machine"] != 0x8664:
            raise ValueError(f"Unexpected native machine: {path}")
        origin = classify(path, digest["sha256"], review, wheel, runtime)
        rows.append(
            {
                "path": path,
                **digest,
                "machine": info["machine"],
                "file_version": info["version"],
                "origin": origin,
            }
        )
    if gate.ledger(args.raw) != raw or gate.ledger(args.stage) != final:
        raise ValueError("Retained raw or stage changed during review")
    counts = {}
    unmatched = []
    for row in rows:
        kind = row["origin"]["kind"]
        counts[kind] = counts.get(kind, 0) + 1
        if kind == "unattributed":
            unmatched.append(row["path"])
    return {
        "scope": "exact retained candidate PE origin and file metadata only; not full SBOM, runtime behavior, legal clearance or pack authorization",
        "app": args.app,
        "raw_sha256": args.raw_sha256,
        "stage_sha256": args.stage_sha256,
        "stage_report_sha256": args.report_sha256,
        "notice_review": review["notice_review"],
        "official_app_local_crt": review["official_app_local_crt"],
        "openblas": report["openblas"],
        "native_counts": counts,
        "unattributed": unmatched,
        "native": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", choices=gate.APP, required=True)
    for name in ("raw", "stage", "report", "wheel-root"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("raw", "stage", "entry", "report"):
        parser.add_argument("--" + name + "-sha256", required=True)
    print(gate.json_bytes(review_materials(parser.parse_args())).decode(), end="")


if __name__ == "__main__":
    main()
