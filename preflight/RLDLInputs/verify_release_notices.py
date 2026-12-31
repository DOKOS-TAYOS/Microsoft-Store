"""Verify retained project, input-wheel and runtime notices before packaging."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RUNTIME_PREVIEW_SHA = "fba88a043af25338166ff52cb7802f455627e7e29620542bdf271cc5b18fc0d5"
WHEEL_PREVIEW_SHA = "a30290af8b615f77028272308bd56e0fa07d86cdd7308631e3c72babc970f5f3"
WHEEL_GATE_SHA = "15aa9de72dae40d0bcc20a88d71d096e25528527bd12a29c03aef0cc807adb5b"
APPS = {"rl": ("RegressionLab", "LICENSE"), "dl": ("DifferentialLab", "license.md")}


def normalized(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def require(
    files: dict, path: str, expected_hash: str, expected_size: int | None = None
) -> None:
    row = files.get(path)
    if (
        row is None
        or row.get("sha256") != expected_hash
        or (expected_size is not None and row.get("bytes") != expected_size)
    ):
        raise ValueError(f"Missing or changed notice: {path}")


def review_notices(raw: dict, final: dict, stage: Path, app: str, version: str) -> dict:
    """Check exact notice bytes; additions allowed without re-freezing.

    This is not a determination that every notice applies, or that its
    presence by itself satisfies any source or redistribution obligation.
    Existing raw notice bytes may not be silently removed or changed.
    """
    for path, row in raw.items():
        if path.startswith("licenses/") and final.get(path) != row:
            raise ValueError(f"Raw notice was removed or altered: {path}")
    name, own_license = APPS[app]
    spec = json.loads((ROOT / "integrated" / name / "source.json").read_bytes())
    if spec["proposed_store_version"] != version:
        raise ValueError("Notice review does not match the candidate version")
    project = spec["project_notice_sha256"]
    if set(project) != {own_license, "NOTICE", "THIRD_PARTY_LICENSES.md"}:
        raise ValueError("Unexpected project notice roster")
    for path, digest in project.items():
        require(final, f"licenses/{path}", digest)

    index_path = "licenses/runtime/REFERENCE_INDEX.json"
    require(final, index_path, RUNTIME_PREVIEW_SHA)
    data = (stage / index_path).read_bytes()
    if hashlib.sha256(data).hexdigest() != RUNTIME_PREVIEW_SHA:
        raise ValueError("Runtime reference changed during notice check")
    index = json.loads(data)
    if index["status"] != "NOT_APPROVED_FOR_BUILD":
        raise ValueError("Unrecognized runtime notice reference")
    for row in index["files"]:
        path = f"licenses/runtime/{row['path']}"
        require(final, path, row["sha256"], row["bytes"])

    wheel_reference = (ROOT / "wheel-notice-gate.json").read_bytes()
    if hashlib.sha256(wheel_reference).hexdigest() != WHEEL_GATE_SHA:
        raise ValueError("Wheel notice reference hash mismatch")
    data = json.loads(wheel_reference)
    if (
        data["status"] != "REFERENCE_NOT_CLEARANCE"
        or data["wheel_notice_preview_sha256"] != WHEEL_PREVIEW_SHA
    ):
        raise ValueError("Unexpected wheel notice reference")
    # Distribution metadata names can vary in case or punctuation. Preserve
    # every original wheel member path and its bytes within that attribution.
    actual = {}
    for path, row in final.items():
        parts = path.split("/", 3)
        if len(parts) == 4 and parts[:2] == ["licenses", "dependencies"]:
            key = (normalized(parts[2]), parts[3])
            if key in actual:
                raise ValueError(f"Duplicate dependency notice attribution: {path}")
            actual[key] = (path, row)
    counts = {}
    for group in (app, "tools"):
        count = 0
        for wheel in data["groups"][group]:
            for notice in wheel["notices"]:
                key = (normalized(wheel["name"]), notice["member"])
                match = actual.get(key)
                if match is None:
                    raise ValueError(
                        f"Missing wheel notice: {wheel['name']}/{notice['member']}"
                    )
                require(final, match[0], notice["sha256"], notice["bytes"])
                count += 1
        counts[group] = count
    return {
        "scope": "exact notice preservation only, not redistribution clearance",
        "project_files": len(project),
        "runtime_reference_files": len(index["files"]),
        "wheel_notice_files": counts,
    }
