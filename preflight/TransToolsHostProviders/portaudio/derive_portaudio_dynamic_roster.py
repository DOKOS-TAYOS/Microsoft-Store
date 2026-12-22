"""Read-only passive derivation of dynamic provider leads from pinned private evidence.

No execution or extraction of binaries/sources. The generated roster contains
only source identities, lookup sites and matching string offsets.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import tarfile
import zipfile


SCHEMA = "tt-r174-portaudio-dynamic-roster-v1"
SOURCE_COMMIT = "147dd722548358763a8b649b3e4b41dfffbcfbb6"
BINARY_COMMIT = "bf2681cd2c6c88c2ad83341049b2420d805d5353"
ARCHIVE = (1463329, "95457b809ce60d4d4790f84bb692e271f644e59d8adf96feb988c89ab52a506a")
BINARY = (307712, "ec080194f01e4095c7fb43dbd7ed05af922c5b34295056a9ff56782741d65481")
R168 = (3086399, "6b354a19c8f55aa88825aa4728d0cc1cd5e54805b8f9a1c249e41ffdffad5cf9")
R172 = (58550, "37fc5c7e94f2f91831c10b24309c791d3298c514af894df0cd8a7b35e4f7ce99")
R173 = (51869, "34e98940feab11c0be1c993f3ef9a8439e9a6b8a332a76e291acc174e58e8b4e")
DSOUND = "src/hostapi/dsound/pa_win_ds_dynlink.c"
DSOUND_STREAM = "src/hostapi/dsound/pa_win_ds.c"
WASAPI = "src/hostapi/wasapi/pa_win_wasapi.c"
WDMKS = "src/hostapi/wdmks/pa_win_wdmks.c"
SOURCE_FILES = {
    DSOUND: (9998, "ab836b225fcdc20df1e431cefda8147165be0de9e2a530aa36bd670e4e0f2de1", "e54df99720a726fe7c99039b2e4947de80625bd7"),
    DSOUND_STREAM: (124886, "863a4d5f1972ce43f9f7f318437b06984ef62e27cc5394b3a86119edf72b5a17", "2ccb4f8489e1399ca9b73a71d115b4f04f94932a"),
    WASAPI: (240857, "059ef9c9f749f12a83200cd9070af5f2f9d3bb1a3daedac2cfed689e09131dbe", "c76f302e68c8b35c5f3fa598a438e4c5a28497f1"),
    WDMKS: (239759, "927ca907bb663d1851cfba8a80898314ea3b795f224ab033941940089c616442", "161c2646cff549b3a1514e8ece3505b108b15738"),
}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def encode(value) -> bytes:
    return (json.dumps(value, sort_keys=True, ensure_ascii=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def identity(raw):
    return {"bytes": len(raw), "sha256": sha(raw)}


def read_pinned(path: Path, pin: tuple[int, str]) -> bytes:
    require(path.is_file() and path.stat().st_size == pin[0], "Pinned input size differs")
    raw = path.read_bytes()
    require((len(raw), sha(raw)) == pin, "Pinned input bytes differ")
    return raw


def find_literal(raw: bytes, text: str, section: tuple[int, int]) -> list[dict]:
    begin, end = section
    values = []
    for label, payload in (("ASCII", text.encode("ascii") + b"\0"),
                           ("UTF-16LE", (text + "\0").encode("utf-16le"))):
        for match in re.finditer(re.escape(payload), raw[begin:end]):
            offset = begin + match.start()
            # Avoid apparent ASCII suffix hits inside a longer identifier.
            if label == "ASCII" and offset > begin and (chr(raw[offset-1]).isascii()
                    and (chr(raw[offset-1]).isalnum() or raw[offset-1] == 95)):
                continue
            values.append({"encoding": label, "file_offset": offset,
                           "pe_section": ".rdata", "nul_terminated": True})
    require(values, "Expected string literal absent in pinned binary data section")
    return sorted(values, key=lambda x: x["file_offset"])


def pinned_rdata(raw):
    require(raw[:2] == b"MZ" and len(raw) >= 64, "DLL header differs")
    pe = struct.unpack_from("<I", raw, 60)[0]
    require(pe < len(raw) - 264 and raw[pe:pe+4] == b"PE\0\0", "DLL PE header differs")
    machine, count = struct.unpack_from("<HH", raw, pe + 4)
    optional_size = struct.unpack_from("<H", raw, pe + 20)[0]
    require(machine == 0x8664 and struct.unpack_from("<H", raw, pe + 24)[0] == 0x20B,
            "Expected native x64 PE")
    require(0 < count <= 96 and optional_size >= 112, "Invalid PE sections")
    start = pe + 24 + optional_size
    require(start + count * 40 <= len(raw), "Truncated PE section table")
    sections = []
    for i in range(count):
        off = start + i * 40
        name = raw[off:off+8].split(b"\0", 1)[0].decode("ascii")
        raw_size, file_off = struct.unpack_from("<II", raw, off+16)
        require(file_off + raw_size <= len(raw), "Section outside binary")
        if name == ".rdata":
            sections.append((file_off, file_off + raw_size))
    require(len(sections) == 1, "Unique .rdata section required")
    return sections[0]


def verify_lookup_sites(src: dict[str, list[str]]) -> tuple[list[dict], list[dict]]:
    groups = [
        {"dll": "dsound.dll", "host_api": "DirectSound", "load_path": DSOUND,
         "load_line": 135, "load_expression": 'LoadLibraryA("dsound.dll")'},
        {"dll": "avrt.dll", "host_api": "WASAPI", "load_path": WASAPI,
         "load_line": 1099, "load_expression": 'LoadLibraryA("avrt.dll")'},
        {"dll": "ksuser.dll", "host_api": "WDM-KS", "load_path": WDMKS,
         "load_line": 3810, "load_expression": 'LoadLibrary(TEXT("ksuser.dll"))'},
        {"dll": "avrt.dll", "host_api": "WDM-KS", "load_path": WDMKS,
         "load_line": 3821, "load_expression": 'LoadLibrary(TEXT("avrt.dll"))'},
    ]
    for row in groups:
        require(row["load_expression"] in src[row["load_path"]][row["load_line"]-1], "Source load site differs")
    require("_GetProc(fun, type, name)" in src[WASAPI][388]
            and "GetProcAddress(hDInputDLL,name)" in src[WASAPI][389]
            and "return FALSE;" in src[WASAPI][392], "WASAPI lookup macro differs")
    require("if (!SetupAVRT())" in src[WASAPI][2319]
            and "return paNoError;" in src[WASAPI][2322], "WASAPI host omission path differs")
    require("goto error;" in src[WDMKS][3811] and "goto error;" in src[WDMKS][3815],
            "WDM-KS pin setup gate differs")
    require("AvSetMmThreadCharacteristics != NULL" in src[WDMKS][5527]
            and "SetThreadPriority" in src[WDMKS][5553], "WDM-KS priority fallback differs")
    rows = []
    for index, line in enumerate(src[DSOUND], 1):
        m = re.search(r'GetProcAddress\( paWinDsDSoundEntryPoints\.hInstance_, "([A-Za-z0-9_]+)" \)', line)
        if not m:
            continue
        sym = m.group(1)
        if sym == "DirectSoundFullDuplexCreate":
            require("#ifdef PAWIN_USE_DIRECTSOUNDFULLDUPLEXCREATE" in src[DSOUND][179] and
                    "fall back to the half-duplex API" in src[DSOUND_STREAM][2225], "Full duplex guard/fallback differs")
            scope = "conditional-fallback"
            note = "Compile-guarded DX8 full-duplex lookup; literal present in selected binary; dummy and half-duplex retry."
        else:
            scope = "fallback-capable"
            note = "Source substitutes dummy entry point on missing symbol; not app-global requirement."
        require("Dummy" in src[DSOUND][index+1], "DirectSound dummy fallback differs")
        rows.append({"dll": "dsound.dll", "symbol": sym, "host_api": "DirectSound",
                     "path": DSOUND, "line": index, "load_line": 135,
                     "disposition": scope, "note": note})
    for index, line in enumerate(src[WASAPI], 1):
        if not 1103 <= index <= 1108:
            continue
        m = re.search(r'_GetProc\([^;]+?"([A-Za-z0-9_]+)"\);', line)
        require(m is not None, "WASAPI lookup row differs")
        rows.append({"dll": "avrt.dll", "symbol": m.group(1), "host_api": "WASAPI",
                     "path": WASAPI, "line": index, "load_line": 1099,
                     "disposition": "backend-prerequisite",
                     "note": "Desktop !PA_WINRT SetupAVRT returns false if absent; WASAPI initialization then returns paNoError without initializing host API, not an app-global requirement."})
    for index, line in enumerate(src[WDMKS], 1):
        m = re.search(r'GetProcAddress\(\s*(DllKsUser|paWinWDMKSAvRtEntryPoints\.hInstance),\s*"([A-Za-z0-9_]+)"\)', line)
        if not m:
            continue
        pin = m.group(1) == "DllKsUser"
        rows.append({"dll": "ksuser.dll" if pin else "avrt.dll", "symbol": m.group(2),
                     "host_api": "WDM-KS", "path": WDMKS, "line": index,
                     "load_line": 3810 if pin else 3821,
                     "disposition": "backend-prerequisite" if pin else "fallback-capable",
                     "note": "WDM-KS initialization branches to error if KS pin function unavailable." if pin else
                     "Source nominally falls back to time-critical priority without AVRT; partial-symbol absence/actual behavior not proven."})
    require(len(rows) == 18, "Dynamic lookup site count differs")
    return groups, rows


def derive(source_archive, dll, r168_artifact, r172_evidence, historical_roster):
    arch = read_pinned(source_archive, ARCHIVE)
    binary = read_pinned(dll, BINARY)
    art = read_pinned(r168_artifact, R168)
    prior = read_pinned(r172_evidence, R172)
    coverage = read_pinned(historical_roster, R173)
    prv = json.loads(prior)
    require(prv["portaudio_source"]["commit"] == SOURCE_COMMIT and
            prv["binary_publication"]["commit"] == BINARY_COMMIT, "r172 input provenance differs")
    selected = prv["binary_publication"]["selected_member"]
    require(selected["sha256"] == BINARY[1] and selected["bytes"] == BINARY[0], "r172 selected DLL differs")
    src, source_files = {}, []
    with tarfile.open(fileobj=io.BytesIO(arch), mode="r:gz") as t:
        all_names = t.getnames()
        require(len(all_names) == len(set(all_names)), "Duplicate archive paths")
        for path, (size, digest, blob) in SOURCE_FILES.items():
            entry = t.getmember(f"portaudio-{SOURCE_COMMIT}/{path}")
            require(entry.isfile() and entry.size == size, "Source archive entry differs")
            fp = t.extractfile(entry)
            require(fp is not None, "Source file unreadable")
            with fp:
                raw = fp.read()
            require((len(raw), sha(raw)) == (size, digest) and
                    hashlib.sha1(f"blob {size}\0".encode() + raw).hexdigest() == blob,
                    "Exact source file/commit blob differs")
            source_files.append({"path": path, **identity(raw), "git_blob": blob})
            src[path] = raw.decode("latin1").splitlines()
    section = pinned_rdata(binary)
    groups, sites = verify_lookup_sites(src)
    dlls = []
    for name in sorted({g["dll"] for g in groups}):
        dlls.append({"dll": name, "binary_literals": find_literal(binary, name, section),
                     "source_load_sites": [g for g in groups if g["dll"] == name]})
    pairs = []
    for name, sym in sorted({(x["dll"], x["symbol"]) for x in sites}):
        witnesses = [x for x in sites if (x["dll"], x["symbol"]) == (name, sym)]
        dispositions = {w["disposition"] for w in witnesses}
        gate = "backend-prerequisite" if "backend-prerequisite" in dispositions else (
            "conditional-fallback" if "conditional-fallback" in dispositions else "fallback-capable")
        pairs.append({"dll": name, "symbol": sym, "disposition": gate,
                      "binary_literals": find_literal(binary, sym, section),
                      "source_lookup_sites": witnesses})
    require(len(pairs) == 15 and sum(r["disposition"] == "backend-prerequisite" for r in pairs) == 7,
            "Unique target pair/group counts differ")
    graph_members = {}
    r168_graph = {}
    with zipfile.ZipFile(io.BytesIO(art)) as z:
        require(len(z.namelist()) == len(set(z.namelist())) == 71 and z.testzip() is None, "r168 archive closure differs")
        for role in ("app", "probe"):
            inv_raw = z.read(f"combined-evidence/{role}-combined-inventory.json")
            graph_raw = z.read(f"combined-evidence/{role}-combined-graph.json")
            inv, graph = json.loads(inv_raw), json.loads(graph_raw)
            path = "_internal/_sounddevice_data/portaudio-binaries/libportaudio64bit.dll"
            rows = [r for r in inv["files"] if r["path"] == path]
            require(len(rows) == 1 and rows[0]["bytes"] == BINARY[0] and rows[0]["sha256"] == BINARY[1]
                    and rows[0]["machine"] == "x64", "r168 selected binary identity differs")
            g = [r for r in graph if r["path"] == path]
            require(len(g) == 1 and all(g[0][k] == v for k, v in rows[0].items()), "r168 graph identity differs")
            dynamic_names = {x["dll"] for x in dlls}
            require(not (dynamic_names & {i["name"] for r in graph for i in r["imports"]}),
                    "Dynamic provider present in static r168 graph (review required)")
            graph_members[role] = {"inventory": identity(inv_raw), "graph": identity(graph_raw)}
            r168_graph[role] = {"path": path, "dll_sha256": BINARY[1],
                                "imports": [{"name": i["name"], "type": i["type"], "symbols": len(i["symbols"])}
                                            for i in g[0]["imports"]],
                                "target_dll_names_absent_from_entire_static_graph": True}
    require(r168_graph["app"] == r168_graph["probe"], "App/probe PortAudio historical graph differs")
    old_pairs = set(map(tuple, json.loads(coverage)["system32_pairs"]))
    ancillary = []
    for dll_name, symbol, line in [
        ("kernel32.dll", "IsWow64Process", 1146),
        ("kernel32.dll", "VerSetConditionMask", 1187),
        ("kernel32.dll", "VerifyVersionInfoA", 1188),
        ("ntdll.dll", "RtlGetVersion", 1226),
        ("kernel32.dll", "GetVersion", 1248),
    ]:
        require(f'"{symbol}"' in src[WASAPI][line-1], "Ancillary WASAPI version lookup differs")
        covered = (dll_name, symbol) in old_pairs
        ancillary.append({"dll": dll_name, "symbol": symbol, "path": WASAPI, "line": line,
                          "already_in_historical_r173_direct_pair_roster": covered,
                          "probe_in_new_scope": not covered,
                          "disposition": "ancillary-version-check-fallback",
                          "binary_literals": find_literal(binary, symbol, section)})
    ancillary = sorted(ancillary, key=lambda r: (r["dll"], r["symbol"]))
    require([(r["dll"], r["symbol"]) for r in ancillary if r["probe_in_new_scope"]] ==
            [("kernel32.dll", "IsWow64Process"), ("ntdll.dll", "RtlGetVersion")],
            "Uncovered existing-module scope differs")
    require("return FALSE;" in src[WASAPI][1148] and "fallback to GetVersion if RtlGetVersion is missing" in src[WASAPI][1241],
            "Ancillary WASAPI version fallback differs")
    return {"schema": SCHEMA, "scope": "Passive exact-source/exact-binary literal leads for three dynamically loaded DLL names plus two previously uncovered existing-module version-helper lookups; not proof of actual executed path or complete dynamic closure.",
            "inputs": {"portaudio_source": {**identity(arch), "commit": SOURCE_COMMIT,
                                              "tree": prv["portaudio_source"]["tree"]},
                       "selected_portaudio_binary": {**identity(binary), "machine": "AMD64",
                                                      "binary_repository_commit": BINARY_COMMIT},
                       "r172_portaudio_attribution": identity(prior), "r168_artifact": {**identity(art),
                                                                                       "artifact_id": 17486751344,
                                                                                       "run_id": 50906830201,
                                                                                       "graph_inventory_members": graph_members},
                       "r173_historical_roster": identity(coverage)},
            "source_files": sorted(source_files, key=lambda r: r["path"]),
            "binary_rdata_file_range": list(section),
            "r168_app_probe_selected_binary_graph": r168_graph,
            "dlls": dlls,
            "pairs": pairs,
            "counts": {"distinct_dlls": 3, "unique_symbol_pairs": 15, "lookup_sites": 18,
                       "backend_prerequisite_pairs": 7, "fallback_capable_pairs": 7, "conditional_fallback_pairs": 1,
                       "existing_module_ancillary_sites": 5, "existing_module_previously_covered": 3,
                       "existing_module_new_pairs": 2, "total_new_probe_pairs": 17},
            "existing_module_version_helpers": ancillary,
            "limits": ["The conditional source branches and exact NUL-terminated literal signals corroborate names, not call-site execution, preprocessor/link closure or app-wide dependency requirements.",
                       "DirectSound and WDM-KS fallback branches are source observations, not proof of behavior if symbols are absent; all three host APIs are feature paths, not proven production requirements.",
                       "No actual application dynamic load, audio/microphone/device use, packaged provider, transitive closure, minimum OS or installed acceptance."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source-archive", "dll", "r168-artifact", "r172-evidence", "historical-roster", "output"):
        parser.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    roster = derive(args.source_archive, args.dll, args.r168_artifact, args.r172_evidence, args.historical_roster)
    raw = encode(roster)
    with args.output.open("xb") as fp:
        fp.write(raw)
    print(f"{len(raw)} bytes SHA-256 {sha(raw)}")


if __name__ == "__main__":
    main()
