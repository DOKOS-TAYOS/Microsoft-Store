"""Prepare additive ILP64 reference texts for a private final assembly.

Read exact retained TARs and staged Git texts; do not extract a source tree,
change a payload, authorize redistribution, or create a release. This gate
only applies when the reviewed ILP64 DLL and original notice remain unchanged.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import tarfile
from typing import Any

from derive_tne import file_sha, inventory_digest, require, row, safe_path, sha
from collect_tne_notices import git_text
from prepare_tt_exact_source_archives import git_blob, plain_root

PLAN = "docs/evidence/shared-ilp64-recipient-materials-step70.json"
PLAN_SHA = "c2b2ff94dd03e121a1f882a28c08af36342294ba4507fd3803d578f03b2b0dbc"
PREFIX = "licenses/runtime/cp314-native-supplement/OpenBLAS-ILP64-0.3.34.237.2/"


def load_plan(hub: Path) -> dict[str, Any]:
    data = (hub / PLAN).read_bytes().replace(b"\r\n", b"\n")
    require(sha(data) == PLAN_SHA, "Unreviewed ILP64 plan")
    return json.loads(data)


def collect(hub: Path, sources: Path, plan: dict[str, Any]) -> dict[str, bytes]:
    """Check retained TAR identities and verify the exact 15 staged texts."""
    sources = plain_root(sources)
    files = plan["notice_files"]
    require(len(files) == 15, "Unexpected ILP64 notice count")
    archives = {r["file"]: r for r in plan["private_source_inputs"]}
    output: dict[str, bytes] = {}
    archive_rows: dict[str, dict[str, bytes]] = {}
    for r in files:
        name = safe_path(r["tne_destination"])
        require(name.startswith(PREFIX + "references/") and
                name.casefold() not in {p.casefold() for p in output}, "Invalid notice destination")
        data = git_text(hub, name, r["sha256"], r["bytes"])
        require(git_blob(data) == r["git_blob"], "Staged notice Git blob differs")
        if r["source_kind"] == "tar_member":
            selected = archive_rows.setdefault(safe_path(r["archive"]), {})
            member = safe_path(r["member"])
            require(member not in selected, "Duplicate selected TAR member")
            selected[member] = data
        else:
            require(r["source_kind"] == "hub_file", "Unknown notice origin")
            require(git_text(hub, safe_path(r["source"]), r["sha256"], r["bytes"]) == data,
                    "Toolchain reference differs")
        output[name] = data
    require(len(archive_rows) == 2 and sum(map(len, archive_rows.values())) == 7,
            "Unexpected TAR selection")
    for name, members in archive_rows.items():
        path = sources / name
        spec = archives[name]
        require(not path.is_symlink() and path.is_file() and path.stat().st_size == spec["bytes"]
                and file_sha(path) == spec["sha256"], "Retained source archive differs")
        found: set[str] = set()
        with tarfile.open(path, "r:") as archive:
            for info in archive:
                if info.name not in members:
                    continue
                expected = members[info.name]
                require(info.name not in found and info.isfile() and info.size == len(expected),
                        "Unexpected selected TAR member")
                stream = archive.extractfile(info)
                require(stream is not None and stream.read() == expected, "Selected TAR member differs")
                found.add(info.name)
        require(found == set(members), "Incomplete selected TAR members")
    return output


def project(base: dict[str, dict[str, Any]], notices: dict[str, bytes],
            plan: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Return a new inventory; never remove or replace an existing row."""
    app = plan["applies_to"]
    dll = [r for p, r in base.items() if p.startswith("_internal/numpy.libs/")
           and p.endswith(".dll") and r["sha256"] == app["dll_sha256"]]
    original = app["retain_original_notice"]
    require(len(dll) == 1 and base.get(original["path"]) == original,
            "Unchanged ILP64 DLL and original wheel notice required")
    expected = {r["tne_destination"]: {"path": r["tne_destination"], "bytes": r["bytes"],
                                       "sha256": r["sha256"]} for r in plan["notice_files"]}
    additions = {p: row(p, data) for p, data in notices.items()}
    require(additions == expected, "ILP64 notice projection differs")
    require(not {p.casefold() for p in base} & {p.casefold() for p in additions},
            "Existing notice destination collision")
    return {**base, **additions}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("hub", "source-dir", "base-inventory", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--base-inventory-sha256", required=True)
    args = parser.parse_args()
    hub = plain_root(args.hub)
    sources = plain_root(args.source_dir)
    base_file = args.base_inventory.resolve(strict=True)
    out = plain_root(args.output, False)
    require(all(not out.is_relative_to(p) and not p.is_relative_to(out)
                for p in (hub, sources, base_file)), "Separate fresh private output required")
    raw = base_file.read_bytes()
    require(len(raw) <= 16 * 1024**2 and sha(raw) == args.base_inventory_sha256,
            "Base inventory identity differs")
    rows = json.loads(raw)
    base = {safe_path(r["path"]): r for r in rows}
    require(len(base) == len(rows) == len({p.casefold() for p in base}), "Duplicate inventory path")
    plan = load_plan(hub)
    notices = collect(hub, sources, plan)
    expected = project(base, notices, plan)
    out.mkdir()
    for name, data in sorted(notices.items()):
        path = out / "additions" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)
    index = (json.dumps(sorted(expected.values(), key=lambda r: r["path"]), indent=2) + "\n").encode()
    (out / "projected-inventory.json").write_bytes(index)
    print(json.dumps({"scope": "Additive private notice projection, no payload or rights clearance",
                      "additional_files": len(notices), "files": len(expected),
                      "bytes": sum(r["bytes"] for r in expected.values()),
                      "inventory_sha256": sha(index), "canonical_digest": inventory_digest(expected)}, indent=2))


if __name__ == "__main__":
    main()
