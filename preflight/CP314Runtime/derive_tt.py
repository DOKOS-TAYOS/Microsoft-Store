"""Private CP314 TransTools native derivation; prediction by default.

Use the reviewed raw ZIP, shared successful static provider report and retained
Windows inputs. Preserve sklearn's exact selected nested CRT providers and the
optional TBB consumer. No analysis/backend, rights, installed or release claim.
"""
from __future__ import annotations

import argparse
import importlib.metadata as md
import json
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

from derive_tne import require, safe_path, sha, file_sha, row, inventory_digest, edit_bytes
from review_raw_reference import INPUTS, PLAN_SHA256

REPORT_SHA="12ee2fe45b233e9d94742f20e8b177fa99612df52246e6461017fd170c9b93c3"
LOCK_SHA="fae7db64663057a6aae87a404b73e3620e1a8cc27247bd63e6ff61e58de6f063"
SOURCE_COMMIT="9924732e674939a7b876cc4085f561f1812a1a71"
SOURCE_TREE="54ed11b10e3582c90decc37440f6df81aa78b90c"
PA_DIR="_internal/_sounddevice_data/portaudio-binaries/"
PA_KEEP="libportaudio64bit.dll"
PA_SHA="ec080194f01e4095c7fb43dbd7ed05af922c5b34295056a9ff56782741d65481"
PA_REMOVE={"libportaudio32bit-asio.dll","libportaudio32bit.dll","libportaudio64bit-asio.dll",
           "libportaudioarm64-asio.dll","libportaudioarm64.dll","libportaudio.dylib"}


def load_inputs(hub,reference):
    b=(hub/"docs/evidence/tne-tt-cp314-native-plan-step20.json").read_bytes().replace(b"\r\n",b"\n")
    require(sha(b)==PLAN_SHA256,"Unreviewed native plan")
    p=json.loads(b)["apps"]["TransTools"]
    require(file_sha(reference)==REPORT_SHA,"Unreviewed reference report")
    ref=json.loads(reference.read_bytes())
    require(ref["status"]=="PASS" and not ref["failures"]
            and ref["apps"]["TransTools"]["raw_archive_sha256"]==INPUTS["TransTools"][0],
            "Unsuccessful reference review")
    return p,ref


def predict(archive,p,ref):
    archive_sha,prefix,entry,exe_sha,native_count=INPUTS["TransTools"]
    require(file_sha(archive)==archive_sha,"Unreviewed raw ZIP")
    before={};folded=set();edits={};postimages={}
    aliases=set(p["aliases"])
    with zipfile.ZipFile(archive) as z:
        for i in z.infolist():
            if not i.filename.startswith(prefix):continue
            require(i.orig_filename==i.filename and (i.external_attr>>16)&0o170000!=0o120000,
                    "Unexpected archive object")
            if i.is_dir():
                require(i.file_size==0,"Invalid directory entry")
                safe_path(i.filename[len(prefix):-1])
                continue
            name=safe_path(i.filename[len(prefix):])
            require(name.casefold() not in folded,"Conflicting raw member")
            folded.add(name.casefold())
            before[name]=row(name,z.read(i))
        for e in p["alias_consumers"]:
            data=z.read(prefix+e["path"])
            require(sha(data)==e["before_sha256"] and e["time_date_stamp"]==
                    e["security_directory_size"]==e["bound_import_directory_size"]==0,"Unexpected consumer")
            old=e["old_import"].encode();new=e["target_import"].encode();off=e["import_name_offset"]
            require(data[off:off+len(old)+1]==old+b"\0" and len(new)<=len(old),"Import name differs")
            post=data[:off]+new.ljust(len(old),b"\0")+data[off+len(old):]
            e={**e,"after_sha256":sha(post)}
            require(edit_bytes(data,e)==post,"Unexpected edit")
            edits[e["path"]]=e;postimages[e["path"]]=post
    require(len(before)==p["raw_members"] and before[entry]["sha256"]==exe_sha
            and len(edits)==5 and sum(len(e["import_symbols"]) for e in edits.values())==101,
            "Raw identity or edit scope differs")
    result=dict(before);system=[];removed_aliases=[];root_provider_rows=[];nested=[]
    for name in sorted(before):
        base=PurePosixPath(name).name.lower()
        if base.startswith("api-ms-win-") or base=="ucrtbase.dll":
            require(name.rsplit("/",1)[0].casefold()=="_internal","Unexpected system copy location")
            system.append(result.pop(name))
    require(len(system)==44 and sha(json.dumps(system,sort_keys=True,separators=(",",":")).encode())
            ==p["system_copy_roster_sha256"],"System copy roster differs")
    providers={r["name"]:r for r in ref["reference_records"]}
    for r in p["crt_providers"]:
        name=r["path"];base=PurePosixPath(name).name.lower()
        require(before[name]==r,"CRT preimage differs")
        if base in aliases:
            removed_aliases.append(result.pop(name));continue
        prov=providers[base]
        if name.startswith("_internal/sklearn/.libs/"):
            require(r["sha256"]==prov["sha256"] and r["bytes"]==prov["bytes"],
                    "Nested preload differs from selected reference")
            nested.append(r);continue
        require(name.rsplit("/",1)[0].casefold()=="_internal","Unexpected CRT provider")
        replacement={"path":name,"bytes":prov["bytes"],"sha256":prov["sha256"]}
        result[name]=replacement;root_provider_rows.append(replacement)
    require(len(removed_aliases)==3 and len(root_provider_rows)==4 and len(nested)==2,
            "CRT scope differs")
    require({k[len(PA_DIR):] for k in before if k.startswith(PA_DIR) and
             PurePosixPath(k).name.startswith("libportaudio")}==PA_REMOVE|{PA_KEEP},
            "Unexpected PortAudio variants")
    require(before[PA_DIR+PA_KEEP]["sha256"]==PA_SHA and before[PA_DIR+PA_KEEP]["bytes"]==307712,
            "Unexpected selected PortAudio")
    audio=[result.pop(PA_DIR+n) for n in sorted(PA_REMOVE)]
    for e in edits.values():result[e["path"]]=row(e["path"],postimages[e["path"]])
    tbb=p["optional_tbb"]
    require(result[tbb["path"]]["sha256"]==tbb["sha256"],"Optional TBB consumer changed")
    require(len(result)==p["raw_members"]-44-3-len(PA_REMOVE),"Unexpected candidate count")
    changes={"removed_system":system,"removed_aliases":removed_aliases,"removed_portaudio":audio,
             "nested_unchanged":nested,"root_providers":root_provider_rows,
             "edits":list(edits.values()),"optional_tbb_retained":tbb}
    return before,result,changes,postimages


def stage(hub,archive,reference,p,ref,before,expected,changes,postimages,selection_path,lock,source,output):
    require(sys.platform=="win32" and sys.version_info[:3]==(3,14,11)
            and sys.maxsize>2**32 and md.version("pefile")=="2024.8.26","Use retained CP314 Windows x64 venv")
    require(file_sha(lock)==LOCK_SHA,"Unreviewed TT runtime lock")
    def git(*args):
        return subprocess.check_output(["git","-C",str(source),*args],text=True).strip()
    require(git("rev-parse","HEAD")==SOURCE_COMMIT and git("rev-parse","HEAD^{tree}")==SOURCE_TREE
            and not git("status","--porcelain","--untracked-files=all"),"Unexpected source checkout")
    selection=json.loads(selection_path.read_text("utf-8-sig"))
    require(selection["redist_directory"]==ref["redist_directory"] and
            [{k:v for k,v in r.items() if k!="local_path"} for r in selection["records"]]==ref["reference_records"],
            "Reference selection differs")
    for path in ("scripts","preflight/TransToolsCRT","preflight/TransToolsFrozen"):
        sys.path.insert(0,str(hub/path))
    import pefile
    from review_reference import validate_record
    from stage_crt import replace_alias,source_leads
    from system_runtime import reviewed_test_reference,SCIPY_TEST_SYMBOLS,resolve_system
    leads=source_leads(lock,source/"src")
    system_names={PurePosixPath(r["path"]).name.lower() for r in changes["removed_system"]}
    for lead in leads:
        hits=system_names.intersection(lead["names"])
        if hits:
            item={**lead,"aliases":sorted(hits)}
            require(reviewed_test_reference(item),f"Unreviewed literal system-loader reference: {item}")
            resolve_system(next(iter(hits)),set(SCIPY_TEST_SYMBOLS))
    providers={r["name"]:validate_record(r,selection["redist_directory"]) for r in selection["records"]}
    images=dict(postimages)
    prefix=INPUTS["TransTools"][1]
    with zipfile.ZipFile(archive) as z:
        for e in changes["edits"]:
            data=z.read(prefix+e["path"]);old=e["old_import"].encode();new=e["target_import"].encode()
            spec={**e,"original_name_bytes":len(old),"new_import":e["target_import"],
                  "changed_bytes":sum(x!=y for x,y in zip(old,new.ljust(len(old),b"\0"))),
                  "hypothetical_after_sha256":e["after_sha256"]}
            require(replace_alias(data,spec,pefile)==images[e["path"]],"PE edit differs")
    for r in changes["root_providers"]:
        data=providers[PurePosixPath(r["path"]).name.lower()]
        require(row(r["path"],data)==r,"REDIST bytes differ")
        images[r["path"]]=data
    require(not output.exists() and not output.is_symlink() and not output.is_junction(),"Choose new output")
    output=output.parent.resolve(strict=True)/output.name
    require(not output.is_relative_to(hub) and not archive.resolve().is_relative_to(output),"Workspace not separate")
    output.mkdir()
    payload=output/"payload";payload.mkdir()
    alias_enc=[a.encode(enc) for a in p["aliases"] for enc in ("ascii","utf-16le")]
    historical=p["historical_record"]
    hits=[]
    with zipfile.ZipFile(archive) as z:
        for name,r in sorted(expected.items()):
            data=images[name] if name in images else z.read(prefix+name)
            require(row(name,data)==r,"Candidate bytes differ")
            if any(a in data.lower() for a in alias_enc):
                require(name==historical["path"] and r["sha256"]==historical["sha256"],"Unexpected residual alias")
                hits.append(name)
            path=payload/name;path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as f:f.write(data)
    require(hits==[historical["path"]],"Historical RECORD differs")
    actual={}
    for path in payload.rglob("*"):
        require(not path.is_symlink() and not path.is_junction(),"Unexpected link")
        if path.is_file():
            name=path.relative_to(payload).as_posix()
            actual[name]={"path":name,"bytes":path.stat().st_size,"sha256":file_sha(path)}
    require(actual==expected and file_sha(archive)==INPUTS["TransTools"][0],
            "Derived tree or original ZIP changed")
    result={"scope":"Private native-only TT material. Not a complete native rights/servicing review, frozen audio/TBB test, MSIX or installed acceptance.",
            "status":"PASS","raw_sha256":INPUTS["TransTools"][0],"reference_sha256":REPORT_SHA,
            "inventory_sha256":inventory_digest(actual),"files":len(actual),
            "bytes":sum(r["bytes"] for r in actual.values()),"changes":changes,
            "source_literal_leads":leads,"historical_record":hits[0]}
    for name,val in (("native-only-inventory.json",sorted(actual.values(),key=lambda r:r["path"])),
                     ("derivation-result.json",result)):
        with (output/name).open("x",encoding="utf-8",newline="\n") as f:
            json.dump(val,f,indent=2);f.write("\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("hub","raw-zip","reference"):
        parser.add_argument("--"+name,type=Path,required=True)
    for name in ("selection","runtime-lock","source","output"):
        parser.add_argument("--"+name,type=Path)
    parser.add_argument("--confirm-private-derivation",action="store_true")
    args=parser.parse_args()
    hub=args.hub.resolve(strict=True)
    p,ref=load_inputs(hub,args.reference)
    before,expected,changes,images=predict(args.raw_zip,p,ref)
    if args.confirm_private_derivation:
        require(all((args.selection,args.runtime_lock,args.source,args.output)),"Missing stage inputs")
        stage(hub,args.raw_zip,args.reference,p,ref,before,expected,changes,images,
              args.selection,args.runtime_lock,args.source,args.output)
    else:
        require(not any((args.selection,args.runtime_lock,args.source,args.output)),"Explicit stage confirmation required")
        print(json.dumps({"scope":"Prediction only","files":len(expected),"bytes":sum(r["bytes"] for r in expected.values()),
                          "inventory_sha256":inventory_digest(expected),
                          "removed":len(before)-len(expected),"retained_nested":len(changes["nested_unchanged"])},indent=2))


if __name__=="__main__":main()
