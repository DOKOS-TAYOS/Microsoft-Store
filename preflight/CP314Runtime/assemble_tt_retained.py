"""Private TT retained-native assembly. Only an independently selected plan may stage.

Keep the independently reviewed 108+54 historical notice rows, the four shared
runtime references, and reviewed notices for the three newly selected libraries.
No rights clearance, source offer, package, installation or deployment.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

from derive_tne import require, safe_path, sha, file_sha, inventory_digest, row
from assemble_tne import extra_material
from stage_tt_retained_native import (
    BEFORE, baseline, project as project_native, inventory, read_pinned, link, verify_tree,
)

PRIOR_SHA = "0ab1b08ef47aecbfe109be900262824f8890006a5cc5fb03bcea71db4ae83cf8"
EXTRA_SHA = "4552880b509d85c632acf834ce574b1884ab4995afba1eb4e30c9ec854b4fdfa"
BASE_LICENSE = {"path":"licenses/runtime/CPython-3.14.11/installed-LICENSE.txt",
                "bytes":35407,"sha256":"935cf13e19f8c31b497d20b05d73623431a226b230c3599bc30fa3348979bc68"}
CHANGE_NOTICE = "licenses/THIRD_PARTY_NATIVE_REPLACEMENTS.txt"
SCHEMA = "tt-cp314-retained-assembly-v1"


def notices_from_report(path, digest, count):
    value=read_pinned(path,digest)
    rows=inventory(value["files"])
    require(len(rows)==count and all(n.startswith("licenses/") for n in rows),
            "Wrong retained notice roster")
    return rows


def merge_rows(*groups):
    result={};seen=set()
    for group in groups:
        for name,r in group.items():
            require(name.casefold() not in seen and r["path"]==name,"Inventory destination collision")
            seen.add(name.casefold());result[name]=r
    return result


def replacement_notice(plan):
    text=("Third-party native library replacements — private TransTools Windows candidate\n\n"
          "The earlier binary-modification notice covers the separate original CRT normalization. "
          "The following three library files were subsequently selected for replacement. "
          "Original wheel notices remain for attribution and provenance; they do not establish "
          "the identity or licence terms of a replacement binary. See the candidate-specific "
          "component notices under licenses/native-replacements. Source and recombination "
          "material delivery and approval remain separate release requirements.\n\n")
    for name in sorted(BEFORE):
        item=plan["replacement_inputs"][name]
        text+=(f'{name}: {item["after"]["path"]}\n'
               f'Original SHA-256: {item["before"]["sha256"]}\n'
               f'Replacement SHA-256: {item["after"]["sha256"]}\n\n')
    return text.encode("utf-8")


def selected_additions(plan, native_plan_sha):
    require(isinstance(plan,dict) and set(plan)=={
        "schema","native_replacement_plan_sha256","prior_notice_report_sha256",
        "supplemental_notice_report_sha256","replacement_notice_rows",
        "expected_native_inventory_sha256","expected_assembled_inventory_sha256"
    } and plan["schema"]==SCHEMA and
        plan["native_replacement_plan_sha256"]==native_plan_sha and
        plan["prior_notice_report_sha256"]==PRIOR_SHA and
        plan["supplemental_notice_report_sha256"]==EXTRA_SHA,"Unreviewed assembly plan")
    additions=inventory(plan["replacement_notice_rows"])
    prefix="licenses/native-replacements/"
    components=set()
    for name,r in additions.items():
        require(name.startswith(prefix) and "/" in name[len(prefix):] and r["bytes"]>0,
                "Non-component replacement notice")
        components.add(name[len(prefix):].split("/",1)[0])
    require(components==set(BEFORE),"All three replacement notice rosters required")
    return additions


def project(hub, baseline_inventory, native_plan_path, native_plan_sha, assembly_plan_path,
            assembly_plan_sha, prior_report, extra_report, *, include_hacl: bool = False):
    base=baseline(baseline_inventory)
    native_plan=read_pinned(native_plan_path,native_plan_sha)
    native=project_native(base,native_plan)
    assembly_plan=read_pinned(assembly_plan_path,assembly_plan_sha)
    additions=selected_additions(assembly_plan,native_plan_sha)
    require(assembly_plan["expected_native_inventory_sha256"]==inventory_digest(native),
            "Assembly native digest differs")
    prior=notices_from_report(prior_report,PRIOR_SHA,108)
    extra=notices_from_report(extra_report,EXTRA_SHA,54)
    shared=extra_material(hub, include_hacl=include_hacl)
    generated={CHANGE_NOTICE:replacement_notice(native_plan)}
    common={n:row(n,b) for n,b in (shared|generated).items()}
    common[BASE_LICENSE["path"]]=BASE_LICENSE
    expected=merge_rows(native,prior,extra,common,additions)
    require(inventory_digest(expected)==assembly_plan["expected_assembled_inventory_sha256"],
            "Assembly projection differs from independently selected inventory")
    return native,prior,extra,shared,generated,additions,expected


def read_selected(root, rows):
    require(root.is_dir() and not link(root),"Unsafe notice root")
    out={}
    for name,r in rows.items():
        p=root/name
        require(not any(link(q) for q in (p,*[a for a in p.parents if a.is_relative_to(root)]))
                and p.is_file() and p.stat().st_size==r["bytes"],"Notice missing or linked: "+name)
        b=p.read_bytes()
        require(row(name,b)==r,"Notice identity differs: "+name)
        out[name]=b
    return out


def assemble(hub, projected, native_payload, prior_root, extra_root, base_license,
             additions_root, output):
    require(sys.platform=="win32" and sys.version_info[:3]==(3,14,11) and sys.maxsize>2**32,
            "Use reviewed CP314 Windows x64 venv")
    native,prior,extra,shared,generated,additions,expected=projected
    require(not any(link(p) for p in (native_payload,prior_root,extra_root,base_license,
                                     additions_root,output)) and not output.exists(),
            "Use distinct private roots")
    native_payload=native_payload.resolve(strict=True)
    output=output.parent.resolve(strict=True)/output.name
    require(not output.is_relative_to(hub.resolve(strict=True)) and
            all(not output.is_relative_to(p.resolve(strict=True)) and
                not p.resolve(strict=True).is_relative_to(output)
                for p in (native_payload,prior_root,extra_root,additions_root,base_license)),
            "Output must be disjoint")
    verify_tree(native_payload,native)
    content=merge_rows(
        {n:row(n,b) for n,b in read_selected(prior_root,prior).items()},
        {n:row(n,b) for n,b in read_selected(extra_root,extra).items()},
        {n:row(n,b) for n,b in read_selected(additions_root,additions).items()},
        {n:row(n,b) for n,b in (shared|generated).items()},
        {BASE_LICENSE["path"]:BASE_LICENSE},
    )
    require(merge_rows(native,content)==expected,"Notice selection differs")
    base_bytes=base_license.read_bytes()
    require(row(BASE_LICENSE["path"],base_bytes)==BASE_LICENSE,"Installed CP314 license differs")
    # Read again while writing; verify the complete tree including every notice.
    output.mkdir()
    dest=output/"payload"
    shutil.copytree(native_payload,dest,symlinks=True)
    verify_tree(dest,native)
    matters=read_selected(prior_root,prior)|read_selected(extra_root,extra)|read_selected(
        additions_root,additions)|shared|generated|{BASE_LICENSE["path"]:base_bytes}
    for path,b in sorted(matters.items()):
        f=dest/path;f.parent.mkdir(parents=True,exist_ok=True)
        with f.open("xb") as stream:stream.write(b)
    verify_tree(dest,expected)
    verify_tree(native_payload,native)
    raw=(json.dumps(sorted(expected.values(),key=lambda r:r["path"]),indent=2)+"\n").encode()
    (output/"final-inventory.json").write_bytes(raw)
    report={"scope":"Private retained assembly only; no rights clearance or pack authorization.",
            "files":len(expected),"bytes":sum(r["bytes"] for r in expected.values()),
            "native_inventory_sha256":inventory_digest(native),"canonical_inventory_sha256":inventory_digest(expected),
            "inventory_file_sha256":sha(raw),"notices_added":len(expected)-len(native)}
    (output/"assembly-result.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8",newline="\n")


def common_args(parser):
    for name in ("hub","baseline-inventory","native-plan","assembly-plan","prior-report","extra-report"):
        parser.add_argument("--"+name,type=Path,required=True)
    for name in ("native-plan-sha256","assembly-plan-sha256"):
        parser.add_argument("--"+name,required=True)
    parser.add_argument("--include-hacl-notice", action="store_true")


def from_args(args):
    return project(args.hub,args.baseline_inventory,args.native_plan,args.native_plan_sha256,
                   args.assembly_plan,args.assembly_plan_sha256,args.prior_report,args.extra_report,
                   include_hacl=args.include_hacl_notice)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    common_args(parser)
    for name in ("native-payload","prior-root","extra-root","base-license","additions-root","output"):
        parser.add_argument("--"+name,type=Path)
    parser.add_argument("--confirm-private-retained-assembly",action="store_true")
    args=parser.parse_args()
    projected=from_args(args)
    if args.confirm_private_retained_assembly:
        require(all((args.native_payload,args.prior_root,args.extra_root,args.base_license,
                     args.additions_root,args.output)),"Missing assembly inputs")
        assemble(args.hub,projected,args.native_payload,args.prior_root,args.extra_root,
                 args.base_license,args.additions_root,args.output)
    else:
        require(not any((args.native_payload,args.prior_root,args.extra_root,args.base_license,
                         args.additions_root,args.output)),"Explicit assembly confirmation required")
        expected=projected[-1]
        print(json.dumps({"scope":"Prediction only, without byte/rights/pack approval.",
                          "files":len(expected),"bytes":sum(r["bytes"] for r in expected.values()),
                          "canonical_inventory_sha256":inventory_digest(expected)},indent=2))


if __name__=="__main__":
    main()
