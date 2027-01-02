"""Private TT 0.3.0 assembly and one unsigned package from exact retained inputs."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from assemble_tne import link, verify
from collect_tne_notices import git_text
from derive_tne import file_sha, inventory_digest, require, row, sha
from prepare_tne_step81 import encode, inventory

PLAN = "docs/evidence/tt-step85-assembly-plan.json"
PLAN_SHA = "33ffe6237c6ee434bac610888ec0d22eef4e65458071e927ce7d49ca7120413b"
MAKEAPPX_SHA = "58d5e69fd0322f960afbe34afed0eda66a5d001811ee838d1c7165130c3d55e5"
SND = "_internal/_soundfile_data/libsndfile_x64.dll"


def load_plan(hub):
    data = (hub / PLAN).read_bytes().replace(b"\r\n", b"\n")
    require(sha(data) == PLAN_SHA, "Unreviewed TT step85 plan")
    return json.loads(data)


def project(old_raw, base_raw, plan):
    require(plan["schema"] == "tt-step85-assembly-v1", "Unexpected plan schema")
    old, base = inventory(old_raw), inventory(base_raw)
    for raw, rows, key in (
        (old_raw, old, "historical_inventory"),
        (base_raw, base, "candidate_inventory"),
    ):
        spec = plan[key]
        require(
            sha(raw) == spec["sha256"]
            and inventory_digest(rows) == spec["canonical_digest"]
            and len(rows) == spec["files"]
            and sum(r["bytes"] for r in rows.values()) == spec["bytes"],
            "Retained roster differs: " + key,
        )
    historical = {p: r for p, r in old.items() if p.startswith("licenses/")}
    require(
        len(historical) == plan["historical_inventory"]["notice_count"]
        and not any(p.startswith("licenses/") for p in base),
        "Unexpected historical or candidate notices",
    )
    before, after = plan["replace"]["before"], plan["replace"]["after"]
    path = before["path"]
    require(
        path.startswith("_internal/numpy.libs/")
        and base.get(path) == before
        and after["path"] == path
        and after["bytes"] == before["bytes"]
        and base[SND]["sha256"] == plan["production_libsndfile_sha256"]
        and base[SND]["sha256"] != plan["diagnostic_libsndfile_sha256"],
        "Unexpected ILP64 input or nonproduction libsndfile",
    )
    native = base | {path: after}
    removed = inventory(json.dumps(plan["remove_legacy_afms"]).encode())
    require(
        len(removed) == 47
        and all(
            p.startswith("_internal/matplotlib/mpl-data/fonts/afm/")
            and p.endswith(".afm") and native.get(p) == r
            for p, r in removed.items()
        ),
        "Unexpected legacy AFM roster",
    )
    for p in removed:
        del native[p]
    additions = inventory(json.dumps(
        [x["row"] for x in plan["notice_additions"]]
    ).encode())
    require(
        len(additions) == 26 and all(p.startswith("licenses/") for p in additions)
        and len({p.casefold() for p in native | historical | additions})
        == len(native) + len(historical) + len(additions),
        "Notice destination collision or unexpected addition",
    )
    expected = native | historical | additions
    require(
        plan["result"] == {
            "inventory_sha256": sha(encode(expected)),
            "canonical_digest": inventory_digest(expected),
            "files": len(expected),
            "bytes": sum(r["bytes"] for r in expected.values()),
            "native_count": len(native),
            "native_digest": inventory_digest(native),
        },
        "Independent final roster differs",
    )
    return base, historical, native, expected


def project_receipt(receipt, plan):
    require(file_sha(receipt) == plan["receipt_sha256"], "Wrong step83 receipt")
    with zipfile.ZipFile(receipt) as z:
        old_raw = z.read(plan["historical_inventory"]["member"])
        base_raw = z.read(plan["candidate_inventory"]["member"])
    return project(old_raw, base_raw, plan)


def fresh_output(output, roots):
    require(not output.exists() and not link(output), "New private output required")
    output = output.parent.resolve(strict=True) / output.name
    require(
        all(not output.is_relative_to(p) and not p.is_relative_to(output)
            for p in roots),
        "Use disjoint roots",
    )
    return output


def assemble(hub, receipt, base_root, historic_msix, dll, output):
    require(
        not any(link(p) for p in (receipt, base_root, historic_msix, dll)),
        "Links are not accepted as selected inputs",
    )
    output = fresh_output(output, [p.resolve(strict=True) for p in
                                  (hub, receipt, base_root, historic_msix, dll)])
    plan = load_plan(hub)
    base, historical, native, expected = project_receipt(receipt, plan)
    verify(base_root, base)
    history = plan["historical_inventory"]
    require(
        historic_msix.stat().st_size == history["msix_bytes"]
        and file_sha(historic_msix) == history["msix_sha256"],
        "Historical package identity differs",
    )
    after = plan["replace"]["after"]
    require(dll.stat().st_size == after["bytes"] and file_sha(dll) == after["sha256"],
            "Selected ILP64 DLL differs")
    texts = {
        x["row"]["path"]: git_text(
            hub, x["hub_path"], x["row"]["sha256"], x["row"]["bytes"]
        )
        for x in plan["notice_additions"]
    }
    sys.path.insert(0, str(hub / "preflight/TensorNetworkEditorMSIX"))
    from pack_private import stored_msix_name
    with zipfile.ZipFile(historic_msix) as z:
        names = [entry.orig_filename for entry in z.infolist()]
        require(len(names) == len({n.casefold() for n in names}), "Package alias")
        for p, spec in historical.items():
            member = stored_msix_name(p)
            require(z.getinfo(member).file_size == spec["bytes"], "Wrong notice size")
            data = z.read(member)
            require(row(p, data) == spec, "Historical notice differs: " + p)
            texts[p] = data
    require(
        all(row(p, data) == expected[p] for p, data in texts.items()),
        "Notice bytes differ",
    )
    output.mkdir()
    dest = output / "payload"
    dest.mkdir()
    for p, spec in sorted(expected.items()):
        target = dest / p
        target.parent.mkdir(parents=True, exist_ok=True)
        if p in texts:
            with target.open("xb") as stream:
                stream.write(texts[p])
        else:
            source = dll if p == after["path"] else base_root / p
            require(p in native and source.is_file() and not link(source),
                    "Unexpected native input")
            shutil.copyfile(source, target)
            require(target.stat().st_size == spec["bytes"] and file_sha(target) == spec["sha256"],
                    "Native bytes differ: " + p)
    verify(dest, expected)
    require(file_sha(historic_msix) == history["msix_sha256"]
            and file_sha(dll) == after["sha256"], "Input changed")
    (output / "final-inventory.json").write_bytes(encode(expected))
    print(json.dumps(plan["result"], indent=2))


def pack(hub, receipt, payload, roster, makeappx, output, evidence):
    require(
        not any(link(p) for p in (receipt, payload, roster, makeappx)),
        "Linked pack input",
    )
    plan = load_plan(hub)
    _, _, _, expected = project_receipt(receipt, plan)
    require(
        file_sha(roster) == plan["result"]["inventory_sha256"]
        and inventory(roster.read_bytes()) == expected,
        "Unreviewed pack inventory",
    )
    require(makeappx.is_file() and makeappx.name.casefold() == "makeappx.exe"
            and file_sha(makeappx) == MAKEAPPX_SHA, "Wrong selected SDK MakeAppx")
    roots = [p.resolve(strict=True) for p in (hub, receipt, payload, roster, makeappx)]
    output = fresh_output(output, roots)
    evidence = fresh_output(evidence, roots + [output])
    sys.path.insert(0, str(hub / "preflight/TensorNetworkEditorMSIX"))
    from prepare_msix import verify_tree, _unique_json, require_no_install_origin
    from pack_private import add_package_files, inspect_unsigned_msix, write_evidence
    from pack_tt import manifest, assets, LOGO
    identity = json.loads(
        (hub / "preflight/TransToolsMSIX/store_identity.json").read_text("utf-8"),
        object_pairs_hook=_unique_json,
    )
    require(identity["name"] == "Alejandro-Mata-Ali.TransTools"
            and identity["version"] == plan["store_version"]
            and identity["publisher"] == "CN=C9F72B23-F122-4038-8C0F-6C4448ADE087"
            and identity["store_id"] == "9NZBTTF6K2WZ", "Wrong TT identity")
    require_no_install_origin(expected)
    verify_tree(payload, expected)
    output.mkdir()
    stage = output / "staging"
    shutil.copytree(payload, stage, symlinks=True)
    verify_tree(stage, expected)
    assets(stage / LOGO, stage / "Assets")
    (stage / "AppxManifest.xml").write_bytes(manifest(identity))
    add_package_files(stage, expected)
    verify_tree(stage, expected)
    candidate = output / "TransTools.unsigned.msix"
    subprocess.run([str(makeappx.resolve(strict=True)), "pack", "/d", str(stage),
                    "/p", str(candidate)], check=True)
    verify_tree(stage, expected)
    result = inspect_unsigned_msix(candidate, expected)
    write_evidence(evidence, result, identity, plan["result"]["inventory_sha256"],
                   "packed-and-content-verified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    for op, names in (
        ("assemble", ("hub", "receipt", "base-root", "historic-msix", "dll", "output")),
        ("pack", ("hub", "receipt", "payload", "inventory", "makeappx", "output", "evidence")),
    ):
        cmd = sub.add_parser(op)
        for name in names:
            cmd.add_argument("--" + name, type=Path, required=True)
        cmd.add_argument("--confirm-private-operation", action="store_true")
    args = parser.parse_args()
    require(args.confirm_private_operation and sys.platform == "win32"
            and sys.version_info[:3] == (3, 14, 11) and sys.maxsize > 2**32,
            "Explicit confirmation and retained Windows CP314 x64 required")
    hub = args.hub.resolve(strict=True)
    if args.operation == "assemble":
        assemble(hub, args.receipt, args.base_root, args.historic_msix, args.dll,
                 args.output)
    else:
        pack(hub, args.receipt, args.payload, args.inventory, args.makeappx,
             args.output, args.evidence)


if __name__ == "__main__":
    main()
