"""Private notice-only TNE derivative; no freeze, execution, or redistribution."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys
from typing import Any

from assemble_tne import link, verify
from collect_tne_notices import git_text
from derive_tne import file_sha, inventory_digest, require, row, sha
from prepare_tne_step81 import encode, inventory

PLAN = "docs/evidence/tne-step83-notice-delta.json"
PLAN_SHA = "d1a9a0012c59222fe518f36d955b325469574efaef4a3fff5d7a1013e8177057"
PREFIX = (
    "licenses/runtime/cp314-native-supplement/"
    "OpenBLAS-ILP64-0.3.34.237.2/references/gcc-10.3.0/"
)
NAMES = {
    PREFIX + "COPYING.LIB",
    PREFIX + "libbacktrace/SOURCE-NOTICES.txt",
    PREFIX + "soft-fp/SOURCE-NOTICES.txt",
}


def load_delta(hub: Path) -> dict[str, Any]:
    raw = (hub / PLAN).read_bytes().replace(b"\r\n", b"\n")
    require(sha(raw) == PLAN_SHA, "Unreviewed step83 notice delta")
    return json.loads(raw)


def project(raw: bytes, plan: dict[str, Any]) -> dict[str, dict[str, Any]]:
    base = inventory(raw)
    require(
        plan["schema"] == "tne-step83-notice-addition-v1"
        and sha(raw) == plan["base_inventory_sha256"]
        and inventory_digest(base) == plan["base_canonical_digest"],
        "Step81 baseline differs",
    )
    added = inventory(json.dumps(plan["add_notice_rows"]).encode())
    require(
        set(added) == NAMES
        and not {p.casefold() for p in base} & {p.casefold() for p in added}
        and all(r["bytes"] > 0 for r in added.values()),
        "Unexpected or colliding notice rows",
    )
    result = base | added
    native = {p: r for p, r in result.items() if not p.startswith("licenses/")}
    require(
        plan["result"] == {
            "inventory_sha256": sha(encode(result)),
            "canonical_digest": inventory_digest(result),
            "files": len(result),
            "bytes": sum(r["bytes"] for r in result.values()),
            "native_count": len(native),
            "native_digest": inventory_digest(native),
        },
        "Independent step83 inventory differs",
    )
    return result


def notice_material(hub: Path, plan: dict[str, Any]) -> dict[str, bytes]:
    return {
        r["path"]: git_text(hub, r["path"], r["sha256"], r["bytes"])
        for r in plan["add_notice_rows"]
    }


def materialize(hub: Path, base_root: Path, roster: Path, out: Path) -> None:
    require(
        not any(link(p) for p in (base_root, roster, out)) and not out.exists(),
        "Use fresh private roots without links",
    )
    base_root, roster = base_root.resolve(strict=True), roster.resolve(strict=True)
    out = out.parent.resolve(strict=True) / out.name
    require(
        all(
            not out.is_relative_to(p) and not p.is_relative_to(out)
            for p in (hub, base_root, roster)
        ),
        "Output must be disjoint",
    )
    plan = load_delta(hub)
    raw = roster.read_bytes()
    expected = project(raw, plan)
    base = inventory(raw)
    verify(base_root, base)
    notices = notice_material(hub, plan)
    require(
        all(row(p, data) == expected[p] for p, data in notices.items()),
        "Notice bytes differ",
    )
    out.mkdir()
    dest = out / "payload"
    shutil.copytree(base_root, dest, symlinks=True)
    verify(dest, base)
    for p, data in sorted(notices.items()):
        target = dest / p
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)
    verify(dest, expected)
    require(file_sha(roster) == sha(raw), "Input inventory changed")
    (out / "final-inventory.json").write_bytes(encode(expected))
    print(json.dumps(plan["result"], indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("hub", "base-root", "inventory", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--confirm-private-notice-delta", action="store_true")
    args = parser.parse_args()
    require(
        args.confirm_private_notice_delta
        and sys.platform == "win32"
        and sys.version_info[:3] == (3, 14, 11)
        and sys.maxsize > 2**32,
        "Explicit private confirmation and reviewed CP314 Windows x64 required",
    )
    materialize(
        args.hub.resolve(strict=True), args.base_root, args.inventory, args.output
    )


if __name__ == "__main__":
    main()
