"""One exact private TNE delta; no freeze, pack, signing or license clearance."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import zipfile
from typing import Any

from derive_tne import file_sha, inventory_digest, require, row, safe_path, sha
from collect_tne_notices import git_text
from assemble_tne import link, verify

PLAN_PATH = "docs/evidence/tne-step81-delta-plan.json"
PLAN_SHA = "6829f6e696140f63eab13c3e2989e72908b62c15d231022371a52700c9641777"
STEP75_SHA = "b0c88d2b3fcdc9da8cedb0dba6d1cd469e597cea3bcc03758678379253e31027"
Inventory = dict[str, dict[str, Any]]


def load_delta(hub: Path) -> dict[str, Any]:
    data = (hub / PLAN_PATH).read_bytes().replace(b"\r\n", b"\n")
    require(sha(data) == PLAN_SHA, "Unreviewed delta plan")
    return json.loads(data)


def inventory(raw: bytes) -> Inventory:
    rows = json.loads(raw)
    require(isinstance(rows, list) and 0 < len(rows) <= 10000, "Invalid roster")
    result: Inventory = {}
    seen: set[str] = set()
    for r in rows:
        require(isinstance(r, dict) and set(r) == {"path", "bytes", "sha256"}, "Invalid row")
        p = safe_path(r["path"])
        require(p.casefold() not in seen and type(r["bytes"]) is int and r["bytes"] >= 0
                and isinstance(r["sha256"], str) and len(r["sha256"]) == 64
                and all(c in "0123456789abcdef" for c in r["sha256"]), "Invalid or colliding path")
        seen.add(p.casefold())
        result[p] = r
    return result


def encode(rows: Inventory) -> bytes:
    return (json.dumps(sorted(rows.values(), key=lambda r: r["path"]), indent=2) + "\n").encode()


def project(base_raw: bytes, reference_raw: bytes, plan: dict[str, Any]) -> Inventory:
    base, ref = inventory(base_raw), inventory(reference_raw)
    for raw, rows, key in ((base_raw, base, "step55_inventory"), (reference_raw, ref, "step74_inventory")):
        spec = plan[key]
        require(sha(raw) == spec["sha256"] and inventory_digest(rows) == spec["canonical_digest"]
                and len(rows) == spec["files"], "Baseline inventory differs")
    extra = {r["path"]: r for r in plan["supplemental_step74_notice_rows"]}
    require(len(extra) == 15 and not set(base) & set(extra) and ref == {**base, **extra},
            "Baseline step74 changed non-notice rows")
    before, after = plan["replace"]["before"], plan["replace"]["after"]
    path = before["path"]
    require(ref.get(path) == before and after["path"] == path and after["bytes"] == before["bytes"],
            "Unexpected ILP64 replacement")
    result = dict(ref)
    result[path] = after
    removed = {r["path"]: r for r in plan["remove_legacy_afms"]}
    require(len(removed) == 47 and all(p.startswith("_internal/matplotlib/mpl-data/fonts/afm/")
            and p.endswith(".afm") and result.get(p) == r for p, r in removed.items()),
            "Unexpected AFM exclusion")
    for p in removed:
        del result[p]
    additions = {safe_path(r["path"]): r for r in plan["add_notice_rows"]}
    require(len(additions) == 3 and all(p.startswith("licenses/") for p in additions)
            and not {p.casefold() for p in result} & {p.casefold() for p in additions},
            "Notice collision")
    result.update(additions)
    spec = plan["result"]
    require(len(result) == spec["files"] and sum(r["bytes"] for r in result.values()) == spec["bytes"]
            and inventory_digest(result) == spec["canonical_digest"] and sha(encode(result)) == spec["inventory_sha256"],
            "Final projection differs from independently reviewed rows")
    return result


def materialize(hub: Path, msix: Path, receipt: Path, dll: Path, out: Path, plan: dict[str, Any]) -> None:
    require(not any(link(p) for p in (msix, receipt, dll, out)) and not out.exists(), "Use fresh private roots")
    out = out.parent.resolve(strict=True) / out.name
    require(all(not out.is_relative_to(p.resolve(strict=True)) and not p.resolve(strict=True).is_relative_to(out)
                for p in (hub, msix, receipt, dll)), "Output must be disjoint")
    spec = plan["step55_msix"]
    require(msix.stat().st_size == spec["bytes"] and file_sha(msix) == spec["sha256"],
            "Historical MSIX identity differs")
    require(file_sha(receipt) == STEP75_SHA, "Step75 receipt differs")
    with zipfile.ZipFile(receipt) as z:
        base_raw = z.read("tne/step55-final-inventory.json")
        reference_raw = z.read("tne/step74-projected-inventory.json")
    expected = project(base_raw, reference_raw, plan)
    base = inventory(base_raw)
    after = plan["replace"]["after"]
    require(dll.stat().st_size == after["bytes"] and file_sha(dll) == after["sha256"],
            "Selected DLL identity differs")
    new_texts = {r["path"]: git_text(hub, r["path"], r["sha256"], r["bytes"])
                 for r in plan["supplemental_step74_notice_rows"] + plan["add_notice_rows"]}
    sys.path.insert(0, str(hub / "preflight/TensorNetworkEditorMSIX"))
    from pack_private import stored_msix_name

    out.mkdir()
    dest = out / "payload"
    dest.mkdir()
    with zipfile.ZipFile(msix) as archive:
        names = archive.namelist()
        require(len(names) == len(set(n.casefold() for n in names)), "Duplicate package names")
        for p, spec in sorted(expected.items()):
            if p == after["path"]:
                data = dll.read_bytes()
            elif p in new_texts:
                data = new_texts[p]
            else:
                require(base.get(p) == spec, "No exact historical source")
                member = stored_msix_name(p)
                require(archive.getinfo(member).file_size == spec["bytes"], "Historical member size differs")
                data = archive.read(member)
            require(row(p, data) == spec, "Selected file differs: " + p)
            target = dest / p
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(data)
    verify(dest, expected)
    require(file_sha(msix) == plan["step55_msix"]["sha256"] and file_sha(dll) == after["sha256"],
            "Input changed during materialization")
    (out / "final-inventory.json").write_bytes(encode(expected))
    report = {"scope": "Private projection only; final rights and functional review pending",
              "status": "exact private delta materialized", **plan["result"]}
    (out / "assembly-result.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("hub", "msix", "step75-zip", "dll", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--confirm-private-step81-projection", action="store_true")
    args = parser.parse_args()
    require(args.confirm_private_step81_projection and sys.platform == "win32" and
            sys.version_info[:3] == (3, 14, 11) and sys.maxsize > 2**32,
            "Explicit confirmation and reviewed CP314 Windows x64 required")
    hub = args.hub.resolve(strict=True)
    materialize(hub, args.msix, args.step75_zip, args.dll, args.output, load_delta(hub))


if __name__ == "__main__":
    main()
