"""Materialize reviewed TNE notices into a separate private tree.

Exact already-recovered wheel and source reference bytes only. No raw/derived
payload mutation, download, entitlement, complete notice or release claim.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import zipfile

from derive_tne import require, safe_path, sha, file_sha, load_plan, row

NOTICE_PLAN_SHA = "381f4aec8c53fbe430443348e94d3a82d697feeb1634557b066e8e752a2e581f"
CORE_PLAN_SHA = "5e5e23fc22e7d25835df28fecefcfde6292fa645b08a82d3fd5b65fd4982eba8"
WHEEL_DIR = "licenses/runtime/tne-cp314-wheel-texts"
PYTHON_DIR = "licenses/runtime/cpython-3.14.11"
SDK_NOTICE = "0af8f1b807512aae39c2ac1aa4d0cae65cabecb6fd554b8439a5162a0d6eca55"
APP = "_internal/tensor_network_editor-1.1.1.dist-info/licenses/"
# Actual frozen CP314 contains Python, OpenSSL, pyexpat, libffi,
# _bz2, _decimal, _lzma, _zstd and zlib code in the Python runtime.
# Do not select Tcl/Tk, absent from the exact raw. Retain both zstd reference
# texts, without claiming which license route is satisfied.
CORE = {
    "CPython/LICENSE","OpenSSL/LICENSE.txt","Expat/COPYING","zlib-ng/LICENSE.md",
    "bzip2/LICENSE","libffi/LICENSE","mpdecimal/COPYRIGHT.txt","xz/COPYING",
    "zstd/LICENSE","zstd/COPYING",
}


def pinned(path, digest, size=None):
    data = path.read_bytes()
    require(sha(data)==digest and (size is None or len(data)==size),f"Notice bytes differ: {path.name}")
    return data


def pinned_json(path,digest):
    data=path.read_bytes().replace(b"\r\n",b"\n")
    require(sha(data)==digest,"Unreviewed notice plan")
    return json.loads(data)


def git_text(hub, path, digest, size):
    # A Git checkout may have core.autocrlf. Recover exact reviewed blob bytes
    # rather than normalizing the source material or silently changing notices.
    import subprocess
    try:
        data=(hub/path).read_bytes()
    except FileNotFoundError:
        # A sparse checkout can omit a tracked notice. Read its committed blob.
        data=None
    if data is None or sha(data)!=digest or len(data)!=size:
        data=subprocess.check_output(["git","-C",str(hub),"show","HEAD:"+path])
    require(sha(data)==digest and len(data)==size,f"Notice content differs: {path}")
    return data


def material(hub, raw_zip, sdk_notice):
    native=load_plan(hub)
    require(file_sha(raw_zip)==native["raw_sha256"],"Wrong original ZIP")
    n=pinned_json(hub/"docs/evidence/tne-tt-cp314-notice-plan-step21.json",NOTICE_PLAN_SHA)
    core=pinned_json(hub/PYTHON_DIR/"manifest.json",CORE_PLAN_SHA)
    out={}
    def add(dest,data):
        require(safe_path(dest)==dest and dest.startswith("licenses/") and dest not in out,
                "Invalid or duplicate notice destination")
        out[dest]=data
    for dist,wheel,path,digest,size in n["apps"]["tne"]["additional_wheel_notice_rows"]:
        data=git_text(hub,f"{WHEEL_DIR}/{digest}.txt",digest,size)
        add(f"licenses/python/{dist}/{path}",data)
        if dist=="pyinstaller":
            add("licenses/bootloader/COPYING.txt",data)
    for r in core["files"]:
        if r["path"] in CORE:
            add("licenses/runtime/CPython-3.14.11/"+r["path"],
                git_text(hub,PYTHON_DIR+"/"+r["path"],r["sha256"],r["size_bytes"]))
    with zipfile.ZipFile(raw_zip) as z:
        for r in n["source_notice_references"]:
            if not r["target"].startswith("TNE/"):continue
            if r["target"].endswith("proxy-tools-LICENSE.txt"):
                data=git_text(hub,r["path"],r["sha256"],r["bytes"])
                add("licenses/python/proxy-tools/LICENSE.txt",data)
            else:
                name=r["path"]
                data=z.read(native["raw_prefix"]+APP+name)
                require(len(data)==r["bytes"] and sha(data)==r["sha256"],"Source notice differs")
                add("licenses/application/"+name,data)
    if sdk_notice is not None:
        add("licenses/runtime/WebView2-SDK/LICENSE.txt",pinned(sdk_notice,SDK_NOTICE))
    text=("Third-party binary modification notice — private CPython 3.14 candidate\n"
          "NumPy 2.5.5 Windows x64; two unsigned, unbound normal PE import names "
          "were changed in a separate derived copy. No scientific source or OpenBLAS "
          "code was modified. Original wheel RECORD is retained as historical metadata, "
          "not as the candidate's file inventory.\n\n")
    for e in native["edits"]:
        text+=f'{e["path"]}\nOriginal SHA-256: {e["before_sha256"]}\nDerived SHA-256: {e["after_sha256"]}\nImport: {e["old_import"]} -> {e["target_import"]}\n\n'
    add("licenses/THIRD_PARTY_BINARY_MODIFICATIONS.txt",text.encode())
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hub",type=Path,required=True)
    p.add_argument("--raw-zip",type=Path,required=True)
    p.add_argument("--sdk-notice",type=Path)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    output=args.output
    require(not output.exists() and not output.is_symlink() and not output.is_junction(),
            "Use a new private materials directory")
    hub=args.hub.resolve(strict=True)
    output=output.parent.resolve(strict=True)/output.name
    require(not output.is_relative_to(hub),"Do not write inside the hub")
    contents=material(hub,args.raw_zip,args.sdk_notice)
    output.mkdir()
    for name,data in sorted(contents.items()):
        file=output/name
        file.parent.mkdir(parents=True,exist_ok=True)
        with file.open("xb") as f:f.write(data)
    result={"scope":"Selected notice materials only; raw and native derivative untouched. Not a complete notice bundle, rights or release approval.",
            "files":[row(name,data) for name,data in sorted(contents.items())],
            "sdk_notice_retained":args.sdk_notice is not None,
            "still_open":["Native rights and servicing; CPython component applicability/source gaps; deferred tooling applicability; release-specific review"]}
    with (output/"notice-materials.json").open("x",encoding="utf-8",newline="\n") as f:
        json.dump(result,f,indent=2);f.write("\n")


if __name__=="__main__":main()
