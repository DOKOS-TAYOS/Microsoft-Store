"""Read-only crosswalk of the historical r168 graph and pinned reference archives.

Run: python -I review_packaged_exports.py --r168 ZIP --embed ZIP --numpy WHL
    --pefile WHL --setup ZIP --tcltk-references DIR --report NEW_JSON
No native DLL execution; pefile is loaded from the exact recorded tool wheel.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import struct
import sys
import zipfile

PINS = {
    "r168": "6b354a19c8f55aa88825aa4728d0cc1cd5e54805b8f9a1c249e41ffdffad5cf9",
    "embed": "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3",
    "numpy": "919eb420662b0b4ba34889df503f3d5329775b0c1d5f7e5f5af4fba8315b1e30",
    "setup": "17e4ee587e0ecee4674040da8b248e151475ff65becae18fe0ec81f8312b5035",
    "pefile": "76f8b485dcd3b1bb8166f1128d395fa3d87af26360c2358fb75b80019b957c6f",
}
CORE = ("libcrypto-3.dll", "libffi-8.dll", "libssl-3.dll", "python3.dll",
        "python312.dll", "sqlite3.dll")
ILP = "libscipy_openblas64_-4e39871015dc1470c682dc512497ee22.dll"
LP = "libscipy_openblas-197ee2fc9b4d071f7e048078cac74115.dll"
CRT = ("msvcp140.dll", "vcomp140.dll", "vcruntime140.dll", "vcruntime140_1.dll")
TCLTK = ("tcl86t.dll", "tk86t.dll", "zlib1.dll")
GRAPH = "combined-evidence/app-combined-graph.json"
INVENTORY = "combined-evidence/app-combined-inventory.json"
ABI = "lp64-evidence/abi-review.json"
STAGE = "tt-evidence/app-crt-stage-result.json"
REDIST = "tt-evidence/crt-selected-reference.json"


def insist(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def inspect(raw):
    import pefile
    pe = pefile.PE(data=raw, fast_load=True, max_symbol_exports=32768)
    insist(pe.FILE_HEADER.Machine == 0x8664, "Not AMD64 PE")
    pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_EXPORT"]])
    warnings = pe.get_warnings()
    expected_zero_entry = [
        "SizeOfHeaders is smaller than AddressOfEntryPoint: this file cannot run under Windows 8.",
        "AddressOfEntryPoint lies outside the sections' boundaries. AddressOfEntryPoint: 0x0",
    ]
    insist(not warnings or (pe.OPTIONAL_HEADER.AddressOfEntryPoint == 0 and warnings == expected_zero_entry),
           "Unexpected PE export parser warnings: " + repr(warnings))
    d = pe.DIRECTORY_ENTRY_EXPORT.struct
    table = pe.get_data(d.AddressOfFunctions, d.NumberOfFunctions * 4)
    insist(len(table) == d.NumberOfFunctions * 4, "Short export address table")
    slots = struct.unpack("<" + "I" * d.NumberOfFunctions, table)
    by_name = {}
    for symbol in pe.DIRECTORY_ENTRY_EXPORT.symbols:
        if symbol.name is None:
            continue
        name = symbol.name.decode("ascii")
        idx = symbol.ordinal - d.Base
        insist(0 <= idx < len(slots) and slots[idx] == symbol.address != 0, "Invalid named export slot")
        insist(name not in by_name, "Duplicate export name")
        if symbol.forwarder:
            forwarder = symbol.forwarder.decode("ascii")
        else:
            insist(pe.get_section_by_rva(symbol.address) is not None, "Direct RVA outside PE sections")
            forwarder = None
        by_name[name] = {"ordinal": symbol.ordinal, "rva": symbol.address, "forwarder": forwarder}
    insist(len(by_name) == d.NumberOfNames, "Named export count mismatch")
    return by_name, warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for k in PINS:
        parser.add_argument("--" + k, required=True, type=Path)
    parser.add_argument("--tcltk-references", required=True, type=Path, help="directory with the three privately recovered exact setup DLLs")
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--compact-report", type=Path)
    args = parser.parse_args()
    insist(not args.report.exists(), "Report must be a new path")
    insist(args.compact_report is None or (args.compact_report != args.report and not args.compact_report.exists()),
           "Compact report must be a distinct new path")
    for k, expected in PINS.items():
        insist(sha(getattr(args, k).read_bytes()) == expected, "Pinned archive mismatch: " + k)
    with zipfile.ZipFile(args.setup) as setup:
        insist(setup.testzip() is None and "python-3.12.10-amd64.exe" in setup.namelist(), "Setup ZIP member/CRC mismatch")
    sys.path.insert(0, str(args.pefile))
    with zipfile.ZipFile(args.r168) as z, zipfile.ZipFile(args.embed) as embed, zipfile.ZipFile(args.numpy) as numpy:
        evidence = {k: z.read(k) for k in (GRAPH, INVENTORY, ABI, STAGE, REDIST)}
        inv = json.loads(evidence[INVENTORY])
        graph = json.loads(evidence[GRAPH])
        insist(inv["file_count"] == 2507 and inv["pe_count"] == 282 and len(graph) == 282, "Unexpected historical tree")
        providers = collections.defaultdict(list)
        identities = {}
        for row in inv["files"]:
            if row.get("machine"):
                insist(row["machine"] == "x64", row["path"])
                providers[row["path"].rsplit("/", 1)[-1].lower()].append(row)
                identities[row["path"]] = row
        required = collections.defaultdict(set)
        for row in graph:
            insist(all(row[k] == identities[row["path"]][k] for k in ("bytes", "sha256", "machine")), "Graph identity mismatch")
            for imp in row["imports"]:
                module = imp["name"].lower()
                if module in providers:
                    insist(all(isinstance(n, str) and not n.startswith("#") for n in imp["symbols"]), "Unexpected ordinal import")
                    required[module].update(imp["symbols"])
        insist(set(required) == set(CORE + (ILP, LP) + CRT + TCLTK), "Unexpected packaged roster")
        insist(sum(map(len, required.values())) == 3573, "Unexpected pair count")
        for module in required:
            insist(len({(p["bytes"], p["sha256"]) for p in providers[module]}) == 1, "Ambiguous provider identities")
        records = {}
        exports = {}
        for module in CORE + (ILP,) + TCLTK:
            if module in TCLTK:
                # The separately reviewed passive Burn/MSI/CAB extraction retains
                # these exact bytes privately. The independent graph SHA/size check
                # below is the acceptance gate, not a path or archive-name claim.
                member, label = module, "setup-derived-exact-reference"
                raw = (args.tcltk_references / module).read_bytes()
            else:
                archive, member, label = (numpy, "numpy.libs/" + module, "numpy") if module == ILP else (embed, module, "embed")
                raw = archive.read(member)
            p = providers[module][0]
            insist(sha(raw) == p["sha256"] and len(raw) == p["bytes"], "Reference differs from inventory: " + module)
            exports[module], warnings = inspect(raw)
            records[module] = {"status": "exact-reference-static-export-check", "archive": label,
                               "member": member, "providers": providers[module], "required_count": len(required[module]),
                               "named_exports": len(exports[module]), "pefile_warnings": warnings}

        def chain(module, name, seen):
            target = module, name
            insist(target not in seen, "Circular forwarder: " + repr(target))
            insist(module in exports and name in exports[module], "Unverified forwarder/required name: " + repr(target))
            record = exports[module][name]
            if record["forwarder"] is None:
                return [{"module": module, "name": name, **record}]
            dest, sym = record["forwarder"].rsplit(".", 1)
            dest = dest.lower()
            if not dest.endswith(".dll"):
                dest += ".dll"
            return [{"module": module, "name": name, **record}] + chain(dest, sym, seen | {target})

        for module in exports:
            checks = {name: chain(module, name, set()) for name in sorted(required[module])}
            records[module].update({"direct": sum(len(v) == 1 for v in checks.values()),
                                    "forwarded_to_exact_reference": sum(len(v) > 1 for v in checks.values()),
                                    "checks": checks})
        abi = json.loads(evidence[ABI])
        cand = abi["candidate"]
        insist(all(cand[k] == providers[LP][0][k] for k in ("sha256", "bytes", "machine")), "LP64 historical identity mismatch")
        insist(abi["passed"] and abi["r163_required_names"] == len(required[LP]), "LP64 archived result mismatch")
        insist(all(n in cand["named_exports"] and cand["named_exports"][n]["forwarder"] is None
                   for n in required[LP]), "LP64 historical pair missing")
        records[LP] = {"status": "archived-r168-abi-evidence-only", "providers": providers[LP],
                       "required_count": len(required[LP]), "required_names": sorted(required[LP])}
        stage = json.loads(evidence[STAGE])
        redist = json.loads(evidence[REDIST])
        # Selected-reference identities checked against the exact stage/inventory (including identical duplicate basenames).
        selected = {row["name"]: row for row in redist["records"]}
        for module in CRT:
            insist(all(p[k] == selected[module][k] for p in providers[module] for k in ("bytes", "sha256")),
                   "CRT selected identity mismatch: " + module)
            known = stage["target_checks"]["required"][module]
            names = {c["symbol"] for c in known["checks"] if c["kind"] == "selected-redist-export" and c["module"] == module}
            insist(names == required[module] and known["symbols"] == len(names), "CRT archived pair mismatch: " + module)
            records[module] = {"status": "archived-r168-selected-redist-evidence-only",
                               "providers": providers[module], "required_count": len(names), "required_names": sorted(names)}
        report = {"scope": "Historical r168 packaged basename and named import crosswalk; static exact reference PE exports or separately labeled archive evidence; not Windows loader, current freeze or installed product",
                  "pinned_archives_sha256": PINS,
                  "r168_member_sha256": {k: sha(v) for k,v in evidence.items()},
                  "counts": {"total": 3573, "exact_reference_static": sum(len(required[m]) for m in exports),
                             "archived_only": len(required[LP])+sum(len(required[m]) for m in CRT),
                             "pending": 0},
                  "modules": records}
        with args.report.open("x", encoding="utf-8", newline="\n") as f:
            json.dump(report, f, ensure_ascii=True, indent=2, sort_keys=True)
            f.write("\n")
        if args.compact_report:
            report["full_detailed_report_sha256"] = sha(args.report.read_bytes())
            for record in report["modules"].values():
                if "checks" not in record:
                    continue
                checks = record.pop("checks")
                record["direct_names"] = sorted(n for n, v in checks.items() if len(v) == 1)
                record["forwarded_names"] = {n: [(e["module"], e["name"]) for e in v]
                                             for n, v in checks.items() if len(v) > 1}
            with args.compact_report.open("x", encoding="utf-8", newline="\n") as f:
                json.dump(report, f, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
                f.write("\n")


if __name__ == "__main__":
    main()
