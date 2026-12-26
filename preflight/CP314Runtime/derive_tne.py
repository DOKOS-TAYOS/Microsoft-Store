"""Private TNE CP314 native-only derivation from the reviewed raw ZIP.

Default mode predicts the exact inventory without writing a payload. Windows
stage requires the original successful REDIST report and retained selection,
and uses the old exact architecture/source and PE rewrite checks. The output
is NOT an MSIX or a distributable freeze: notices/rights and pack review remain.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import importlib.metadata as md
import json
import re
import sys
import sysconfig
import zipfile
from pathlib import Path, PurePosixPath

PLAN_SHA = "29e86d18e408194cf7e4e839f7c6dcbb03c2059487eb1595d1757c7204b803b7"
PLAN_PATH = "docs/evidence/tne-cp314-native-derivation-step25.json"
ENTRY = "TensorNetworkEditor.exe"
RUNTIME = {
    "bottle":"0.13.5", "cffi":"2.1.1", "clr-loader":"0.3.1", "contourpy":"1.4.0",
    "cycler":"0.12.1", "fonttools":"4.69.1", "kiwisolver":"1.5.1", "matplotlib":"3.11.2",
    "numpy":"2.5.5", "opt-einsum":"3.4.0", "packaging":"26.4", "pillow":"13.0.0",
    "proxy-tools":"0.1.0", "pycparser":"3.12", "pyparsing":"3.3.4", "python-dateutil":"4.0.0",
    "pythonnet":"3.2.1", "pywebview":"6.2.1", "tensor-network-editor":"1.1.1",
    "typing-extensions":"4.16.0", "tzdata":"2026.6", "setuptools":"84.1.0", "wheel":"0.46.2",
}
# The exact kiwisolver pin is 1.5.1 in the retained lock.
ALIAS = "msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll"
NATIVE = {".dll", ".pyd", ".exe"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def row(path, data):
    return {"path": path, "bytes": len(data), "sha256": sha(data)}


def inventory_digest(rows):
    return sha(json.dumps(sorted(rows.values(), key=lambda r: r["path"]),
                          sort_keys=True, separators=(",", ":")).encode())


def safe_path(name):
    parts = PurePosixPath(name).parts
    require(bool(parts) and name == "/".join(parts) and not name.startswith("/")
            and all(p not in (".", "..") and not p.endswith((" ", "."))
                    and not re.search(r'[<>:"\\|?*\x00-\x1f]', p)
                    and p.split(".", 1)[0].upper() not in
                    {"CON","PRN","AUX","NUL",*(f"COM{i}" for i in range(1,10)),
                     *(f"LPT{i}" for i in range(1,10))} for p in parts),
            f"Unsafe payload path: {name}")
    return name


def load_plan(hub):
    data = (hub / PLAN_PATH).read_bytes().replace(b"\r\n", b"\n")
    require(sha(data) == PLAN_SHA, "Unreviewed derivation plan")
    return json.loads(data)


def edit_bytes(data, edit):
    require(sha(data) == edit["before_sha256"], "Consumer preimage differs")
    require(edit["time_date_stamp"] == edit["security_directory_size"] ==
            edit["bound_import_directory_size"] == 0, "Signed/bound edit refused")
    off = edit["import_name_offset"]
    old = edit["old_import"].encode("ascii")
    new = edit["target_import"].encode("ascii")
    require(off >= 0 and len(new) <= len(old)
            and data[off:off+len(old)+1] == old+b"\0", "Import string differs")
    out = data[:off] + new.ljust(len(old), b"\0") + data[off+len(old):]
    require(len(out) == len(data) and sha(out) == edit["after_sha256"],
            "Unexpected postimage")
    return out


def predict(archive, plan):
    require(file_sha(archive) == plan["raw_sha256"], "Raw ZIP identity differs")
    raw = {}
    seen = set()
    edits = {e["path"]: e for e in plan["edits"]}
    with zipfile.ZipFile(archive) as z:
        for i in z.infolist():
            if not i.filename.startswith(plan["raw_prefix"]):
                continue
            require(i.orig_filename == i.filename and not i.is_dir()
                    and (i.external_attr >> 16) & 0o170000 != 0o120000,
                    "Unexpected ZIP object")
            name = safe_path(i.filename[len(plan["raw_prefix"]):])
            require(name.casefold() not in seen, "Case collision")
            seen.add(name.casefold())
            data = z.read(i)
            raw[name] = row(name, data)
            if name in edits:
                edit_bytes(data, edits[name])
    require(len(raw) == plan["raw_count"] and inventory_digest(raw) == plan["raw_inventory_sha256"]
            and raw[ENTRY]["sha256"] == plan["exe_sha256"], "Raw inventory differs")
    result = dict(raw)
    for group in ("removed_system", "removed_crt", "removed_architecture"):
        for r in plan[group]:
            require(result.pop(r["path"]) == r, "Removal preimage differs")
    for e in plan["edits"]:
        result[e["path"]] = dict(result[e["path"]], sha256=e["after_sha256"])
    for r in plan["providers"] + plan["markers"]:
        require(safe_path(r["path"]).casefold() not in {n.casefold() for n in result},
                "Addition already exists")
        result[r["path"]] = r
    require(len(result) == plan["expected_native_only_count"]
            and sum(r["bytes"] for r in result.values()) == plan["expected_native_only_bytes"]
            and inventory_digest(result) == plan["expected_native_only_inventory_sha256"],
            "Predicted candidate differs")
    return raw, result


def runtime_source_file(dist, item, prefix, site_roots, package):
    """Resolve pip RECORD paths without following a reference outside the venv.

    RECORD permits leading parent components for installed scripts/data. Do not
    skip those sources: require containment, a recorded hash/length, and scan
    their verified bytes. Ordinary package files keep the prior scan scope.
    """
    relative = PurePosixPath(item.as_posix())
    diagnostic = f"{package}/{item.as_posix()}"
    require(not relative.is_absolute() and bool(relative.parts),
            f"Unexpected runtime source path: {diagnostic}")
    parts = list(relative.parts)
    leading = 0
    while leading < len(parts) and parts[leading] == "..":
        leading += 1
    require(leading < len(parts), f"Unexpected runtime source path: {diagnostic}")
    # Windows path rules apply to the non-parent tail, including drive syntax,
    # reserved components, and any embedded parent traversal.
    safe_path("/".join(parts[leading:]))
    root = Path(dist.locate_file("")).resolve()
    require(root in site_roots and root.is_relative_to(prefix),
            f"Unexpected runtime distribution location: {package}")
    candidate = Path(dist.locate_file(item)).resolve()
    require(candidate == root.joinpath(*parts).resolve()
            and candidate.is_relative_to(prefix),
            f"Runtime source outside selected venv: {diagnostic}")
    if not leading:
        require(candidate.is_relative_to(root),
                f"Runtime package source outside site-packages: {diagnostic}")
        return relative, candidate, None
    require(candidate.is_file(), f"Missing installed RECORD source: {diagnostic}")
    data = candidate.read_bytes()
    record_hash = item.hash
    encoded = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode("ascii")
    require(record_hash is not None and record_hash.mode == "sha256"
            and record_hash.value == encoded and item.size == len(data),
            f"Installed external RECORD source differs: {diagnostic}")
    return relative, candidate, data


def loader_source_gate(names):
    """Literal references in selected retained runtime Python sources, not dynamic closure."""
    found = []
    external = []
    prefix = Path(sys.prefix).resolve()
    site_roots = {Path(sysconfig.get_path(kind)).resolve() for kind in ("purelib", "platlib")}
    for package, version in RUNTIME.items():
        dist = md.distribution(package)
        require(dist.version == version, f"Unexpected installed runtime: {package}")
        for item in dist.files or []:
            relative = PurePosixPath(item.as_posix())
            if (relative.suffix not in {".py", ".pyi"}
                    and "load-order" not in relative.name.lower()):
                continue
            relative, path, verified = runtime_source_file(dist, item, prefix, site_roots, package)
            if verified is not None:
                external.append({"distribution":package, "path":relative.as_posix(),
                                 "bytes":len(verified), "sha256":sha(verified)})
            if not path.is_file():
                continue
            data = (verified if verified is not None else path.read_bytes()).lower()
            hits = sorted(n for n in names if n.encode() in data or n.encode("utf-16le") in data)
            if hits:
                found.append({"distribution":package, "path":relative.as_posix(), "names":hits})
    require(not found, f"Runtime source references removed DLLs: {found}")
    return {"runtime_distributions":len(RUNTIME),"literal_removal_references":found,
            "verified_outside_site_packages":external}


def stage(hub, archive, plan, raw, expected, report_path, selection_path, output):
    require(sys.platform == "win32" and sys.version_info[:3] == (3,14,11)
            and sys.maxsize > 2**32, "Use retained CP314 Windows x64 venv")
    require(md.version("pefile") == "2024.8.26", "Unexpected PE parser version")
    require(file_sha(report_path) == plan["reference_report_sha256"],
            "Unreviewed REDIST report")
    report = json.loads(report_path.read_bytes())
    selection = json.loads(selection_path.read_text(encoding="utf-8-sig"))
    require(report["status"] == "PASS" and not report["failures"]
            and selection["redist_directory"] == plan["reference_directory"]
            and report["apps"]["TNE"]["raw_archive_sha256"] == plan["raw_sha256"],
            "REDIST gate differs")
    require([{k:v for k,v in r.items() if k != "local_path"} for r in selection["records"]]
            == report["reference_records"], "Selection/report differ")

    for path in ("scripts", "preflight/TransToolsCRT", "release/TensorNetworkEditor"):
        sys.path.insert(0,str(hub/path))
    from review_reference import validate_record
    from native_review import verify_sources
    from probe_win32_runtime import rewrite_imports
    # Match the previously reviewed pywebview/CLR source fragments before pruning.
    verify_sources()
    source = loader_source_gate({PurePosixPath(r["path"]).name.lower()
                                 for r in plan["removed_system"]} | {ALIAS})
    providers = {}
    wanted = {r["path"].split("/")[-1]:r for r in plan["providers"]}
    for r in selection["records"]:
        if r["name"] in wanted:
            record = wanted[r["name"]]
            data = validate_record(r, selection["redist_directory"])
            require(row(record["path"],data)==record, "REDIST bytes differ")
            providers[record["path"]] = data
    require(len(providers) == len(wanted), "Missing provider")

    # Preflight all replacements (including old parser's semantic import checks)
    # before creating the candidate directory.
    edits = {e["path"]:e for e in plan["edits"]}
    images = {}
    with zipfile.ZipFile(archive) as z:
        for name,e in edits.items():
            data = z.read(plan["raw_prefix"]+name)
            post = edit_bytes(data,e)
            require(rewrite_imports(data,{e["old_import"]:e["target_import"]})==post,
                    "Independent PE rewrite differs")
            images[name] = post
    marker = plan["architecture_marker_text"].encode()
    for r in plan["markers"]:
        require(row(r["path"],marker)==r,"Architecture marker differs")
        images[r["path"]]=marker
    images.update(providers)

    require(not output.exists() and not output.is_symlink() and not output.is_junction(),
            "Choose a new private output directory")
    output = output.parent.resolve(strict=True)/output.name
    require(not output.is_relative_to(hub) and not archive.resolve().is_relative_to(output),
            "Output must be separate from hub and raw ZIP")
    output.mkdir()
    payload=output/"payload"
    payload.mkdir()
    aliases=[ALIAS.encode(),ALIAS.encode("utf-16le")]
    historical=plan["historical_record"]
    hits=[]
    with zipfile.ZipFile(archive) as z:
        for name,r in sorted(expected.items()):
            data=images[name] if name in images else z.read(plan["raw_prefix"]+name)
            require(row(name,data)==r,"Candidate bytes differ")
            if any(a in data.lower() for a in aliases):
                require(name==historical["path"] and r["sha256"]==historical["sha256"],
                        f"Unexpected remaining alias: {name}")
                hits.append(name)
            path=payload/name
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as f:
                f.write(data)
    require(hits==[historical["path"]],"Historical RECORD evidence differs")
    observed={}
    for path in payload.rglob("*"):
        require(not path.is_symlink() and not path.is_junction(),"Unexpected link")
        if path.is_file():
            name=path.relative_to(payload).as_posix()
            observed[name]={"path":name,"bytes":path.stat().st_size,"sha256":file_sha(path)}
    require(observed==expected and file_sha(archive)==plan["raw_sha256"],
            "Derived tree or original ZIP changed")
    result={"scope":"Native-only private derivative; no MSIX, execution, rights, complete notices or minimum OS claim.",
            "status":"PASS","raw_sha256":plan["raw_sha256"],"plan_sha256":PLAN_SHA,
            "native_only_inventory_sha256":inventory_digest(observed),"file_count":len(observed),
            "payload_bytes":sum(r["bytes"] for r in observed.values()),
            "source_gate":source,"historical_record":hits[0],"entry_sha256":observed[ENTRY]["sha256"],
            "native_reference_report_sha256":plan["reference_report_sha256"]}
    for name,value in (("native-only-inventory.json",sorted(observed.values(),key=lambda r:r["path"])),
                       ("derivation-result.json",result)):
        with (output/name).open("x",encoding="utf-8",newline="\n") as f:
            json.dump(value,f,indent=2);f.write("\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hub",type=Path,required=True)
    parser.add_argument("--raw-zip",type=Path,required=True)
    parser.add_argument("--reference",type=Path)
    parser.add_argument("--selection",type=Path)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--confirm-private-derivation",action="store_true")
    args=parser.parse_args()
    hub=args.hub.resolve(strict=True)
    plan=load_plan(hub)
    raw,expected=predict(args.raw_zip,plan)
    if args.confirm_private_derivation:
        require(all((args.reference,args.selection,args.output)),"Missing stage inputs")
        stage(hub,args.raw_zip,plan,raw,expected,args.reference,args.selection,args.output)
    else:
        require(not any((args.reference,args.selection,args.output)),"Stage arguments require explicit confirmation")
        print(json.dumps({"scope":"Prediction only, no stage","files":len(expected),
                          "bytes":sum(r["bytes"] for r in expected.values()),
                          "inventory_sha256":inventory_digest(expected)},indent=2))


if __name__=="__main__":
    main()
