"""Read-only CP314 raw native reference gate; never stage, launch, or pack.

Use a previously reconciled Windows freeze venv (pefile 2024.8.26), the two
exact retained raw ZIPs and the existing signed VC145 reference selection.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path, PurePosixPath
import sys
import zipfile

INPUTS = {
    "TNE": (
        "b11afb145d0e977708117f53aac4dcee595d3648140ee856758a0a699dd15d54",
        "raw/TensorNetworkEditor/", "TensorNetworkEditor.exe",
        "c5326411fe8445849aaaea604dbd68418035924686aca9ce057d99bf0e4781ed", 112,
    ),
    "TransTools": (
        "e14dccef77662e5789878287bd373331d8db11b55fd4bcd4540c89e9bc22bec0",
        "raw-freeze-cp314-2026-12-26-step11/dist/TransTools/", "TransTools.exe",
        "ebcaca6cf27c4f58073506215dd2d6d099ec71c41eb6b252c76d44156905c813", 336,
    ),
}
PLAN_SHA256 = "61046d37b452d9c036790db035091bb7ec16bb42b12361b3c678b19638fa0d22"
NATIVE = {".dll", ".pyd", ".exe"}


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def relevant(name: str, providers: dict, aliases: dict) -> bool:
    return (name in providers or name in aliases or name == "ucrtbase.dll"
            or name.startswith(("api-ms-win-", "ext-ms-win-", "msvcp140", "vcruntime140",
                               "vcomp140", "concrt140", "vccorlib140")))


def raw_requirements(app: str, path: Path, plan: dict, providers: dict, aliases: dict,
                     system_names: set, pefile, ordinary_delay) -> dict:
    archive_sha, prefix, entry, entry_sha, pe_count = INPUTS[app]
    require(file_sha(path) == archive_sha, f"{app}: raw ZIP identity differs")
    expected_crt = {r["path"]: r for r in plan["crt_providers"]}
    expected_aliases = {r["path"]: r for r in plan["alias_consumers"]}
    requirements: dict[str, set[str]] = {}
    scoped_consumers: dict[str, set[str]] = {}
    original_crt = []
    system_rows = []
    deferred_arch = []
    observed_aliases = set()
    count = 0
    with zipfile.ZipFile(path) as z:
        members = [i for i in z.infolist() if i.filename.startswith(prefix) and not i.is_dir()]
        require(len(members) == plan["raw_members"] and len({i.filename.casefold() for i in members}) == len(members), f"{app}: unexpected raw member set")
        require(sha(z.read(prefix + entry)) == entry_sha, f"{app}: entry identity differs")
        for item in members:
            rel = item.filename[len(prefix):]
            name = PurePosixPath(rel).name.lower()
            if PurePosixPath(rel).suffix.lower() not in NATIVE:
                continue
            data = z.read(item)
            if not data.startswith(b"MZ"):
                raise ValueError(f"{app}: non-PE native member {rel}")
            count += 1
            with pefile.PE(data=data, fast_load=True) as pe:
                imports = ordinary_delay(pe)
                require(not any("import" in w.lower() for w in pe.get_warnings()), f"{app}: import parser warning {rel}")
                if rel in expected_crt:
                    r = expected_crt[rel]
                    require(sha(data) == r["sha256"] and len(data) == r["bytes"], f"{app}: CRT changed {rel}")
                    pe.parse_data_directories(directories=[2])
                    v = pe.VS_FIXEDFILEINFO[0]
                    version = [v.FileVersionMS >> 16, v.FileVersionMS & 65535, v.FileVersionLS >> 16, v.FileVersionLS & 65535]
                    target = aliases.get(name, name)
                    require(target in providers and providers[target]["file_version"] >= version, f"{app}: REDIST older/missing for {rel}")
                    original_crt.append({"path": rel, "sha256": r["sha256"], "version": version, "target": target})
                    # Scope root/alias replacement as proposed, but retain nested canonical CRT's own imports pending preload review.
                    if name in aliases or rel.rsplit("/", 1)[0].casefold() == "_internal":
                        continue
                if name in system_names:
                    require(rel.rsplit("/", 1)[0].casefold() == "_internal", f"{app}: unexpected system copy {rel}")
                    system_rows.append({"path":rel,"bytes":len(data),"sha256":sha(data)})
                    continue
                if pe.FILE_HEADER.Machine != 0x8664:
                    # IL-only assemblies and foreign-architecture resources are explicitly out of this x64 dependency resolution.
                    deferred_arch.append({"path":rel,"machine":pe.FILE_HEADER.Machine,"sha256":sha(data)})
                    continue
                for row in imports:
                    old = row["name"]
                    if old in aliases:
                        r = expected_aliases.get(rel)
                        require(r is not None and r["old_import"] == old and r["import_symbols"] == row["symbols"] and row["type"] == "normal" and sha(data) == r["before_sha256"], f"{app}: alias consumer differs {rel}")
                        observed_aliases.add(rel)
                    if not relevant(old, providers, aliases):
                        continue
                    target = aliases.get(old, old)
                    requirements.setdefault(target,set()).update(row["symbols"])
                    scoped_consumers.setdefault(target,set()).add(rel)
        require(count == pe_count, f"{app}: native count differs ({count})")
    require(observed_aliases == set(expected_aliases), f"{app}: alias scope differs")
    require({x["path"] for x in original_crt} == set(expected_crt), f"{app}: CRT provider scope differs")
    system_rows.sort(key=lambda x:x["path"])
    roster = sha(json.dumps(system_rows,sort_keys=True,separators=(",",":")).encode())
    require(len(system_rows) == plan["system_names"] and roster == plan["system_copy_roster_sha256"], f"{app}: system copy scope differs")
    return {"raw_archive_sha256":archive_sha,"native_count":count,"original_crt":original_crt,
            "system_copy_roster_sha256":roster,"deferred_architecture":deferred_arch,
            "requirements":{k:sorted(v) for k,v in sorted(requirements.items())},
            "consumers":{k:sorted(v) for k,v in sorted(scoped_consumers.items())}}


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ("hub","tne-zip","tt-zip","selection","output"):
        parser.add_argument("--"+arg,type=Path,required=True)
    args=parser.parse_args()
    require(sys.platform == "win32" and sys.version_info[:3] == (3,14,11), "Use the reconciled CPython 3.14.11 Windows venv")
    require(importlib.metadata.version("pefile") == "2024.8.26", "Unexpected pefile version")
    hub=args.hub.resolve(strict=True)
    sys.path.insert(0,str(hub/"preflight/TransToolsCRT"))
    sys.path.insert(0,str(hub/"preflight/TransToolsFrozen"))
    sys.path.insert(0,str(hub/"scripts"))
    import pefile
    import review_reference as ref
    from stage_crt import ordinary_delay
    from system_runtime import SYSTEM_NAMES

    plan_path=hub/"docs/evidence/tne-tt-cp314-native-plan-step20.json"
    plan_data=plan_path.read_bytes().replace(b"\r\n",b"\n")
    require(sha(plan_data) == PLAN_SHA256, "Unreviewed native evidence")
    plan=json.loads(plan_data)["apps"]
    selected=json.loads(args.selection.read_text("utf-8-sig"))
    records=selected["records"]
    require(len(records)==4 and {r["name"] for r in records}==set(ref.FAMILIES), "Unexpected REDIST selection")
    providers={r["name"]:ref.parse_pe(ref.validate_record(r,selected["redist_directory"]),pefile) for r in records}
    for r in records:
        require(providers[r["name"]]["file_version"]==r["file_version"],"Provider file version mismatch")
    apps={a:raw_requirements(a,p,plan[a],providers,ref.ALIASES,set(SYSTEM_NAMES),pefile,ordinary_delay)
          for a,p in (("TNE",args.tne_zip),("TransTools",args.tt_zip))}
    req={}
    for app in apps.values():
        for name,symbols in app["requirements"].items():req.setdefault(name,set()).update(symbols)
    for p in providers.values():
        for row in p["normal"]+p["delay"]:
            req.setdefault(row["name"],set()).update(row["symbols"])
    resolved={}; failures=[]
    system=ref.SystemResolver()
    try:
        for name,symbols in sorted(req.items()):
            count=0
            for symbol in sorted(symbols):
                try:
                    ref.resolve_symbol(name,symbol,providers,system);count+=1
                except (ValueError,OSError) as exc:
                    failures.append({"module":name,"symbol":symbol,"error":str(exc)})
            resolved[name]={"required":len(symbols),"resolved":count}
    finally:system.close()
    for r in records:ref.validate_record(r,selected["redist_directory"])
    report={"scope":"Read-only static selected REDIST/host-System32 import coverage; not a stage, loader test, minimum OS or redistribution approval; real TT nested CRT/preload and non-x64 choices require separate review.",
            "status":"PASS" if not failures else "FAIL","windows_version":selected["windows_version"],"redist_directory":selected["redist_directory"],
            "reference_records":[{k:v for k,v in r.items() if k!="local_path"} for r in records],"apps":apps,"resolved":resolved,"failures":failures}
    with args.output.open("x",encoding="utf-8",newline="\n") as out:json.dump(report,out,indent=2);out.write("\n")
    raise SystemExit(1 if failures else 0)


if __name__=="__main__":main()
