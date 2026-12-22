"""Current-host OS-provider availability for pinned PortAudio dynamic lookup leads.

No PortAudio DLL/app load and no invocation of any target export: only
allowlisted System32 module loading/handle lookup, GetProcAddress and owner
identity observation. Not actual app, backend or minimum-OS verification.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import struct
import sys


SCHEMA = "tt-r174-portaudio-dynamic-roster-v1"
REPORT_SCHEMA = "tt-r174-portaudio-dynamic-probe-v1"
ROSTER_PIN = (16185, "1443e4a34dd524e55fd4ba5547ed5e565006a06e321a21a6da6d3f30e6a2e89f")
HOST_VERSION = [10, 0, 26100]

# This exact reviewed scope is independent of the file supplied by the caller.
AVRT = frozenset(("AvRtCreateThreadOrderingGroup", "AvRtDeleteThreadOrderingGroup",
                  "AvRtWaitOnThreadOrderingGroup", "AvSetMmThreadCharacteristicsA",
                  "AvRevertMmThreadCharacteristics", "AvSetMmThreadPriority"))
DSOUND = frozenset(("DllGetClassObject", "DirectSoundCreate", "DirectSoundEnumerateW",
                    "DirectSoundEnumerateA", "DirectSoundCaptureCreate",
                    "DirectSoundCaptureEnumerateW", "DirectSoundCaptureEnumerateA",
                    "DirectSoundFullDuplexCreate"))
BACKEND_REQUIRED = frozenset(("avrt.dll", x) for x in AVRT) | {("ksuser.dll", "KsCreatePin")}
FALLBACK = frozenset(("dsound.dll", x) for x in DSOUND - {"DirectSoundFullDuplexCreate"})
CONDITIONAL = frozenset({("dsound.dll", "DirectSoundFullDuplexCreate")})
ANCILLARY_NEW = frozenset({("kernel32.dll", "IsWow64Process"), ("ntdll.dll", "RtlGetVersion")})
ANCILLARY_OLD = frozenset({("kernel32.dll", "VerSetConditionMask"),
                           ("kernel32.dll", "VerifyVersionInfoA"), ("kernel32.dll", "GetVersion")})
DYNAMIC_LOAD_NAMES = frozenset({"avrt.dll", "dsound.dll", "ksuser.dll"})
EXISTING_MODULE_NAMES = frozenset({"kernel32.dll", "ntdll.dll"})
TARGETS = BACKEND_REQUIRED | FALLBACK | CONDITIONAL | ANCILLARY_NEW
REGULAR_DLLS = DYNAMIC_LOAD_NAMES | EXISTING_MODULE_NAMES
MAX_PROVIDER_BYTES = 192 * 1024 * 1024
LOAD_LIBRARY_SEARCH_SYSTEM32 = 0x00000800


class SafetyError(ValueError):
    pass


class LookupUnavailable(Exception):
    """GetProcAddress/LoadLibraryExW returned no handle or address."""

    def __init__(self, stage: str, winerror: int):
        super().__init__(stage)
        self.stage, self.winerror = stage, winerror


def require(condition, reason):
    if not condition:
        raise SafetyError(reason)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def encode(value) -> bytes:
    return (json.dumps(value, sort_keys=True, ensure_ascii=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def duplicate_free_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON object key")
        result[key] = value
    return result


def read_roster(raw: bytes) -> dict:
    require(type(raw) is bytes and (len(raw), sha(raw)) == ROSTER_PIN,
            "Pinned PortAudio lookup roster bytes differ")
    roster = json.loads(raw, object_pairs_hook=duplicate_free_object,
                        parse_constant=lambda value: (_ for _ in ()).throw(SafetyError("Nonfinite JSON value")))
    require(encode(roster) == raw, "Roster must be canonical")
    validate_roster(roster)
    return roster


def validate_roster(roster: dict) -> None:
    require(type(roster) is dict and roster.get("schema") == SCHEMA, "Unexpected roster schema")
    require(roster["counts"] == {"distinct_dlls": 3, "unique_symbol_pairs": 15, "lookup_sites": 18,
                                 "backend_prerequisite_pairs": 7, "fallback_capable_pairs": 7,
                                 "conditional_fallback_pairs": 1, "existing_module_ancillary_sites": 5,
                                 "existing_module_previously_covered": 3, "existing_module_new_pairs": 2,
                                 "total_new_probe_pairs": 17}, "Unexpected roster counts")
    require([r["dll"] for r in roster["dlls"]] == sorted(DYNAMIC_LOAD_NAMES), "Unexpected dynamic DLL roster")
    dispositions = {"backend-prerequisite": BACKEND_REQUIRED,
                    "fallback-capable": FALLBACK, "conditional-fallback": CONDITIONAL}
    expected = BACKEND_REQUIRED | FALLBACK | CONDITIONAL
    observed = [(r["dll"], r["symbol"]) for r in roster["pairs"]]
    require(observed == sorted(expected), "Unexpected dynamic symbol roster")
    for row in roster["pairs"]:
        pair = (row["dll"], row["symbol"])
        require(row["disposition"] in dispositions and pair in dispositions[row["disposition"]],
                "Unexpected source disposition")
    version_helpers = roster["existing_module_version_helpers"]
    require([(r["dll"], r["symbol"]) for r in version_helpers] == sorted(ANCILLARY_NEW | ANCILLARY_OLD),
            "Unexpected existing-module helper roster")
    for row in version_helpers:
        pair = (row["dll"], row["symbol"])
        require(row["disposition"] == "ancillary-version-check-fallback"
                and row["probe_in_new_scope"] is (pair in ANCILLARY_NEW)
                and row["already_in_historical_r173_direct_pair_roster"] is (pair in ANCILLARY_OLD),
                "Existing-module helper disposition differs")


def probe_pairs(roster: dict):
    validate_roster(roster)
    for row in roster["pairs"]:
        yield row["dll"], row["symbol"], row["disposition"]
    for row in roster["existing_module_version_helpers"]:
        if row["probe_in_new_scope"]:
            yield row["dll"], row["symbol"], row["disposition"]


def require_host(platform_version, registry_version):
    require(list(platform_version) == HOST_VERSION and list(registry_version) == HOST_VERSION,
            "Current host does not match Windows build 10.0.26100")


def native_host_version():
    """Host gate without explicitly calling either target version helper."""
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion",
                        0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
        major = winreg.QueryValueEx(key, "CurrentMajorVersionNumber")[0]
        minor = winreg.QueryValueEx(key, "CurrentMinorVersionNumber")[0]
        build = winreg.QueryValueEx(key, "CurrentBuildNumber")[0]
        revision = winreg.QueryValueEx(key, "UBR")[0]
    require(type(major) is int and type(minor) is int and isinstance(build, str) and build.isdigit()
            and type(revision) is int and revision >= 0, "Invalid native host registry version values")
    registry = [major, minor, int(build)]
    reported = sys.getwindowsversion()
    require_host(reported.platform_version, registry)
    return {"registry_native_version": registry, "servicing_revision": revision,
            "python_reported_version": [reported.major, reported.minor, reported.build],
            "python_platform_version": list(reported.platform_version)}


def safe_basename(name: str) -> str:
    require(type(name) is str and name == name.casefold() and name.endswith(".dll")
            and name[:-4] and len(name) <= 128 and all(c.isascii() and (c.isalnum() or c in "_.-") for c in name)
            and ".." not in name, "Unsafe provider basename")
    return name


def native_pe_identity(path: Path) -> dict:
    """Passively hash an on-disk system PE; does not execute or reparse its contents."""
    size = path.stat().st_size
    require(64 <= size <= MAX_PROVIDER_BYTES, "System provider file outside size bound")
    with path.open("rb") as fp:
        dos = fp.read(64)
        require(dos[:2] == b"MZ" and len(dos) == 64, "Invalid native provider header")
        pe_offset = struct.unpack_from("<I", dos, 60)[0]
        require(64 <= pe_offset <= size - 26, "Native provider PE offset invalid")
        fp.seek(pe_offset)
        pe = fp.read(26)
        require(len(pe) == 26 and pe[:4] == b"PE\0\0" and struct.unpack_from("<H", pe, 4)[0] == 0x8664
                and struct.unpack_from("<H", pe, 24)[0] == 0x20B,
                "System provider is not AMD64 PE32+")
        fp.seek(0)
        digest = hashlib.sha256()
        total = 0
        while block := fp.read(1024 * 1024):
            total += len(block)
            require(total <= size, "System provider grew during observation")
            digest.update(block)
    require(total == size and path.stat().st_size == size, "System provider size changed")
    return {"bytes": size, "sha256": digest.hexdigest(), "machine": "AMD64"}


class WindowsResolver:
    def __init__(self):
        require(os.name == "nt" and sys.flags.isolated == 1 and struct.calcsize("P") == 8,
                "Use a fresh isolated 64-bit Windows Python -I process")
        from ctypes import wintypes as w
        self.w = w
        self.k = ctypes.WinDLL("kernel32.dll", winmode=LOAD_LIBRARY_SEARCH_SYSTEM32, use_last_error=True)
        for name, args, restype in (
                ("GetCurrentProcess", [], w.HANDLE),
                ("IsWow64Process2", [w.HANDLE, ctypes.POINTER(w.USHORT), ctypes.POINTER(w.USHORT)], w.BOOL),
                ("GetSystemDirectoryW", [w.LPWSTR, w.UINT], w.UINT),
                ("GetModuleFileNameW", [w.HMODULE, w.LPWSTR, w.DWORD], w.DWORD),
                ("GetModuleHandleW", [w.LPCWSTR], w.HMODULE),
                ("LoadLibraryExW", [w.LPCWSTR, w.HANDLE, w.DWORD], w.HMODULE),
                ("GetProcAddress", [w.HMODULE, ctypes.c_void_p], ctypes.c_void_p),
                ("GetModuleHandleExW", [w.DWORD, ctypes.c_void_p, ctypes.POINTER(w.HMODULE)], w.BOOL),
                ("FreeLibrary", [w.HMODULE], w.BOOL)):
            function = getattr(self.k, name)
            function.argtypes, function.restype = args, restype
        process, native = w.USHORT(), w.USHORT()
        require(bool(self.k.IsWow64Process2(self.k.GetCurrentProcess(), ctypes.byref(process), ctypes.byref(native)))
                and process.value == 0 and native.value == 0x8664, "Host is not native AMD64")
        buf = ctypes.create_unicode_buffer(32768)
        size = self.k.GetSystemDirectoryW(buf, len(buf))
        require(0 < size < len(buf), "Cannot identify System32")
        self.system_dir = Path(buf.value).resolve(strict=True)
        require(self.system_dir.is_dir() and self.system_dir.name.casefold() == "system32", "Unexpected System32 directory")
        self.modules = {}
        self.identities = {}

    def inspect_handle(self, handle):
        require(bool(handle), "Invalid module handle")
        buf = ctypes.create_unicode_buffer(32768)
        size = self.k.GetModuleFileNameW(handle, buf, len(buf))
        require(0 < size < len(buf), "Cannot identify loaded module path")
        path = Path(buf.value).resolve(strict=True)
        require(os.path.normcase(str(path.parent)) == os.path.normcase(str(self.system_dir)) and path.is_file(),
                "Actual module or export owner outside System32")
        basename = safe_basename(path.name.casefold())
        if basename not in self.identities:
            self.identities[basename] = {"module": basename, "path": f"System32/{basename}",
                                         **native_pe_identity(path)}
        return self.identities[basename]

    def get_provider(self, dll):
        require(dll in REGULAR_DLLS, "Attempted unreviewed provider")
        if dll in self.modules:
            return self.modules[dll]
        try:
            concrete = (self.system_dir / dll).resolve(strict=True)
        except FileNotFoundError:
            raise LookupUnavailable("provider-file-missing", 2) from None
        require(os.path.normcase(str(concrete.parent)) == os.path.normcase(str(self.system_dir))
                and concrete.name.casefold() == dll and concrete.is_file(), "Unexpected concrete provider path")
        existing = dll in EXISTING_MODULE_NAMES
        # The ancillary source lookups originally address an existing module;
        # use its already-loaded module handle and never load it anew.
        ctypes.set_last_error(0)
        if existing:
            handle = self.k.GetModuleHandleW(dll)
        else:
            handle = self.k.LoadLibraryExW(str(concrete), None, LOAD_LIBRARY_SEARCH_SYSTEM32)
        if not handle:
            raise LookupUnavailable("existing-module" if existing else "LoadLibraryExW", ctypes.get_last_error())
        try:
            actual = self.inspect_handle(handle)
            require(actual["module"] == dll, "Loaded provider basename differs")
        except BaseException:
            if not existing:
                self.k.FreeLibrary(handle)
            raise
        self.modules[dll] = (handle, actual, not existing)
        return self.modules[dll]

    def __call__(self, dll, symbol):
        require((dll, symbol) in TARGETS, "Attempted unreviewed symbol lookup")
        handle, loaded, _ = self.get_provider(dll)
        requested = ctypes.c_char_p(symbol.encode("ascii"))
        ctypes.set_last_error(0)
        address = self.k.GetProcAddress(handle, ctypes.cast(requested, ctypes.c_void_p))
        if not address:
            raise LookupUnavailable("GetProcAddress", ctypes.get_last_error())
        owner = self.w.HMODULE()
        require(bool(self.k.GetModuleHandleExW(0x00000004 | 0x00000002, address, ctypes.byref(owner))),
                "Cannot verify export owner")
        # No CFUNCTYPE/call through this address: only owner's OS path/identity.
        return {"loaded_module": loaded, "export_owner": self.inspect_handle(owner),
                "lookup_method": "existing-module-handle" if dll in EXISTING_MODULE_NAMES else "absolute-System32-load"}

    def close(self):
        for handle, _, owned in reversed(list(self.modules.values())):
            if owned:
                self.k.FreeLibrary(handle)
        self.modules.clear()


def safe_result_identity(identity):
    require(type(identity) is dict and set(identity) == {"module", "path", "bytes", "machine", "sha256"},
            "Resolver returned invalid identity fields")
    name = safe_basename(identity["module"])
    require(identity["path"] == f"System32/{name}" and identity["machine"] == "AMD64"
            and type(identity["bytes"]) is int and 64 <= identity["bytes"] <= MAX_PROVIDER_BYTES
            and type(identity["sha256"]) is str and len(identity["sha256"]) == 64
            and all(c in "0123456789abcdef" for c in identity["sha256"]), "Resolver returned unsafe identity")
    return identity


def evaluate(roster: dict, resolver) -> dict:
    rows = []
    identities = {}
    for dll, symbol, disposition in probe_pairs(roster):
        row = {"dll": dll, "symbol": symbol, "disposition": disposition}
        try:
            outcome = resolver(dll, symbol)
            require(type(outcome) is dict and set(outcome) == {"loaded_module", "export_owner", "lookup_method"},
                    "Unexpected resolver result")
            loaded = safe_result_identity(outcome["loaded_module"])
            owner = safe_result_identity(outcome["export_owner"])
            require(loaded["module"] == dll, "Loaded provider basename differs")
            expected_method = "existing-module-handle" if dll in EXISTING_MODULE_NAMES else "absolute-System32-load"
            require(outcome["lookup_method"] == expected_method, "Resolver used unexpected lookup method")
            for identity in (loaded, owner):
                require(identity["module"] not in identities or identities[identity["module"]] == identity,
                        "Same provider basename has conflicting identities")
                identities[identity["module"]] = identity
            row.update(status="resolved", loaded_module=loaded["module"], export_owner=owner["module"],
                       lookup_method=outcome["lookup_method"])
        except LookupUnavailable as exc:
            require(exc.stage in {"provider-file-missing", "existing-module", "LoadLibraryExW", "GetProcAddress"}
                    and type(exc.winerror) is int and 0 <= exc.winerror <= 0xFFFFFFFF, "Invalid lookup failure observation")
            row.update(status="not-resolved", stage=exc.stage, winerror=exc.winerror)
        except (ValueError, OSError) as exc:
            # Never include arbitrary error text (possible path) in the artifact.
            row.update(status="integrity-error", exception=type(exc).__name__)
        rows.append(row)
    require(len(rows) == 17 and {(r["dll"], r["symbol"]) for r in rows} == TARGETS,
            "Diagnostic result scope differs")
    groups = {}
    for disposition in ("backend-prerequisite", "fallback-capable", "conditional-fallback", "ancillary-version-check-fallback"):
        selected = [r for r in rows if r["disposition"] == disposition]
        groups[disposition] = {"attempted": len(selected),
                               "resolved": sum(r["status"] == "resolved" for r in selected),
                               "not_resolved": sum(r["status"] == "not-resolved" for r in selected),
                               "integrity_errors": sum(r["status"] == "integrity-error" for r in selected)}
    integrity = not any(r["status"] == "integrity-error" for r in rows)
    backend = groups["backend-prerequisite"]["resolved"] == 7
    return {"results": rows, "groups": groups, "provider_files": sorted(identities.values(), key=lambda r: r["module"]),
            "pairs_attempted": len(rows), "pairs_resolved": sum(r["status"] == "resolved" for r in rows),
            "all_named_pairs_resolved": all(r["status"] == "resolved" for r in rows),
            "probe_integrity_pass": integrity, "all_backend_prerequisite_leads_resolved": backend,
            "diagnostic_gate_pass": integrity and backend,
            "earlier_direct_pairs_not_reprobed": [{"dll": a, "symbol": b} for a,b in sorted(ANCILLARY_OLD)],
            "actual_portaudio_loaded": False, "actual_app_dynamic_path_validated": False,
            "target_exports_invoked": False, "audio_device_or_microphone_accessed": False,
            "app_global_requirement_established": False, "dynamic_or_transitive_closure_validated": False,
            "minimum_windows_validated": False, "final_candidate_validated": False, "installed_acceptance": False}


def run_windows(raw):
    require(os.name == "nt" and sys.flags.isolated == 1, "Use a fresh Windows Python -I process")
    roster = read_roster(raw)
    host = native_host_version()
    resolver = WindowsResolver()
    try:
        result = evaluate(roster, resolver)
    finally:
        resolver.close()
    return dict(result, schema=REPORT_SCHEMA, roster_sha256=ROSTER_PIN[1], host=host, native_amd64_verified=True,
                python_version=list(sys.version_info[:3]), python_isolated=True,
                source_inputs=roster["inputs"],
                scope="OS-only current-host direct resolution of 15 PortAudio dynamic-load symbol leads and two ancillary existing-module helpers. No actual PortAudio execution.",
                note="Backend-prerequisite refers only to the scoped source host API setup path; missing optional/fallback leads do not prove app failure or fallback success.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roster", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    require(os.name == "nt" and sys.flags.isolated == 1, "Use a fresh Windows Python -I process")
    require(not args.report.exists() and not args.report.is_symlink(), "Report must be a new file")
    require(args.roster.stat().st_size == ROSTER_PIN[0], "Roster size differs")
    result = run_windows(args.roster.read_bytes())
    with args.report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")
    print(f"PortAudio leads: {result['pairs_resolved']}/17 direct OS lookups; "
          f"backend-prerequisite {result['groups']['backend-prerequisite']['resolved']}/7; "
          "not actual backend or minimum-OS validation.")
    return 0 if result["diagnostic_gate_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
