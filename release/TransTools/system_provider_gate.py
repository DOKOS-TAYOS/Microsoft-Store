"""Read-only external-import scope gate for a selected clean Windows host.

Does not load the app or any packaged DLL. System32-only resolution is not
actual application activation, minimum-Windows or installed acceptance.
"""
from __future__ import annotations

from collections import defaultdict
import ctypes
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
from typing import Any, Callable

from final_file_ledger import SHA256, ledger_digest, read_ledger, read_pinned_json, relative_path, verify_tree
from review_candidate import verify_native_inventory
from sbom_aliases import native_paths_from_inventory

SCHEMA = "tt-system-provider-review-v1"
DLL = re.compile(r"[a-z0-9_][a-z0-9_.-]*\.dll\Z")
TBB_CONSUMER = "_internal/numba/np/ufunc/tbbpool.cp312-win_amd64.pyd"
TBB_SYMBOLS_SHA = "ac69ef5c7315830a0ee9cdc83e47238250aa329ada6bd68884e50d631a0cc668"
# Exact r168 candidate external System32-name scope; new names need review.
SYSTEM_NAMES = frozenset('''advapi32.dll api-ms-win-core-path-l1-1-0.dll api-ms-win-core-synch-l1-2-0.dll
api-ms-win-crt-conio-l1-1-0.dll api-ms-win-crt-convert-l1-1-0.dll api-ms-win-crt-environment-l1-1-0.dll
api-ms-win-crt-filesystem-l1-1-0.dll api-ms-win-crt-heap-l1-1-0.dll api-ms-win-crt-locale-l1-1-0.dll
api-ms-win-crt-math-l1-1-0.dll api-ms-win-crt-private-l1-1-0.dll api-ms-win-crt-process-l1-1-0.dll
api-ms-win-crt-runtime-l1-1-0.dll api-ms-win-crt-stdio-l1-1-0.dll api-ms-win-crt-string-l1-1-0.dll
api-ms-win-crt-time-l1-1-0.dll api-ms-win-crt-utility-l1-1-0.dll bcrypt.dll bcryptprimitives.dll
comdlg32.dll crypt32.dll gdi32.dll imm32.dll iphlpapi.dll kernel32.dll msvcrt.dll netapi32.dll ntdll.dll
ole32.dll oleaut32.dll propsys.dll psapi.dll rpcrt4.dll setupapi.dll shell32.dll user32.dll userenv.dll
version.dll winmm.dll ws2_32.dll'''.split())
MAX_IMPORT_DESCRIPTORS = 100000
MAX_IMPORT_SYMBOLS = 1000000


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def dll_name(value: Any) -> str:
    require(type(value) is str and DLL.fullmatch(value) is not None and ".." not in value,
            "Invalid imported DLL name")
    return value


def symbol_name(value: Any) -> str:
    require(type(value) is str and 0 < len(value) <= 4096 and value.isascii()
            and all(32 < ord(c) < 127 for c in value), "Invalid import symbol")
    if value.startswith("#"):
        require(re.fullmatch(r"#[1-9][0-9]{0,4}", value) is not None and int(value[1:]) < 65536,
                "Invalid import ordinal")
    return value


def derive_requirements(ledger_raw: bytes, ledger_sha: str,
                        inventory_raw: bytes, inventory_sha: str,
                        graph_raw: bytes, graph_sha: str) -> dict:
    """Bind every graph PE identity to the independently pinned full inventory."""
    rows = read_ledger(ledger_raw, ledger_sha)
    native = native_paths_from_inventory(inventory_raw, inventory_sha, rows)
    by_path = {r["path"]:r for r in rows}
    graph = read_pinned_json(graph_raw, graph_sha, label="Actual app import graph")
    require(type(graph) is list and len(graph) == len(native), "Graph PE count differs")
    seen = set()
    basenames = defaultdict(list)
    for path in native:
        basenames[PurePosixPath(path).name.casefold()].append(path)
    imports: dict[tuple[str,str], dict[str,set[str]]] = defaultdict(lambda: {"normal":set(), "delay":set()})
    descriptors = total_symbols = 0
    for row in graph:
        require(type(row) is dict and set(row) == {"path","bytes","sha256","machine","imports",
              "linker_version","certificate_directory_present","bound_directory_present","warnings"},
              "Invalid graph row schema")
        path = relative_path(row["path"])
        identity = {k:row[k] for k in ("path","bytes","sha256")}
        require(path in native and path not in seen and row["machine"] == "x64"
                and type(row["bytes"]) is int and identity == by_path[path], "Graph PE identity differs")
        seen.add(path)
        require(type(row["linker_version"]) is list and len(row["linker_version"]) == 2
                and all(type(v) is int and 0 <= v <= 255 for v in row["linker_version"])
                and type(row["certificate_directory_present"]) is bool
                and type(row["bound_directory_present"]) is bool, "Invalid PE graph metadata")
        warnings = row["warnings"]
        require(type(warnings) is list and all(type(x) is str and "import" not in x.casefold() for x in warnings),
                f"Import parse warning in {path}")
        require(type(row["imports"]) is list, "Invalid imports")
        for entry in row["imports"]:
            descriptors += 1
            require(descriptors <= MAX_IMPORT_DESCRIPTORS, "Too many import descriptors")
            require(type(entry) is dict and set(entry) == {"type","name","symbols"}
                    and entry["type"] in ("normal","delay") and type(entry["symbols"]) is list
                    and len(entry["symbols"]) > 0, "Invalid import descriptor")
            name = dll_name(entry["name"])
            symbols = [symbol_name(s) for s in entry["symbols"]]
            total_symbols += len(symbols)
            require(total_symbols <= MAX_IMPORT_SYMBOLS and len(symbols) == len(set(symbols)),
                    "Too many or duplicate imported symbols")
            for symbol in symbols:
                imports[(name,symbol)][entry["type"]].add(path)
    require(seen == set(native), "Graph PE path roster differs")
    external, packaged = [], []
    for (name,symbol), consumers in sorted(imports.items()):
        row = {"dll":name,"symbol":symbol,"normal_consumers":sorted(consumers["normal"]),
               "delay_consumers":sorted(consumers["delay"])}
        if name in basenames:
            packaged.append(dict(row,packaged_basename_paths=sorted(basenames[name])))
        else:
            external.append(row)
    return {"scope":"Observed graph, not loader resolution", "ledger_sha256":ledger_sha,
            "inventory_sha256":inventory_sha,"graph_sha256":graph_sha,
            "external_pairs":external,"packaged_basename_pairs":packaged}


def encode_policy(value: Any) -> bytes:
    require(type(value) is dict and set(value) == {"schema","ledger_sha256","inventory_sha256",
            "graph_sha256","target_host_version","entries"} and value["schema"] == SCHEMA,
            "Invalid system provider policy")
    for k in ("ledger_sha256","inventory_sha256","graph_sha256"):
        require(type(value[k]) is str and SHA256.fullmatch(value[k]) is not None, "Invalid policy pin")
    v = value["target_host_version"]
    require(type(v) is list and len(v) == 3 and all(type(n) is int and 0<=n<=65535 for n in v)
            and v[0] == 10 and v[1] == 0 and v[2] >= 19041, "Explicit reviewed Windows host build required")
    entries = value["entries"]
    require(type(entries) is list and 0<len(entries)<=100, "Invalid provider policy roster")
    clean, seen = [], set()
    for r in entries:
        require(type(r) is dict and set(r)=={"dll","disposition","review_ref"}, "Invalid provider policy row")
        name = dll_name(r["dll"])
        require(name not in seen, "Duplicate provider policy DLL")
        seen.add(name)
        role = r["disposition"]
        correct = (name in SYSTEM_NAMES and role=="probe-system32") or (
            name=="comctl32.dll" and role=="activation-context-pending") or (
            name=="tbb12.dll" and role=="optional-feature-pending")
        require(correct, "Unreviewed provider name/disposition")
        ref = r["review_ref"]
        require(type(ref) is str and 0<len(ref)<=2048 and ref==ref.strip()
                and all(c.isprintable() for c in ref) and not re.search(r"\b(TODO|TBD|UNREVIEWED|PLACEHOLDER)\b", ref,re.I),
                "Missing explicit provider decision reference")
        clean.append(dict(r))
    canonical = dict(value,entries=sorted(clean,key=lambda r:r["dll"]))
    return (json.dumps(canonical, ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode("utf-8")


def bind_policy(requirements: dict, policy_raw: bytes, policy_sha: str) -> dict:
    policy = read_pinned_json(policy_raw,policy_sha,label="System provider policy")
    require(encode_policy(policy)==policy_raw,"Provider policy is not canonical")
    require(all(policy[k]==requirements[k] for k in ("ledger_sha256","inventory_sha256","graph_sha256")),
            "Policy bound to another candidate graph")
    roles = {r["dll"]:r["disposition"] for r in policy["entries"]}
    external = requirements["external_pairs"]
    require(set(roles)=={r["dll"] for r in external},"Policy roster differs from actual external DLL names")
    tbb = [r for r in external if r["dll"]=="tbb12.dll"]
    if tbb:
        symbols_sha = ledger_digest(("\n".join(sorted(r["symbol"] for r in tbb))+"\n").encode("ascii"))
        require(len(tbb)==21 and symbols_sha==TBB_SYMBOLS_SHA
                and all(r["normal_consumers"]==[TBB_CONSUMER] and not r["delay_consumers"] for r in tbb),
                "Optional TBB scope differs; re-review")
    for row in external:
        if roles[row["dll"]]=="probe-system32":
            require(not row["symbol"].startswith("#"),"System32 ordinal requires separate explicit review")
    return {"host_version":policy["target_host_version"],"policy_sha256":policy_sha,
            "system32_pairs":[r for r in external if roles[r["dll"]]=="probe-system32"],
            "activation_context_pending":[r for r in external if roles[r["dll"]]=="activation-context-pending"],
            "optional_feature_pending":[r for r in external if roles[r["dll"]]=="optional-feature-pending"],
            "packaged_basename_pairs":requirements["packaged_basename_pairs"]}


def evaluate_checks(bound: dict, resolver: Callable[[str,str],dict]) -> dict:
    """Evaluate exact system32 pairs with supplied resolver; no host claim here."""
    passed, failed = [], []
    for row in bound["system32_pairs"]:
        try:
            result = resolver(row["dll"],row["symbol"])
            require(type(result) is dict and set(result)=={"loaded_module","export_owner"}, "Invalid resolver result")
            passed.append(dict(row,loaded_module=dll_name(result["loaded_module"]),export_owner=dll_name(result["export_owner"])))
        except (ValueError,OSError) as exc:
            failed.append(dict(row,error=str(exc)))
    return {"scope":"Caller-supplied resolver results only; no host claim", "system32_pairs_checked":len(passed)+len(failed),"resolved":passed,"failures":failed,
            "activation_context_pending":bound["activation_context_pending"],
            "optional_feature_pending":bound["optional_feature_pending"],
            "packaged_basename_pairs_count":len(bound["packaged_basename_pairs"]),
            "all_system32_pairs_resolved":not failed,
            "external_scope_complete":not failed and not bound["activation_context_pending"] and not bound["optional_feature_pending"],
            "minimum_windows_validated":False,"installed_acceptance":False,"dynamic_loads_validated":False}


class System32Resolver:
    """Restricted actual Windows native-x64 System32 loader/export-owner probe."""
    def __init__(self, names: set[str]):
        require(os.name=="nt" and ctypes.sizeof(ctypes.c_void_p)==8,"Requires native Windows x64 process")
        require(type(names) is set and names and names<=SYSTEM_NAMES,"Unreviewed System32 name scope")
        from ctypes import wintypes as w
        self.w = w
        self.names = names
        self.k = ctypes.WinDLL("kernel32.dll",winmode=0x800,use_last_error=True)
        self.k.GetCurrentProcess.argtypes=[]; self.k.GetCurrentProcess.restype=w.HANDLE
        # Native AMD64 required; no x64-emulation/ARM64 inference.
        self.k.IsWow64Process2.argtypes=[w.HANDLE,ctypes.POINTER(w.USHORT),ctypes.POINTER(w.USHORT)];self.k.IsWow64Process2.restype=w.BOOL
        process,native=w.USHORT(),w.USHORT()
        require(bool(self.k.IsWow64Process2(self.k.GetCurrentProcess(),ctypes.byref(process),ctypes.byref(native)))
                and process.value==0 and native.value==0x8664,"Host is not native AMD64")
        self.k.LoadLibraryExW.argtypes=[w.LPCWSTR,w.HANDLE,w.DWORD];self.k.LoadLibraryExW.restype=w.HMODULE
        self.k.GetModuleFileNameW.argtypes=[w.HMODULE,w.LPWSTR,w.DWORD];self.k.GetModuleFileNameW.restype=w.DWORD
        self.k.GetSystemDirectoryW.argtypes=[w.LPWSTR,w.UINT];self.k.GetSystemDirectoryW.restype=w.UINT
        self.k.GetProcAddress.argtypes=[w.HMODULE,ctypes.c_void_p];self.k.GetProcAddress.restype=ctypes.c_void_p
        self.k.GetModuleHandleExW.argtypes=[w.DWORD,ctypes.c_void_p,ctypes.POINTER(w.HMODULE)];self.k.GetModuleHandleExW.restype=w.BOOL
        self.k.FreeLibrary.argtypes=[w.HMODULE];self.k.FreeLibrary.restype=w.BOOL
        buf=ctypes.create_unicode_buffer(32768);n=self.k.GetSystemDirectoryW(buf,len(buf))
        require(0<n<len(buf),"Cannot establish System32 directory")
        self.system_dir=Path(buf.value).resolve();self.modules={}

    def module_name(self,handle) -> str:
        buf=ctypes.create_unicode_buffer(32768);n=self.k.GetModuleFileNameW(handle,buf,len(buf))
        require(0<n<len(buf),"Cannot verify system module path")
        path=Path(buf.value).resolve()
        require(os.path.normcase(str(path.parent))==os.path.normcase(str(self.system_dir)),"Module/forwarder owner outside System32")
        return dll_name(path.name.casefold())

    def __call__(self,name:str,symbol:str) -> dict:
        require(dll_name(name) in self.names and not symbol_name(symbol).startswith("#"),"Unreviewed System32 import")
        if name not in self.modules:
            # API-set names are virtual contracts, not concrete filesystem
            # paths. Ordinary reviewed DLLs use a checked absolute System32
            # path as well as the restricted dependency search flag.
            if name.startswith("api-ms-win-"):
                request=name
            else:
                concrete=(self.system_dir/name).resolve(strict=True)
                require(os.path.normcase(str(concrete.parent))==os.path.normcase(str(self.system_dir))
                        and concrete.name.casefold()==name and concrete.is_file(),"System32 path differs")
                request=str(concrete)
            handle=self.k.LoadLibraryExW(request,None,0x800)
            require(bool(handle),f"System32 load failed for {name}: {ctypes.get_last_error()}")
            try:
                module=self.module_name(handle)
                if not name.startswith("api-ms-win-"):
                    require(module==name,"Non-contract loaded module name differs")
            except BaseException:
                self.k.FreeLibrary(handle);raise
            self.modules[name]=(handle,module)
        handle,module=self.modules[name]
        ref=ctypes.c_char_p(symbol.encode("ascii"));address=self.k.GetProcAddress(handle,ctypes.cast(ref,ctypes.c_void_p))
        require(bool(address),f"Missing System32 export: {name}!{symbol}")
        owner=self.w.HMODULE()
        require(bool(self.k.GetModuleHandleExW(0x4|0x2,address,ctypes.byref(owner))),"Export owner unavailable")
        return {"loaded_module":module,"export_owner":self.module_name(owner)}

    def close(self) -> None:
        for handle,_ in reversed(list(self.modules.values())):
            self.k.FreeLibrary(handle)
        self.modules.clear()


def windows_host_version() -> tuple[list[int],int|None]:
    """Native OS version, not kernel32 file-version or app-manifest inference."""
    from ctypes import wintypes as w
    class OSVERSIONINFOW(ctypes.Structure):
        _fields_=[("dwOSVersionInfoSize",w.DWORD),("dwMajorVersion",w.DWORD),
                  ("dwMinorVersion",w.DWORD),("dwBuildNumber",w.DWORD),
                  ("dwPlatformId",w.DWORD),("szCSDVersion",w.WCHAR*128)]
    info=OSVERSIONINFOW();info.dwOSVersionInfoSize=ctypes.sizeof(info)
    ntdll=ctypes.WinDLL("ntdll.dll",winmode=0x800,use_last_error=True)
    ntdll.RtlGetVersion.argtypes=[ctypes.POINTER(OSVERSIONINFOW)]
    ntdll.RtlGetVersion.restype=w.LONG
    require(ntdll.RtlGetVersion(ctypes.byref(info))==0,"Unable to obtain native OS version")
    # Record servicing revision if present; never infer or require a patch
    # level from the manifest or kernel32 file version.
    import winreg
    revision=None
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                          r"SOFTWARE\Microsoft\Windows NT\CurrentVersion",0,
                          winreg.KEY_READ|winreg.KEY_WOW64_64KEY) as key:
            val,kind=winreg.QueryValueEx(key,"UBR")
            if kind==winreg.REG_DWORD and type(val) is int and val>=0:revision=val
    except OSError:
        pass
    return [info.dwMajorVersion,info.dwMinorVersion,info.dwBuildNumber],revision


def run_windows_probe(*, frozen: Path, ledger_raw: bytes, ledger_sha: str, inventory_raw: bytes, inventory_sha: str,
                      graph_raw: bytes, graph_sha: str, policy_raw: bytes, policy_sha: str) -> dict:
    """Run only on separately authorized clean Windows host at exact selected build."""
    req=derive_requirements(ledger_raw,ledger_sha,inventory_raw,inventory_sha,graph_raw,graph_sha)
    bound=bind_policy(req,policy_raw,policy_sha)
    require(os.name=="nt","Windows probe unavailable on this host")
    require(sys.flags.isolated==1,"Use a dedicated fresh trusted Python -I process")
    frozen=Path(frozen)
    candidate_root=frozen.resolve(strict=True)
    cwd=Path.cwd().resolve()
    require(not cwd.is_relative_to(candidate_root) and not candidate_root.is_relative_to(cwd),
            "Use an unrelated working directory, not the candidate tree or its parent")
    for value in sys.path:
        require(bool(value),"Unexpected current-directory Python import path")
        import_path=Path(value).resolve()
        require(not import_path.is_relative_to(candidate_root) and not candidate_root.is_relative_to(import_path),
                "Python import path overlaps app candidate")
    host,revision=windows_host_version()
    require(host==bound["host_version"],"Host does not match reviewed Windows build")
    # The same exact selected frozen tree must be present at this host; never
    # load from it. Retain text-only evidence, and keep app activation separate.
    verify_tree(frozen,ledger_raw,ledger_sha)
    verify_native_inventory(frozen,read_ledger(ledger_raw,ledger_sha),inventory_raw,inventory_sha)
    v=sys.getwindowsversion()
    resolver=System32Resolver({r["dll"] for r in bound["system32_pairs"]})
    try:
        result=evaluate_checks(bound,resolver)
    finally:
        resolver.close()
    return dict(result,scope="Actual native AMD64 direct System32 module/export-owner resolution only; no app or installed activation; not transitive-load proof",host_version=host,host_servicing_revision=revision,actual_frozen_tree_verified=True,
                python_reported_version=[v.major,v.minor,v.build],python_platform_version=list(v.platform_version),policy_sha256=policy_sha,
                ledger_sha256=ledger_sha,inventory_sha256=inventory_sha,graph_sha256=graph_sha)
