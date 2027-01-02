"""Read-only scoped PE import review for the three proposed TT replacements.

Reuses the exact reviewed step-27 providers and current-host System32 resolver.
Does not load candidate libraries or rerun the previous 336-image raw review.
Not proof of actual loader behavior, minimum OS, rights or app functionality.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import json
from pathlib import Path
import re
import sys

from derive_tne import require, file_sha
from stage_tt_retained_native import baseline, project, read_pinned, verify_inputs, link

PROVIDERS = {
    "msvcp140.dll":"_internal/MSVCP140.dll",
    "vcruntime140.dll":"_internal/VCRUNTIME140.dll",
    "vcruntime140_1.dll":"_internal/VCRUNTIME140_1.dll",
    "vcomp140.dll":"_internal/VCOMP140.DLL",
    "python3.dll":"_internal/python3.dll",
    "python314.dll":"_internal/python314.dll",
}


def dll_name(name):
    name=name.lower()
    require(bool(re.fullmatch(r"[a-z0-9_][a-z0-9_.-]*\.dll",name)) and ".." not in name,
            "Invalid DLL name")
    return name


def resolve(name,symbol,providers,system,allowed_system,seen=()):
    name=dll_name(name);pair=(name,symbol)
    require(pair not in seen and len(seen)<20,"Cyclic/excessive forwarding")
    if name in providers:
        require(symbol in providers[name],"Missing packaged export: "+name+"!"+symbol)
        fwd=providers[name][symbol]
        if fwd is None:
            return {"kind":"packaged-export","module":name,"symbol":symbol}
        require("." in fwd,"Invalid export forwarder")
        mod,target=fwd.rsplit(".",1)
        if not mod.lower().endswith(".dll"):mod+=".dll"
        return {"kind":"packaged-forwarder","module":name,"symbol":symbol,
                "forwarder":fwd,"target":resolve(mod,target,providers,system,allowed_system,(*seen,pair))}
    require(allowed_system(name),"Unreviewed dependency: "+name)
    return system(name,symbol)


def pe_tables(path,pefile,provider=False):
    with pefile.PE(data=path.read_bytes(),fast_load=True,max_symbol_exports=16384) as pe:
        require(pe.FILE_HEADER.Machine==0x8664 and pe.OPTIONAL_HEADER.Magic==0x20b and
                bool(pe.FILE_HEADER.Characteristics&0x2000),"Expected x64 PE DLL")
        pe.parse_data_directories(directories=[0] if provider else [1,13])
        require(not any("import" in w.lower() or "export" in w.lower() for w in pe.get_warnings()),
                "PE table parser warning")
        if provider:
            table=getattr(pe,"DIRECTORY_ENTRY_EXPORT",None)
            require(table is not None,"Missing provider export table")
            exports={};names=set()
            for s in table.symbols:
                fwd=s.forwarder.decode("ascii") if s.forwarder else None
                keys=[f"#{s.ordinal}"]
                if s.name:
                    name=s.name.decode("ascii");require(name not in names,"Duplicate export name");names.add(name)
                    keys.append(name)
                for k in keys:
                    # Multiple named aliases may share the same ordinal; only
                    # accept that ordinal if the actual forwarder is identical.
                    require(k not in exports or exports[k]==fwd,"Conflicting export identity")
                    exports[k]=fwd
            require(len(names)==table.struct.NumberOfNames,"Incomplete export names")
            return exports
        inputs=[]
        for kind,attr,index in (("normal","DIRECTORY_ENTRY_IMPORT",1),("delay","DIRECTORY_ENTRY_DELAY_IMPORT",13)):
            entries=getattr(pe,attr,[])
            require(not pe.OPTIONAL_HEADER.DATA_DIRECTORY[index].VirtualAddress or entries,"Unparsed import directory")
            for entry in entries:
                name=dll_name(entry.dll.decode("ascii"))
                symbols=sorted({s.name.decode("ascii") if s.name else f"#{s.ordinal}" for s in entry.imports})
                require(bool(symbols),"Empty import descriptor")
                inputs.append({"kind":kind,"name":name,"symbols":symbols})
        require(inputs,"Unexpected empty replacement import table")
        return inputs



def validate_import_report(report,plan,plan_sha,native):
    """Gate private packing on the selected delta report, not a generic PASS."""
    require(isinstance(report,dict) and report.get("status")=="PASS" and
            report.get("native_plan_sha256")==plan_sha and report.get("failures")==[],
            "Unsuccessful or mismatched native import review")
    require(report.get("providers")==[native[p] for p in PROVIDERS.values()],
            "Packaged provider roster differs")
    expected={item["after"]["path"]:item["after"]["sha256"]
              for item in plan["replacement_inputs"].values()}
    replacements=report.get("replacements")
    require(isinstance(replacements,list) and len(replacements)==len(expected) and
            {r["path"]:r["sha256"] for r in replacements}==expected,
            "Replacement review roster differs")
    for item in replacements:
        rows=item.get("imports")
        require(isinstance(rows,list) and bool(rows),"Missing replacement import table")
        for r in rows:
            require(r.get("kind") in ("normal","delay") and
                    dll_name(r.get("name"))==r["name"] and
                    isinstance(r.get("symbols"),list) and bool(r["symbols"]) and
                    all(isinstance(s,str) and bool(s) for s in r["symbols"]) and
                    len(set(r["symbols"]))==len(r["symbols"]) and
                    type(r.get("resolved")) is int and r["resolved"]==len(r["symbols"]),
                    "Unresolved or malformed replacement import record")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("hub","baseline-inventory","baseline-root","replacement-root","plan","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--plan-sha256",required=True)
    args=parser.parse_args()
    require(sys.platform=="win32" and sys.version_info[:3]==(3,14,11) and sys.maxsize>2**32
            and importlib.metadata.version("pefile")=="2024.8.26","Use reviewed Windows CP314 x64/pefile")
    hub=args.hub.resolve(strict=True)
    sys.path.insert(0,str(hub/"preflight/TransToolsCRT"))
    from review_reference import SystemResolver,is_system_name
    import pefile
    base=baseline(args.baseline_inventory);plan=read_pinned(args.plan,args.plan_sha256)
    project(base,plan)
    paths=verify_inputs(args.replacement_root,plan)
    require(args.baseline_root.is_dir() and not link(args.baseline_root),"Unsafe baseline root")
    providers={};provider_rows=[]
    for name,rel in PROVIDERS.items():
        p=args.baseline_root/rel;r=base[rel]
        require(p.is_file() and not link(p) and p.stat().st_size==r["bytes"] and
                file_sha(p)==r["sha256"],"Packaged provider differs: "+name)
        providers[name]=pe_tables(p,pefile,True)
        provider_rows.append(r)
    require(not args.output.exists() and not link(args.output) and
            not args.output.parent.resolve(strict=True).is_relative_to(hub),
            "Use new private output")
    results=[];failures=[];system=SystemResolver()
    try:
        for path,p in sorted(paths.items()):
            imports=pe_tables(p,pefile)
            for record in imports:
                resolved=0
                for symbol in record["symbols"]:
                    try:resolve(record["name"],symbol,providers,system,is_system_name);resolved+=1
                    except (ValueError,OSError) as exc:
                        failures.append({"path":path,"module":record["name"],"symbol":symbol,"error":str(exc)})
                record["resolved"]=resolved
            results.append({"path":path,"sha256":file_sha(p),"imports":imports})
    finally:system.close()
    report={"scope":"Three replacement PE import tables against exact packaged providers and current-host System32 only.",
            "status":"PASS" if not failures else "FAIL","native_plan_sha256":args.plan_sha256,
            "providers":provider_rows,"replacements":results,"failures":failures}
    with args.output.open("x",encoding="utf-8",newline="\n") as out:
        json.dump(report,out,indent=2);out.write("\n")
    raise SystemExit(0 if not failures else 1)


if __name__=="__main__":
    main()
