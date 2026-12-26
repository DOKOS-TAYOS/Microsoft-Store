"""Private TT notice materials from already retained exact wheels and source."""
from __future__ import annotations

import argparse
import json
import subprocess
import zipfile
from pathlib import Path

from derive_tne import require, safe_path, sha, file_sha, row
from collect_tne_notices import NOTICE_PLAN_SHA, CORE_PLAN_SHA, PYTHON_DIR, pinned_json, git_text
from derive_tt import SOURCE_COMMIT, load_inputs, predict


def wheel_reader(roots, wheel_sha):
    verified={}
    def read(wheel,member):
        require(Path(wheel).name==wheel and safe_path(member)==member,"Unexpected notice path")
        if wheel not in verified:
            candidates=[root/wheel for root in roots if (root/wheel).is_file()]
            require(bool(candidates),f"Retained wheel missing: {wheel}")
            require(all(file_sha(p)==wheel_sha[wheel] for p in candidates),f"Wheel identity differs: {wheel}")
            verified[wheel]=candidates[0]
        with zipfile.ZipFile(verified[wheel]) as z:
            require(z.namelist().count(member)==1,"Notice member missing or ambiguous")
            return z.read(member)
    return read


def material(hub,changes,source_license,read):
    n=pinned_json(hub/"docs/evidence/tne-tt-cp314-notice-plan-step21.json",NOTICE_PLAN_SHA)
    core=pinned_json(hub/PYTHON_DIR/"manifest.json",CORE_PLAN_SHA)
    out={}
    def add(dest,data):
        require(safe_path(dest)==dest and dest.startswith("licenses/") and dest not in out,
                "Invalid or duplicate notice destination")
        out[dest]=data
    for dist,wheel,path,digest,size in n["apps"]["tt"]["additional_wheel_notice_rows"]:
        data=read(wheel,path)
        require(sha(data)==digest and len(data)==size,f"Notice identity differs: {dist}/{path}")
        add(f"licenses/python/{dist}/{path}",data)
        if dist=="pyinstaller" and path.endswith("COPYING.txt"):
            add("licenses/bootloader/COPYING.txt",data)
    for r in core["files"]:
        add("licenses/runtime/CPython-3.14.11/"+r["path"],
            git_text(hub,PYTHON_DIR+"/"+r["path"],r["sha256"],r["size_bytes"]))
    r=next(r for r in n["source_notice_references"] if r["target"]=="TransTools/LICENSE")
    require(sha(source_license)==r["sha256"] and len(source_license)==r["bytes"],"Application license differs")
    add("licenses/application/LICENSE",source_license)
    text=("Third-party binary modification notice — private TransTools CPython 3.14 candidate\n"
          "Normal PE CRT DLL import names changed in the five listed Windows x64 consumers. "
          "No scientific source, linked OpenBLAS, libsndfile or SoXR library implementation "
          "was changed by this native-normalization operation. Original wheel RECORD is "
          "historical metadata, not a candidate inventory.\n\n")
    for e in changes["edits"]:
        text+=f'{e["path"]}\nOriginal SHA-256: {e["before_sha256"]}\nDerived SHA-256: {e["after_sha256"]}\nImport: {e["old_import"]} -> {e["target_import"]}\n\n'
    add("licenses/THIRD_PARTY_BINARY_MODIFICATIONS.txt",text.encode())
    return out


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("hub","raw-zip","reference","source","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--wheel-root",type=Path,action="append",required=True)
    args=parser.parse_args()
    hub=args.hub.resolve(strict=True)
    p,ref=load_inputs(hub,args.reference)
    _,_,changes,_=predict(args.raw_zip,p,ref)
    n=pinned_json(hub/"docs/evidence/tne-tt-cp314-notice-plan-step21.json",NOTICE_PLAN_SHA)
    source_license=subprocess.check_output(["git","-C",str(args.source),"show",SOURCE_COMMIT+":LICENSE"])
    contents=material(hub,changes,source_license,wheel_reader(args.wheel_root,n["wheel_sha256"]))
    output=args.output
    require(not output.exists() and not output.is_symlink() and not output.is_junction(),"Choose new materials directory")
    output=output.parent.resolve(strict=True)/output.name
    require(not output.is_relative_to(hub),"Output outside hub required")
    output.mkdir()
    for name,data in sorted(contents.items()):
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("xb") as f:f.write(data)
    report={"scope":"Selected notice materials only. Raw and native derivative untouched. Not complete notice/rights/servicing clearance.",
            "files":[row(name,data) for name,data in sorted(contents.items())],
            "pending":["Native source/relink/servicing and component-specific obligations including libsndfile, SoXR, LP64/ILP64, CRT; CPython component applicability; deferred tooling"]}
    with (output/"notice-materials.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2);f.write("\n")


if __name__=="__main__":main()
