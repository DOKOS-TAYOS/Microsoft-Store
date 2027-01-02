"""Plan/stage three independently reviewed TT native replacements, privately.

Never builds, re-freezes, launches, packs or authorizes redistribution. Baseline
is immutable step-27 CP314 native-only derivative. Source/recombination material,
native compatibility and actual run gates must be reviewed separately.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import sys

from derive_tne import require, safe_path, sha, file_sha, inventory_digest

BASE_FILE_SHA = "9728637a10b0636f2103921cb93dc1d4acc7d8a2b6be479cda0dc114335442af"
BASE_DIGEST = "7b5b29749fa9b366757ceeeb352225293eaa27fdaafc6caa95cbf94c235f0daa"
BASE_COUNT = 1577
BEFORE = {
    "sndfile": {
        "path": "_internal/_soundfile_data/libsndfile_x64.dll",
        "bytes": 2364416, "sha256": "22518c16f9d13eda5ae5adf999c4740d7d16cc2d6b178b36dd4ac2f759a38559",
    },
    "lp64": {
        "path": "_internal/scipy.libs/libscipy_openblas-197ee2fc9b4d071f7e048078cac74115.dll",
        "bytes": 20262912, "sha256": "197ee2fc9b4d071f7e048078cac741151a6585d871061cf5f88c0c73e31963a5",
    },
    "soxr": {
        "path": "_internal/soxr/soxr_ext.pyd",
        "bytes": 422912, "sha256": "918ef705fe64480030e07691f8a6b86c8518c30bd385c497360a125c80865b49",
    },
}
SCHEMA = "tt-cp314-retained-native-replacements-v1"


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result


def digest_ok(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def read_pinned(path, digest):
    require(digest_ok(digest) and path.is_file() and not link(path), "Unsafe pinned input")
    raw = path.read_bytes()
    require(len(raw) <= 16 * 1024**2 and sha(raw) == digest, "Pinned input identity differs")
    return json.loads(raw, object_pairs_hook=unique)


def link(path):
    return path.is_symlink() or getattr(path, "is_junction", lambda:False)()


def inventory(rows):
    require(isinstance(rows,list) and 1 <= len(rows) <= 10000, "Invalid inventory")
    result = {}
    folded = set()
    for r in rows:
        require(isinstance(r,dict) and set(r)=={"path","bytes","sha256"}, "Invalid row")
        name = safe_path(r["path"])
        require(name.casefold() not in folded and type(r["bytes"]) is int and
                0 <= r["bytes"] <= 1024**3 and digest_ok(r["sha256"]),
                "Invalid or duplicate inventory row")
        folded.add(name.casefold())
        result[name] = r
    return result


def baseline(path):
    rows = inventory(read_pinned(path, BASE_FILE_SHA))
    require(len(rows) == BASE_COUNT and inventory_digest(rows) == BASE_DIGEST,
            "Unexpected native baseline")
    return rows


def project(base, plan):
    require(isinstance(plan,dict) and set(plan)=={
        "schema","baseline_inventory_file_sha256","baseline_inventory_sha256",
        "replacement_inputs","expected_native_inventory_sha256"
    } and plan["schema"]==SCHEMA and
        plan["baseline_inventory_file_sha256"]==BASE_FILE_SHA and
        plan["baseline_inventory_sha256"]==BASE_DIGEST and
        digest_ok(plan["expected_native_inventory_sha256"]), "Invalid reviewed plan")
    selected = plan["replacement_inputs"]
    require(isinstance(selected,dict) and set(selected)==set(BEFORE), "Exact three replacements required")
    result = dict(base)
    for name,before in BEFORE.items():
        item = selected[name]
        require(isinstance(item,dict) and set(item)=={
            "before","after","native_review_sha256","material_manifest_sha256"
        } and item["before"]==before and base.get(before["path"])==before and
            digest_ok(item["native_review_sha256"]) and digest_ok(item["material_manifest_sha256"]),
            "Wrong preimage or reviewed materials: " + name)
        after = item["after"]
        require(isinstance(after,dict) and set(after)=={"path","bytes","sha256"} and
                after["path"]==before["path"] and type(after["bytes"]) is int and
                0 < after["bytes"] <= 128*1024**2 and digest_ok(after["sha256"]) and
                after["sha256"] != before["sha256"], "Wrong replacement: " + name)
        result[before["path"]] = after
    require(len(result)==len(base) and inventory_digest(result)==plan["expected_native_inventory_sha256"],
            "Independent final projection differs")
    return result


def verify_tree(root, expected):
    require(root.is_dir() and not link(root), "Unsafe tree")
    seen = set()
    for directory, dirs, names in os.walk(root, followlinks=False):
        for name in dirs:
            d=Path(directory)/name
            require(d.is_dir() and not link(d), "Unexpected linked directory")
        for name in names:
            p=Path(directory)/name
            rel=safe_path(p.relative_to(root).as_posix())
            require(p.is_file() and not link(p) and rel in expected and rel not in seen,
                    "Unexpected tree file")
            row=expected[rel]
            require(p.stat().st_size==row["bytes"] and file_sha(p)==row["sha256"],
                    "Tree file identity differs: "+rel)
            seen.add(rel)
    require(seen==set(expected), "Tree missing reviewed files")


def verify_inputs(root, plan):
    require(root.is_dir() and not link(root), "Unsafe replacement root")
    paths={}
    for name,item in plan["replacement_inputs"].items():
        folder=root/name
        require(folder.is_dir() and not link(folder), "Unsafe component input directory")
        # No unreviewed archive extraction, or caller-selected destination name.
        binary=folder/Path(item["after"]["path"]).name
        for p,d in ((folder/"native-review.json",item["native_review_sha256"]),
                    (folder/"material-manifest.json",item["material_manifest_sha256"])):
            require(p.is_file() and not link(p) and file_sha(p)==d, "Reviewed evidence differs: "+name)
        after=item["after"]
        require(binary.is_file() and not link(binary) and binary.stat().st_size==after["bytes"]
                and file_sha(binary)==after["sha256"], "Replacement bytes differ: "+name)
        # Architecture-only safety gate. Full import/export/symbol/loader and
        # component-specific compatibility reviews are external prerequisites.
        with binary.open("rb") as stream:
            dos=stream.read(64)
            require(len(dos)==64 and dos[:2]==b"MZ", "Not a PE")
            offset=struct.unpack_from("<I",dos,60)[0]
            require(64 <= offset <= after["bytes"]-26, "Invalid PE offset")
            stream.seek(offset)
            header=stream.read(26)
            require(header[:4]==b"PE\0\0" and struct.unpack_from("<H",header,4)[0]==0x8664
                    and struct.unpack_from("<H",header,24)[0]==0x20b and
                    struct.unpack_from("<H",header,22)[0]&0x2000, "Not x64 PE32+ DLL")
        paths[after["path"]]=binary
    return paths


def stage(base_root, replacement_root, output, base, plan, expected):
    require(sys.platform=="win32" and sys.version_info[:3]==(3,14,11) and sys.maxsize>2**32,
            "Use reviewed Windows CP314 x64")
    require(not any(link(p) for p in (base_root,replacement_root,output)) and not output.exists(),
            "Use distinct private roots")
    base_root=base_root.resolve(strict=True)
    replacement_root=replacement_root.resolve(strict=True)
    output=output.parent.resolve(strict=True)/output.name
    hub=Path(__file__).resolve().parents[2]
    require(not output.is_relative_to(hub), "Output must remain outside the repo")
    require(all(not a.is_relative_to(b) and not b.is_relative_to(a) for a,b in (
        (base_root,output),(replacement_root,output),(base_root,replacement_root))),
        "Roots must be disjoint")
    verify_tree(base_root,base)
    replacements=verify_inputs(replacement_root,plan)
    output.mkdir()
    dest=output/"payload"
    dest.mkdir()
    for name in sorted(expected):
        src=replacements.get(name,base_root/name)
        target=dest/name
        target.parent.mkdir(parents=True,exist_ok=True)
        with src.open("rb") as f,target.open("xb") as out:
            shutil.copyfileobj(f,out)
    verify_tree(dest,expected)
    verify_tree(base_root,base)
    raw=(json.dumps(sorted(expected.values(),key=lambda r:r["path"]),indent=2)+"\n").encode()
    (output/"native-inventory.json").write_bytes(raw)
    report={"scope":"Three private native substitutions only; no launch, rights or pack approval.",
            "files":len(expected),"bytes":sum(r["bytes"] for r in expected.values()),
            "inventory_sha256":inventory_digest(expected),"inventory_file_sha256":sha(raw),
            "unchanged_files":len(expected)-len(replacements),
            "changed_files":sorted(replacements)}
    (output/"stage-result.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8",newline="\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-inventory",type=Path,required=True)
    parser.add_argument("--plan",type=Path,required=True)
    parser.add_argument("--plan-sha256",required=True)
    for name in ("base-root","replacement-root","output"):
        parser.add_argument("--"+name,type=Path)
    parser.add_argument("--confirm-private-native-stage",action="store_true")
    args=parser.parse_args()
    base=baseline(args.baseline_inventory)
    plan=read_pinned(args.plan,args.plan_sha256)
    expected=project(base,plan)
    if args.confirm_private_native_stage:
        require(all((args.base_root,args.replacement_root,args.output)), "Missing stage inputs")
        stage(args.base_root,args.replacement_root,args.output,base,plan,expected)
    else:
        require(not any((args.base_root,args.replacement_root,args.output)), "Explicit staging confirmation required")
        print(json.dumps({"scope":"Prediction only, without byte/ABI/rights verification.",
                          "files":len(expected),"bytes":sum(r["bytes"] for r in expected.values()),
                          "canonical_inventory_sha256":inventory_digest(expected)},indent=2))


if __name__=="__main__":
    main()
