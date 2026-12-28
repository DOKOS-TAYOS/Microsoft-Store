"""Private CP314 TNE MSIX packer, gated by an independently selected inventory.

Does not change historical r101 guards. No signing, installing, Store action,
or redistribution approval. Do not execute before final notice/rights review.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from derive_tne import require, safe_path, sha, file_sha, inventory_digest, load_plan
from collect_tne_notices import material
from assemble_tne import extra_material


def reviewed_inventory(path: Path, selected_sha: str, native_plan: dict[str, Any], *,
                       selected_delta: dict[str, Any] | None = None) -> dict[str, dict[str, Any]]:
    data=path.read_bytes()
    require(len(data)<=16*1024**2 and sha(data)==selected_sha,"Inventory digest not independently selected")
    value=json.loads(data)
    require(isinstance(value,list) and 1<=len(value)<=10000,"Invalid inventory")
    rows={}
    seen=set()
    for r in value:
        require(isinstance(r,dict) and set(r)=={"path","bytes","sha256"},"Invalid inventory row")
        name=safe_path(r["path"])
        require(name.casefold() not in seen and type(r["bytes"]) is int and r["bytes"]>=0
                and isinstance(r["sha256"],str) and len(r["sha256"])==64
                and all(x in "0123456789abcdef" for x in r["sha256"]),"Conflicting or invalid inventory")
        seen.add(name.casefold())
        rows[name]=r
    payload={k:v for k,v in rows.items() if not k.startswith("licenses/")}
    if selected_delta is None:
        require(inventory_digest(payload)==native_plan["expected_native_only_inventory_sha256"]
                and len(payload)==native_plan["expected_native_only_count"],
                "Payload is not the selected native CP314 derivative")
    else:
        delta = selected_delta["result"]
        require(selected_sha == delta["inventory_sha256"] and len(rows) == delta["files"]
                and inventory_digest(rows) == delta["canonical_digest"]
                and sum(r["bytes"] for r in rows.values()) == delta["bytes"]
                and len(payload) == delta["native_count"]
                and inventory_digest(payload) == delta["native_digest"],
                "Payload is not the exact independently projected selected derivative")
    require(sum(r["bytes"] for r in rows.values())<=1024**3,"Oversized payload")
    return rows


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("hub","raw-zip","payload","inventory","identity","makeappx","work","evidence"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--inventory-sha256",required=True)
    parser.add_argument("--include-hacl-notice", action="store_true")
    delta_group=parser.add_mutually_exclusive_group()
    delta_group.add_argument("--step81-selected-delta", action="store_true")
    delta_group.add_argument("--step83-notice-delta", action="store_true")
    parser.add_argument("--confirm-reviewed-inventory-identity-and-private-pack",action="store_true")
    args=parser.parse_args()
    require(args.confirm_reviewed_inventory_identity_and_private_pack,
            "Explicit independent inventory/identity review and private pack authorization required")
    require(sys.platform=="win32" and sys.version_info[:3]==(3,14,11),
            "Use reviewed CP314 Windows venv")
    hub=args.hub.resolve(strict=True)
    sys.path.insert(0,str(hub/"preflight/TensorNetworkEditorMSIX"))
    # Reuse the proven manifest, icon, tree and unsigned ZIP verifiers; never
    # use the old r101 inventory function with different pins.
    from prepare_msix import (validate_identity, make_manifest, create_assets,
                              verify_tree, ICON, require_no_install_origin, _unique_json)
    from pack_private import add_package_files, inspect_unsigned_msix, write_evidence
    plan=load_plan(hub)
    selected_delta = None
    if args.step81_selected_delta:
        from prepare_tne_step81 import load_delta
        require(args.include_hacl_notice, "The selected step81 payload includes HACL attribution")
        selected_delta = load_delta(hub)
    if args.step83_notice_delta:
        from prepare_tne_step83 import load_delta as load_notice_delta, notice_material
        require(args.include_hacl_notice, "The selected step83 payload includes HACL attribution")
        selected_delta = load_notice_delta(hub)
    expected=reviewed_inventory(args.inventory,args.inventory_sha256,plan,selected_delta=selected_delta)
    require_no_install_origin(expected)
    recorded=validate_identity(json.loads((hub/"preflight/TensorNetworkEditorMSIX/store_identity.json").read_text("utf-8"),object_pairs_hook=_unique_json))
    identity=validate_identity(json.loads(args.identity.read_text("utf-8-sig"),object_pairs_hook=_unique_json))
    require(all(identity[k]==v for k,v in recorded.items() if k!="version"),
            "Identity differs from reserved TNE product")
    require(tuple(map(int,identity["version"].split(".")))>tuple(map(int,recorded["version"].split("."))),
            "Replacement candidate requires a newer explicitly selected package version")
    require(args.makeappx.is_file() and args.makeappx.name.casefold()=="makeappx.exe",
            "Actual SDK MakeAppx.exe required")
    require(not args.payload.is_symlink() and not args.payload.is_junction(),"Unsafe payload")
    frozen=args.payload.resolve(strict=True)
    verify_tree(frozen,expected)
    notices=material(hub,args.raw_zip,frozen/"licenses/runtime/WebView2-SDK/LICENSE.txt")
    if args.include_hacl_notice:
        notices.update(extra_material(hub, include_hacl=True))
    if args.step83_notice_delta:
        notices.update(notice_material(hub, selected_delta))
    for name,data in notices.items():
        require(name in expected and expected[name]["sha256"]==sha(data)
                and expected[name]["bytes"]==len(data),"Required reviewed notice missing or changed")
    work=args.work
    require(not work.exists() and not work.is_symlink() and not work.is_junction(),"Use a new private workspace")
    work=work.parent.resolve(strict=True)/work.name
    require(not work.is_relative_to(hub) and not work.is_relative_to(frozen)
            and not frozen.is_relative_to(work),"Workspace not separate")
    evidence=args.evidence.absolute()
    require(not evidence.exists() and not evidence.is_symlink() and not evidence.is_junction()
            and not evidence.is_relative_to(work) and not evidence.is_relative_to(frozen),
            "Choose separate new text evidence")
    work.mkdir()
    staged=work/"staging"
    shutil.copytree(frozen,staged,symlinks=True)
    verify_tree(staged,expected)
    create_assets(staged/ICON,staged/"Assets")
    (staged/"AppxManifest.xml").write_bytes(make_manifest(identity))
    add_package_files(staged,expected)
    verify_tree(staged,expected)
    candidate=work/"TensorNetworkEditor.unsigned.msix"
    subprocess.run([str(args.makeappx.resolve(strict=True)),"pack","/d",str(staged),"/p",str(candidate)],check=True)
    verify_tree(staged,expected)
    result=inspect_unsigned_msix(candidate,expected)
    write_evidence(evidence,result,identity,args.inventory_sha256,"packed-and-content-verified")


if __name__=="__main__":main()
