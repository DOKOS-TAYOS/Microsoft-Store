"""Pack only the independently reviewed retained-native TT assembly, on Windows.

Preserves the historical pack_tt on its original projection. This alternate
path still requires all exact three replacements, pinned notice/source reviews,
complete selected inventory and explicit private pack confirmation.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from derive_tne import require, inventory_digest, file_sha
from pack_tne import reviewed_inventory
from pack_tt import manifest, assets, LOGO
from assemble_tt_retained import common_args, from_args
from stage_tt_retained_native import link, read_pinned
from review_tt_retained_imports import validate_import_report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    common_args(parser)
    for name in ("payload","inventory","identity","makeappx","work","evidence","imports-review"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--inventory-sha256",required=True)
    parser.add_argument("--makeappx-sha256",required=True)
    parser.add_argument("--imports-review-sha256",required=True)
    parser.add_argument("--confirm-reviewed-retained-assembly-and-private-pack",action="store_true")
    args=parser.parse_args()
    require(args.confirm_reviewed_retained_assembly_and_private_pack and
            sys.platform=="win32" and sys.version_info[:3]==(3,14,11) and sys.maxsize>2**32,
            "Private pack requires explicit independent review and Windows CP314 x64")
    hub=args.hub.resolve(strict=True)
    sys.path.insert(0,str(hub/"preflight/TensorNetworkEditorMSIX"))
    from prepare_msix import verify_tree, _unique_json, require_no_install_origin
    from pack_private import add_package_files, inspect_unsigned_msix, write_evidence
    projected=from_args(args)
    native,expected=projected[0],projected[-1]
    validate_import_report(read_pinned(args.imports_review,args.imports_review_sha256),
                           read_pinned(args.native_plan,args.native_plan_sha256),args.native_plan_sha256,native)
    selected=reviewed_inventory(args.inventory,args.inventory_sha256,{
        "expected_native_only_inventory_sha256":inventory_digest(native),
        "expected_native_only_count":len(native)})
    require(selected==expected,"Final assembly differs from independent plan")
    require_no_install_origin(selected)
    recorded=json.loads((hub/"preflight/TransToolsMSIX/store_identity.json").read_text("utf-8"),object_pairs_hook=_unique_json)
    identity=json.loads(args.identity.read_text("utf-8-sig"),object_pairs_hook=_unique_json)
    require(identity==recorded,"Require exact selected TT reserved identity/version")
    require(args.makeappx.is_file() and not link(args.makeappx)
            and args.makeappx.name.casefold()=="makeappx.exe"
            and file_sha(args.makeappx)==args.makeappx_sha256, "Actual independently reviewed SDK MakeAppx.exe required")
    require(args.payload.is_dir() and not link(args.payload),"Unsafe payload")
    frozen=args.payload.resolve(strict=True)
    verify_tree(frozen,selected)
    work=args.work
    require(not work.exists() and not link(work),"New private workspace required")
    work=work.parent.resolve(strict=True)/work.name
    require(not work.is_relative_to(hub) and not work.is_relative_to(frozen) and
            not frozen.is_relative_to(work),"Workspace not separate")
    evidence=args.evidence.parent.resolve(strict=True)/args.evidence.name
    require(not evidence.exists() and not link(evidence) and not evidence.is_relative_to(work)
            and not evidence.is_relative_to(frozen) and not evidence.is_relative_to(hub),"Separate private evidence required")
    work.mkdir();stage=work/"staging"
    shutil.copytree(frozen,stage,symlinks=True);verify_tree(stage,selected)
    assets(stage/LOGO,stage/"Assets")
    (stage/"AppxManifest.xml").write_bytes(manifest(identity))
    add_package_files(stage,selected)
    verify_tree(stage,selected)
    candidate=work/"TransTools.unsigned.msix"
    subprocess.run([str(args.makeappx.resolve(strict=True)),"pack","/d",str(stage),"/p",str(candidate)],check=True)
    verify_tree(stage,selected)
    result=inspect_unsigned_msix(candidate,selected)
    write_evidence(evidence,result,identity,args.inventory_sha256,"packed-and-content-verified")


if __name__=="__main__":
    main()
