"""Project or privately pack the approved updated TT candidate, after review.

Reuse the exact step-45 notices and identity assets; add only reviewed HACL*.
Never build, freeze, sign, install, publish or approve legal redistribution.
Prediction is read-only. Packaging requires separately pinned new evidence,
functional acceptance and explicit private pack confirmation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

from derive_tne import require, sha, file_sha, inventory_digest, row
from assemble_tne import extra_material
from prepare_tt_updated_candidate import ALLOWED, APP, LOCALES, SOURCE, SOURCE_TREE
from preview_tt_reportlab_font_exclusion import BASE_FILE_SHA, project as fonts_projection, safe_root
from stage_tt_retained_native import inventory, link, read_pinned, verify_tree

NOTICE = "licenses/runtime/cp314-native-supplement/HACL-star/LICENSE.generated-MIT.txt"
OLD_PACKAGE_SHA = "f5c2e2314c93c52a35a10c76b4948bd51857ebf644468858f17060d68bf69ec8"
OLD_INVENTORY_SHA = "e2d2ffa20dd729dd52032462deec02246d949fa3b074c364a60447bd03bf12ef"
OLD_DIGEST = "7054d1afdd128bcfbf8c909db5fd7e6abcb89664d1b0372f2a674a2427a69925"
MAKEAPPX_SHA = "58d5e69fd0322f960afbe34afed0eda66a5d001811ee838d1c7165130c3d55e5"
ASSET_ROWS = (
    ("AppxManifest.xml", 1509, "cbd9e7014eabadf6eaa47c276e08ff0d0b05c98b1f7ae2402c9b10d6ece6d099"),
    ("Assets/Square150x150Logo.png", 12060, "cd597559e4ba348f552b74db71c43ec1f0e0bcf0c5a6ece5b47a506f217a7eb5"),
    ("Assets/Square150x150Logo.scale-200.png", 35161, "e428aed53ce48e0ad5d8aea64512fa987c607eb12241d185ccc5fad5fa9597a5"),
    ("Assets/Square44x44Logo.png", 1627, "97208391c5a67246e8396fbd4790ff0dc3c905c685257f6a53037852b9c0ca4e"),
    ("Assets/Square44x44Logo.scale-200.png", 5047, "7967da1541360bbe986f5ce5f7d962694c84990041963815de65c2d87c57d7e5"),
    ("Assets/StoreLogo.png", 2101, "dd35ad20de9f3db7d76f283358495706406697a2267fbade39e2e87226221f7d"),
    ("Assets/StoreLogo.scale-200.png", 6102, "e93bf73f809dbe0d5ca4e2d58f42b493029c532028160a6e5a9ef40d2afe3d68"),
)
ASSETS = {n: {"path": n, "bytes": size, "sha256": digest} for n, size, digest in ASSET_ROWS}


def project(base, old, updated, notice):
    require(len(old) == 1771 and inventory_digest(old) == OLD_DIGEST, "Wrong old prepack")
    require(all(old.get(n) == r for n, r in base.items()), "Old native rows differ")
    notices = {n: r for n, r in old.items() if n not in base}
    require(len(notices) == 194 and sum(r["bytes"] for r in notices.values()) == 1280965
            and all(n.startswith("licenses/") for n in notices), "Old notice roster differs")
    _, kept = fonts_projection(base)
    require(set(kept) == set(updated), "Unexpected updated candidate roster")
    delta = {n for n in kept if kept[n] != updated[n]}
    require({APP, *LOCALES} <= delta <= ALLOWED, "Unreviewed source delta")
    for n, digest in LOCALES.items():
        require(updated[n]["sha256"] == digest, "Updated locale is not from exact approved source")
    require(row(NOTICE, notice)["sha256"] == "998ce04fb8ad9dedb0bc1b44938f8c3dcf1089780fa105ce1c8c30fb5554d78c"
            and len(notice) == 1207, "HACL* bytes differ")
    require(not set(updated).intersection(notices) and NOTICE not in updated and NOTICE not in notices,
            "Notice destination collision")
    expected = {**updated, **notices, NOTICE: row(NOTICE, notice)}
    require(len(expected) == 1724, "Unexpected prepack count")
    return expected, notices, sorted(delta)


def confirm_candidate(report, new, inv_sha, delta):
    require(report.get("scope") == "Private test copy only" and
            report.get("source_commit") == SOURCE and report.get("source_tree") == SOURCE_TREE and
            report.get("candidate_inventory_sha256") == inv_sha and
            report.get("candidate_digest") == inventory_digest(new) and
            report.get("new_exe_sha256") == new[APP]["sha256"] and
            report.get("retained_native_files") == 1529 and
            report.get("changed_raw_paths") == delta and
            report.get("optional_reportlab_fonts_removed") == 48 and
            all(report.get(k) is True for k in ("exe_imports_equal", "archive_names_equal", "base_zip_members_equal")) and
            report.get("redistribution_approved") is False, "Updated candidate receipt differs")


def copy_old_members(package, rows, stage, encode):
    allowed = {encode(n): n for n in rows}
    require(len(allowed) == len(rows), "Encoded path collision")
    found = set()
    with zipfile.ZipFile(package) as archive:
        for info in archive.infolist():
            name = allowed.get(info.orig_filename)
            if name is None:
                continue
            require(name not in found and info.filename == info.orig_filename and not info.is_dir()
                    and info.file_size == rows[name]["bytes"], "Unexpected selected package member")
            data = archive.read(info)
            require(row(name, data) == rows[name], "Retained package member differs")
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(data)
            found.add(name)
    require(found == set(rows), "Retained package missing selected material")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base-inventory", "old-inventory", "candidate-inventory", "candidate-result"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("candidate-inventory-sha256", "candidate-result-sha256"):
        parser.add_argument("--" + name, required=True)
    for name in ("candidate-payload", "old-package", "makeappx", "work"):
        parser.add_argument("--" + name, type=Path)
    parser.add_argument("--expected-prepack-digest")
    parser.add_argument("--confirm-private-pack-after-functional-and-notice-review", action="store_true")
    args = parser.parse_args()
    hub = Path(__file__).resolve().parents[2]
    base = inventory(read_pinned(args.base_inventory, BASE_FILE_SHA))
    old = inventory(read_pinned(args.old_inventory, OLD_INVENTORY_SHA))
    updated = inventory(read_pinned(args.candidate_inventory, args.candidate_inventory_sha256))
    notice = extra_material(hub, include_hacl=True)[NOTICE]
    expected, notices, delta = project(base, old, updated, notice)
    confirm_candidate(read_pinned(args.candidate_result, args.candidate_result_sha256),
                      updated, args.candidate_inventory_sha256, delta)
    digest = inventory_digest(expected)
    raw = (json.dumps(sorted(expected.values(), key=lambda r: r["path"]), indent=2) + "\n").encode()
    report = {"scope": "Private prepack projection, no release approval", "files": len(expected),
              "bytes": sum(r["bytes"] for r in expected.values()), "canonical_inventory_sha256": digest,
              "inventory_file_sha256": sha(raw), "candidate_inventory_sha256": args.candidate_inventory_sha256,
              "candidate_result_sha256": args.candidate_result_sha256, "source_commit": SOURCE,
              "source_tree": SOURCE_TREE, "changed_raw_paths": delta, "retained_notice_files": 194,
              "hacl_added": True, "optional_fonts_removed": 48, "packed": False}
    if not args.confirm_private_pack_after_functional_and_notice_review:
        require(not any((args.candidate_payload, args.old_package, args.makeappx, args.work, args.expected_prepack_digest)),
                "Pack inputs require explicit review confirmation")
        print(json.dumps(report, indent=2))
        return
    require(sys.platform == "win32" and sys.version_info[:3] == (3, 14, 11) and sys.maxsize > 2**32,
            "Use reviewed CP314 Windows x64 environment")
    require(args.expected_prepack_digest == digest and all((args.candidate_payload, args.old_package, args.makeappx, args.work)),
            "Exact independently selected final digest and inputs required")
    require(all(not any(link(a) for a in (p.absolute(), *p.absolute().parents))
                for p in (args.old_package, args.makeappx, args.work)), "Linked pack path")
    payload = safe_root(args.candidate_payload, existing=True)
    package = args.old_package.resolve(strict=True)
    makeappx = args.makeappx.resolve(strict=True)
    work = safe_root(args.work, existing=False)
    require(all(not work.is_relative_to(r) and not r.is_relative_to(work) for r in (payload, hub, package, makeappx)),
            "Pack workspace overlaps input")
    require(package.stat().st_size == 152252526 and file_sha(package) == OLD_PACKAGE_SHA, "Old unsigned package differs")
    require(makeappx.name.casefold() == "makeappx.exe" and makeappx.stat().st_size == 584144 and
            file_sha(makeappx) == MAKEAPPX_SHA, "Reviewed SDK executable differs")
    verify_tree(payload, updated)
    sys.path.insert(0, str(hub / "preflight/TensorNetworkEditorMSIX"))
    from prepare_msix import require_no_install_origin, _unique_json
    from pack_private import stored_msix_name, inspect_unsigned_msix, write_evidence
    from pack_tt import manifest

    require_no_install_origin(expected)
    identity = json.loads((hub / "preflight/TransToolsMSIX/store_identity.json").read_text("utf-8"), object_pairs_hook=_unique_json)
    require(row("AppxManifest.xml", manifest(identity)) == ASSETS["AppxManifest.xml"], "Reserved manifest differs")
    work.mkdir()
    stage = work / "staging"
    shutil.copytree(payload, stage, symlinks=True)
    verify_tree(stage, updated)
    copy_old_members(package, {**notices, **ASSETS}, stage, stored_msix_name)
    p = stage / NOTICE
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("xb") as stream:
        stream.write(notice)
    staged = {**expected, **ASSETS}
    verify_tree(stage, staged)
    (work / "final-inventory.json").write_bytes(raw)
    candidate = work / "TransTools.unsigned.msix"
    subprocess.run([str(makeappx), "pack", "/d", str(stage), "/p", str(candidate)], check=True)
    verify_tree(stage, staged)
    result = inspect_unsigned_msix(candidate, staged)
    require(file_sha(package) == OLD_PACKAGE_SHA, "Original package altered")
    write_evidence(work / "postflight.json", result, identity, sha(raw), "packed-and-content-verified")
    report["packed"] = True
    (work / "assembly-result.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({**report, "package": result}, indent=2))


if __name__ == "__main__":
    main()
