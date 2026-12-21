"""Read-only x64 VC145 reference and bounded current-host system API checks."""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import re
import sys
from pathlib import Path

REQ_SHA = "ba72c022fe0974ac9fd58b0778eaa8039de66d651180ab9a822d3f85264dffc8"
PE_WHEEL_SHA = "76f8b485dcd3b1bb8166f1128d395fa3d87af26360c2358fb75b80019b957c6f"
MIN_VERSION = (14, 52, 37025, 0)
FAMILIES = {
    "msvcp140.dll": "Microsoft.VC145.CRT",
    "vcruntime140.dll": "Microsoft.VC145.CRT",
    "vcruntime140_1.dll": "Microsoft.VC145.CRT",
    "vcomp140.dll": "Microsoft.VC145.OpenMP",
}
ALIASES = {
    "msvcp140-8f141b4454fa78db34bc1f28c571b4da.dll": "msvcp140.dll",
    "msvcp140-a4c2229bdc2a2a630acdc095b4d86008.dll": "msvcp140.dll",
}
SYSTEM_DLLS = frozenset({
    "kernel32.dll", "kernelbase.dll", "ntdll.dll", "advapi32.dll", "user32.dll",
    "ucrtbase.dll", "bcrypt.dll", "ole32.dll", "shell32.dll", "msvcrt.dll",
    "ws2_32.dll", "psapi.dll", "version.dll", "secur32.dll", "normaliz.dll",
    "combase.dll", "shlwapi.dll", "gdi32.dll", "oleaut32.dll", "rpcrt4.dll",
})


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def dll_name(name: str) -> str:
    name = name.lower()
    require(bool(re.fullmatch(r"[a-z0-9_][a-z0-9_.-]*\.dll", name)) and ".." not in name, "Invalid DLL name")
    return name


def is_system_name(name: str) -> bool:
    return name in SYSTEM_DLLS or bool(re.fullmatch(r"(?:api|ext)-ms-win-[a-z0-9-]+\.dll", name))


def read_requirements(path: Path) -> dict:
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    require(digest(raw) == REQ_SHA, "Unreviewed requirements bytes")
    result = json.loads(raw)
    require(set(result["runtime_imports"]) == set(FAMILIES) | set(ALIASES), "Unexpected runtime names")
    require(tuple(result["basis"]["min_redist_version"]) == MIN_VERSION, "Unexpected floor")
    require(result["basis"]["observed_pe_paths"] == 279 and result["basis"]["unavailable_pe_paths"] == 50, "Incorrect evidence scope")
    expected = {"msvcp140.dll": 92, "vcomp140.dll": 18, "vcruntime140.dll": 33, "vcruntime140_1.dll": 1}
    merged = merged_requirements(result)
    require({k: len(v) for k, v in merged.items()} == expected, "Unexpected symbol unions")
    require(len(result["os_imports"]) == 16 and sum(map(len, result["os_imports"].values())) == 446, "Unexpected OS subset")
    require(all(is_system_name(dll_name(x)) for x in result["os_imports"]), "Unreviewed OS name")
    return result


def merged_requirements(req: dict) -> dict[str, set[str]]:
    result: dict[str, set[str]] = {}
    for name, row in req["runtime_imports"].items():
        result.setdefault(ALIASES.get(name, name), set()).update(row["symbols"])
    return result


def validate_record(row: dict, directory: str) -> bytes:
    name = row["name"]
    require(name in FAMILIES, "Unknown REDIST member")
    expected = f"VC/Redist/MSVC/{directory}/x64/{FAMILIES[name]}/{name}"
    require(row["relative_redist_path"] == expected, f"Unreviewed source location: {name}")
    path = Path(row["local_path"])
    require(path.is_absolute() and path.as_posix().lower().endswith("/" + expected.lower()), f"Unexpected reference path: {name}")
    require(tuple(row["file_version"]) >= MIN_VERSION and row["file_version"][0] == 14, f"Older reference version: {name}")
    require(row["signature_status"] == "Valid" and "microsoft" in row["signer_subject"].lower() and bool(row["signer_thumbprint"]), f"Unverified reference signature: {name}")
    data = path.read_bytes()
    require(len(data) == row["bytes"] and digest(data) == row["sha256"], f"Changed bytes since signature observation: {name}")
    return data


def parse_pe(data: bytes, pefile) -> dict:
    with pefile.PE(data=data, fast_load=True) as pe:
        require(pe.FILE_HEADER.Machine == 0x8664 and pe.OPTIONAL_HEADER.Magic == 0x20B, "Not PE32+ x64")
        require(bool(pe.FILE_HEADER.Characteristics & 0x2000), "Not a DLL")
        dirs = (0, 1, 2, 13)
        pe.parse_data_directories(directories=list(dirs))
        export = getattr(pe, "DIRECTORY_ENTRY_EXPORT", None)
        require(export is not None, "Missing export table")
        require(not any("export" in w.lower() for w in pe.get_warnings()), "Export table parser warning")
        exports = {}
        for sym in export.symbols:
            forwarder = sym.forwarder.decode("ascii") if sym.forwarder else None
            keys = [f"#{sym.ordinal}"]
            if sym.name is not None:
                keys.append(sym.name.decode("ascii"))
            for k in keys:
                require(k not in exports, "Duplicate export identity")
                exports[k] = forwarder
        def imports(attr: str, index: int) -> list[dict]:
            rows = []
            for entry in getattr(pe, attr, []):
                name = dll_name(entry.dll.decode("ascii"))
                symbols = sorted({s.name.decode("ascii") if s.name else f"#{s.ordinal}" for s in entry.imports})
                require(bool(symbols), "Empty import descriptor")
                rows.append({"name": name, "symbols": symbols})
            require(not pe.OPTIONAL_HEADER.DATA_DIRECTORY[index].VirtualAddress or bool(rows), "Unparsed import directory")
            return rows
        normal = imports("DIRECTORY_ENTRY_IMPORT", 1)
        delay = imports("DIRECTORY_ENTRY_DELAY_IMPORT", 13)
        version = pe.VS_FIXEDFILEINFO[0]
        v = [version.FileVersionMS >> 16, version.FileVersionMS & 65535, version.FileVersionLS >> 16, version.FileVersionLS & 65535]
        return {"machine": "x64", "file_version": v, "linker_version": [pe.OPTIONAL_HEADER.MajorLinkerVersion, pe.OPTIONAL_HEADER.MinorLinkerVersion], "exports": exports, "normal": normal, "delay": delay, "certificate_directory_present": bool(pe.OPTIONAL_HEADER.DATA_DIRECTORY[4].VirtualAddress), "warnings": pe.get_warnings()}


def resolve_symbol(name: str, symbol: str, providers: dict, system, seen: tuple = ()) -> dict:
    """Resolve selected candidate exports statically, never use system CRT fallback."""
    name = dll_name(name)
    pair = (name, symbol)
    require(pair not in seen and len(seen) < 20, "Cyclic/excessive export forwarding")
    if name in providers:
        exports = providers[name]["exports"]
        require(symbol in exports, f"Missing selected export: {name}!{symbol}")
        forwarder = exports[symbol]
        if not forwarder:
            return {"kind": "selected-redist-export", "module": name, "symbol": symbol}
        require("." in forwarder, "Invalid export forwarding")
        module, target = forwarder.rsplit(".", 1)
        module = module if module.lower().endswith(".dll") else module + ".dll"
        return {"kind": "selected-redist-forwarder", "module": name, "symbol": symbol, "forwarder": forwarder, "target": resolve_symbol(module, target, providers, system, (*seen, pair))}
    require(is_system_name(name), f"Unreviewed or unstaged runtime dependency: {name}")
    return system(name, symbol)


class SystemResolver:
    """Current-host SYSTEM32 lookup of reviewed system names, not candidate DLL loading."""
    def __init__(self):
        require(os.name == "nt" and ctypes.sizeof(ctypes.c_void_p) == 8, "Requires Windows x64 process")
        from ctypes import wintypes as w
        self.w = w
        self.k = ctypes.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
        self.k.LoadLibraryExW.argtypes = [w.LPCWSTR, w.HANDLE, w.DWORD]
        self.k.LoadLibraryExW.restype = w.HMODULE
        self.k.GetModuleFileNameW.argtypes = [w.HMODULE, w.LPWSTR, w.DWORD]
        self.k.GetModuleFileNameW.restype = w.DWORD
        self.k.GetSystemDirectoryW.argtypes = [w.LPWSTR, w.UINT]
        self.k.GetSystemDirectoryW.restype = w.UINT
        self.k.GetProcAddress.argtypes = [w.HMODULE, ctypes.c_void_p]
        self.k.GetProcAddress.restype = ctypes.c_void_p
        self.k.GetModuleHandleExW.argtypes = [w.DWORD, ctypes.c_void_p, ctypes.POINTER(w.HMODULE)]
        self.k.GetModuleHandleExW.restype = w.BOOL
        self.k.FreeLibrary.argtypes = [w.HMODULE]
        self.k.FreeLibrary.restype = w.BOOL
        buf = ctypes.create_unicode_buffer(32768)
        n = self.k.GetSystemDirectoryW(buf, len(buf))
        require(0 < n < len(buf), "Cannot determine System32")
        self.system_dir = Path(buf.value).resolve()
        self.modules = {}
        self.cache = {}

    def module_name(self, handle) -> str:
        buf = ctypes.create_unicode_buffer(32768)
        n = self.k.GetModuleFileNameW(handle, buf, len(buf))
        require(0 < n < len(buf), "Cannot verify system module path")
        p = Path(buf.value).resolve()
        require(os.path.normcase(str(p.parent)) == os.path.normcase(str(self.system_dir)), "Loaded system dependency outside System32")
        return p.name.lower()

    def __call__(self, name: str, symbol: str) -> dict:
        require(is_system_name(dll_name(name)), "Unreviewed system module")
        pair = (name, symbol)
        if pair in self.cache:
            return self.cache[pair]
        if name not in self.modules:
            handle = self.k.LoadLibraryExW(name, None, 0x800)
            if not handle:
                raise ValueError(f"System32 load failed for {name}: {ctypes.get_last_error()}")
            try:
                module = self.module_name(handle)
            except BaseException:
                self.k.FreeLibrary(handle)
                raise
            self.modules[name] = (handle, module)
        handle, module = self.modules[name]
        if symbol.startswith("#"):
            ordinal = int(symbol[1:]); require(0 < ordinal < 65536, "Invalid import ordinal")
            address = self.k.GetProcAddress(handle, ctypes.c_void_p(ordinal))
        else:
            c = ctypes.c_char_p(symbol.encode("ascii"))
            address = self.k.GetProcAddress(handle, ctypes.cast(c, ctypes.c_void_p))
        require(bool(address), f"System export not found: {name}!{symbol}")
        owner = self.w.HMODULE()
        require(bool(self.k.GetModuleHandleExW(0x4 | 0x2, address, ctypes.byref(owner))), "Cannot verify export address owner")
        final_module = self.module_name(owner)
        row = {"kind": "current-host-system32", "contract": name, "symbol": symbol, "loaded_module": module, "export_owner": final_module}
        self.cache[pair] = row
        return row

    def close(self):
        for h, _ in reversed(list(self.modules.values())):
            self.k.FreeLibrary(h)
        self.modules.clear()


def run(requirement: Path, selection: Path, wheel: Path, output: Path) -> None:
    req = read_requirements(requirement)
    require(digest(wheel.read_bytes()) == PE_WHEEL_SHA, "Unreviewed pefile wheel")
    sys.path.insert(0, str(wheel.resolve()))
    import pefile
    selected = json.loads(selection.read_text(encoding="utf-8-sig"))
    records = selected["records"]
    require(len(records) == len(FAMILIES) and {r["name"] for r in records} == set(FAMILIES), "Unexpected REDIST closure input")
    directory = selected["redist_directory"]
    dversion = tuple(map(int, directory.split(".")))
    require(len(dversion) in (3, 4) and (dversion + (0,) * (4-len(dversion))) >= MIN_VERSION, "REDIST directory floor mismatch")
    providers = {}
    identities = []
    for row in records:
        data = validate_record(row, directory)
        parsed = parse_pe(data, pefile)
        require(parsed["file_version"] == row["file_version"], "File version mismatch")
        require(parsed["certificate_directory_present"], "Expected PE certificate directory missing")
        providers[row["name"]] = parsed
        clean = {k:v for k,v in row.items() if k != "local_path"}
        clean["prior_r149_sha256"] = req["r149_reference_sha256"].get(row["name"])
        clean["matches_r149"] = clean["prior_r149_sha256"] == row["sha256"] if clean["prior_r149_sha256"] else None
        identities.append(clean)
    # Selected files are inspected only, not loaded. All their actual import dependencies and
    # required export forwarders are validated against the selected set or current host OS.
    system = SystemResolver()
    failures = []
    checks = {}
    def check(category, consumer, name, symbol):
        try:
            result = resolve_symbol(name, symbol, providers, system)
            checks.setdefault(category, []).append({"consumer": consumer, "name": name, "symbol": symbol, "resolution": result})
        except (ValueError, OSError) as exc:
            failures.append({"category": category, "consumer": consumer, "name": name, "symbol": symbol, "error": str(exc)})
    try:
        for name, symbols in sorted(merged_requirements(req).items()):
            for symbol in sorted(symbols): check("r160-consumer-exports", "r160 exact subset union", name, symbol)
        for consumer, pe in providers.items():
            for kind in ("normal", "delay"):
                for row in pe[kind]:
                    for symbol in row["symbols"]: check("selected-redist-"+kind, consumer, row["name"], symbol)
        for name, symbols in sorted(req["os_imports"].items()):
            for symbol in symbols: check("r160-os-subset", "r160 exact subset", name, symbol)
    finally:
        system.close()
    for row in records:
        validate_record(row, directory)
    report = {
        "scope": "Read-only VC145 reference and current hosted Windows resolution, not a loaded candidate, complete frozen graph, license entitlement, minimum OS or distribution approval.",
        "requirements_sha256": REQ_SHA,
        "requirements_basis": req["basis"],
        "runner": {k: v for k,v in selected.items() if k != "records"},
        "reference_identities": identities,
        "reference_pe": providers,
        "checks": checks,
        "failures": failures,
        "counts": {k: len(v) for k,v in checks.items()},
        "unchanged_after_inspection": True,
        "passed": not failures,
    }
    output.write_text(json.dumps(report, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    print(json.dumps({"counts": report["counts"], "failure_count": len(failures), "versions": {r["name"]: r["file_version"] for r in identities}}, sort_keys=True))
    require(not failures, "Reference or host resolution gate failed; inspect text report")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("requirements", type=Path)
    parser.add_argument("selection", type=Path)
    parser.add_argument("wheel", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.requirements, args.selection, args.wheel, args.output)


if __name__ == "__main__":
    main()
