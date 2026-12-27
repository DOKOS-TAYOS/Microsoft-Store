"""Review a future official Pillow wheel against the exact RL/DL reference.

Read-only: no extraction, install, lock edits, builds or release authorization.
The report is a focused delta for human review, not a vulnerability waiver.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

from cp314_recipe_preflight import ROOT, WHEEL_FILES, verified
from packaging.tags import Tag
from packaging.utils import parse_wheel_filename
from packaging.version import Version
from verify_target import pypi_record, verify_group

# Reuse the repository's passive wheel readers without changing their project.
sys.path.insert(0, str(ROOT.parent / "TransToolsMSIX"))
from inspect_locked_wheels import machine, member_hash
from record_wheelhouse import wheel_record

GHSA = "GHSA-rr9w-vmjp-9cg9"
CVE = "CVE-2026-137940"
ADVISORY_URL = (
    "https://raw.githubusercontent.com/github/advisory-database/main/"
    f"advisories/github-reviewed/2026/12/{GHSA}/{GHSA}.json"
)
BASE_VERSION = "13.0.0"
EXPECTED_TAG = Tag("cp314", "cp314", "win_amd64")


def require_fixed(advisory: dict, version: Version) -> str:
    """Require explicit fixed-boundary confirmation; unknown ranges need review."""
    if (
        advisory.get("id") != GHSA
        or CVE not in advisory.get("aliases", [])
        or advisory.get("withdrawn")
        or advisory.get("database_specific", {}).get("github_reviewed") is not True
    ):
        raise ValueError("Unrecognized or withdrawn canonical advisory")
    affected = advisory.get("affected", [])
    if len(affected) != 1 or affected[0].get("package") != {
        "ecosystem": "PyPI",
        "name": "pillow",
    }:
        raise ValueError("Changed advisory scope; review manually")
    ranges = affected[0].get("ranges", [])
    if len(ranges) != 1 or ranges[0].get("type") != "ECOSYSTEM":
        raise ValueError("Changed advisory ranges; review manually")
    events = ranges[0].get("events", [])
    if (
        len(events) != 2
        or events[0] != {"introduced": "0"}
        or set(events[-1]) != {"fixed"}
    ):
        raise ValueError("No unambiguous published fixed boundary; keep waiting")
    fixed = Version(events[1]["fixed"])
    if fixed <= Version(BASE_VERSION) or version < fixed:
        raise ValueError("Wheel is below the reviewed fixed boundary")
    if any(Version(v) == version for v in affected[0].get("versions", [])):
        raise ValueError("Candidate appears in explicit affected versions")
    return str(fixed)


def fetch_advisory() -> dict:
    with urlopen(ADVISORY_URL, timeout=30) as reply:
        return json.load(reply)


def wheel_members(path: Path, record: dict, field: str) -> dict:
    """Normalize the changing dist-info directory, not actual native paths."""
    result = {}
    with ZipFile(path) as archive:
        for name in record[field]:
            key = re.sub(r"^[^/]+\.dist-info/", "DIST-INFO/", name)
            if key in result:
                raise ValueError("Duplicate normalized wheel member")
            info = archive.getinfo(name)
            row = {
                "member": name,
                "bytes": info.file_size,
                "sha256": member_hash(archive, name),
            }
            if field == "native_member_candidates":
                row["format"] = machine(archive, name)
            result[key] = row
    return result


def member_delta(before: dict, after: dict) -> dict:
    return {
        "unchanged": sorted(
            k
            for k in before.keys() & after.keys()
            if before[k]["sha256"] == after[k]["sha256"]
        ),
        "added": {k: after[k] for k in sorted(after.keys() - before.keys())},
        "removed": {k: before[k] for k in sorted(before.keys() - after.keys())},
        "changed": {
            k: {"before": before[k], "after": after[k]}
            for k in sorted(before.keys() & after.keys())
            if before[k]["sha256"] != after[k]["sha256"]
        },
    }


def reviewed_groups(old: dict, new: dict) -> dict:
    groups = {}
    for group in ("rl", "dl"):
        inventory_hash, lock_hash = WHEEL_FILES[group]
        folder = ROOT / f"{group}-evidence"
        rows = json.loads(verified(folder / "wheel-inventory.json", inventory_hash))[
            "wheels"
        ]
        verified(folder / "requirements.lock.txt", lock_hash)
        if [r for r in rows if r["name"] == "pillow"] != [old]:
            raise ValueError(f"{group}: baseline differs from the exact reviewed wheel")
        proposed = [new if r["name"] == "pillow" else r for r in rows]
        # Check both existing Windows dependency graphs with only Pillow changed.
        verification = verify_group(group, proposed)
        groups[group] = {
            "previous_inventory_sha256": inventory_hash,
            "previous_lock_sha256": lock_hash,
            "unchanged_wheels": len(rows) - 1,
            "verification": verification,
            "proposed_pillow_requirement": f"pillow=={new['version']} --hash=sha256:{new['sha256']}",
        }
    return groups


def review(old_path: Path, new_path: Path) -> dict:
    if any(p.is_symlink() or not p.is_file() for p in (old_path, new_path)):
        raise ValueError("Require regular original wheel files")
    old, new = wheel_record(old_path), wheel_record(new_path)
    if old["name"] != "pillow" or old["version"] != BASE_VERSION:
        raise ValueError("Expected the locked Pillow 13.0.0 baseline")
    name, version, build, tags = parse_wheel_filename(new_path.name)
    if (
        name != "pillow"
        or new["name"] != "pillow"
        or str(version) != new["version"]
        or version <= Version(BASE_VERSION)
        or version.is_prerelease
        or version.is_devrelease
        or version.local is not None
        or build
        or tags != {EXPECTED_TAG}
    ):
        raise ValueError(
            "Require a newer official conventional Windows CP314 x64 wheel"
        )
    advisory = fetch_advisory()
    fixed = require_fixed(advisory, version)
    official = pypi_record(new)
    groups = reviewed_groups(old, new)
    native_before = wheel_members(old_path, old, "native_member_candidates")
    native_after = wheel_members(new_path, new, "native_member_candidates")
    notices_before = wheel_members(old_path, old, "notice_member_candidates")
    notices_after = wheel_members(new_path, new, "notice_member_candidates")
    if (
        not notices_after
        or not native_after
        or any(row["format"] != "PE-0x8664" for row in native_after.values())
    ):
        raise ValueError("Unexpected notice/native roster; separate review required")
    return {
        "status": "DELTA_REVIEW_REQUIRED_NOT_APPROVED_FOR_BUILD",
        "advisory": {
            "url": ADVISORY_URL,
            "id": GHSA,
            "modified": advisory.get("modified"),
            "fixed_version": fixed,
        },
        "old": old,
        "new": new,
        "official_artifact": official,
        "groups": groups,
        "native_delta": member_delta(native_before, native_after),
        "notice_delta": member_delta(notices_before, notices_after),
        "scope": "Pillow input only: review native versions, notices and current advisories; no installed or frozen inclusion claim",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old-wheel", type=Path, required=True)
    parser.add_argument("--new-wheel", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = review(args.old_wheel, args.new_wheel)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, indent=2)
        stream.write("\n")
    print(
        "Official wheel and known advisory boundary checked; review deltas before changing any locks."
    )


if __name__ == "__main__":
    main()
