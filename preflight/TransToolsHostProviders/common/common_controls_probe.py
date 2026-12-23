"""Bounded r174 Common Controls provider observation on the hosted Windows x64 OS.

The historical graph is text only. Default observes Python's own startup
activation context (which may already select v6); v6 creates and verifies
a separately pinned synthetic activation context. Neither represents the
actual TransTools embedded manifest or installed application. No function
returned by GetProcAddress is called.
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys
import zipfile

DLL = "comctl32.dll"
REQUIRED = ("#380", "#410", "#412", "#413", "InitCommonControlsEx")
SCOPE_SHA = "70243108246fc8b7618a0b221b2c7126e19de597a0e9c186cdc1ed370b973ac3"
MANIFEST_SHA = "330cb9abc33fb093a4517fa815b0e4881f614fa38741c71dc3dbeea3775f6f68"
MAX_PE = 64 * 1024 * 1024
SXS_DIR_RE = re.compile(
    r"amd64_microsoft\.windows\.common-controls_6595b64144ccf1df_6\.0\.\d+\.\d+_[a-z0-9-]+_[0-9a-f]{16}\Z",
    re.I,
)
DLL_RE = re.compile(r"[a-z0-9_][a-z0-9_.-]*\.dll\Z", re.I)


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def read_regular(path: Path, limit: int) -> bytes:
    st = path.stat()
    need(path.is_file() and not path.is_symlink() and 0 < st.st_size <= limit,
         "unexpected file size/type")
    with path.open("rb") as f:
        raw = f.read(limit + 1)
    need(len(raw) == st.st_size and len(raw) <= limit, "file size changed")
    return raw


def historical_scope(raw: bytes) -> dict:
    need(sha(raw) == SCOPE_SHA, "historical scope digest mismatch")
    j = json.loads(raw)
    need(j["schema"] == "tt-r174-historical-common-controls-scope-v1" and
         j["historical_graph_only"] is True and j["dll"] == DLL and
         tuple(j["symbols"]) == REQUIRED and len(j["consumers"]) == 3,
         "historical scope mismatch")
    return j


def derive_historical_scope(artifact: Path) -> bytes:
    """Optional offline replay: no PE/load from archive, only exact recorded rows."""
    raw = read_regular(artifact, 4 * 1024 * 1024)
    need(len(raw) == 3086399 and sha(raw) ==
         "6b354a19c8f55aa88825aa4728d0cc1cd5e54805b8f9a1c249e41ffdffad5cf9", "artifact mismatch")
    import io
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        need(len(z.namelist()) == len(set(z.namelist())) == 71 and z.testzip() is None,
             "artifact roster mismatch")
        gr = z.read("combined-evidence/app-combined-graph.json")
        ir = z.read("combined-evidence/app-combined-inventory.json")
    need(sha(gr) == "50ce9e339afeb479e0813735715825a1cf47bffe5492d7c1d68a80f7075d6006" and
         sha(ir) == "25f09b1b7db833359eba46f42b59a16dff67dd591599463763d3b67669e10ce1",
         "graph/inventory digest mismatch")
    g, inv = json.loads(gr), json.loads(ir)
    ib = {x["path"]: x for x in inv["files"]}
    rows = []
    for x in g:
        for d in x["imports"]:
            if d["name"] == DLL:
                identity = {k: x[k] for k in ("path", "bytes", "sha256", "machine")}
                need(all(ib[x["path"]][k] == v for k, v in identity.items()), "PE identity mismatch")
                rows.append(dict(identity, **d))
    j = {
        "schema": "tt-r174-historical-common-controls-scope-v1", "historical_graph_only": True,
        "inputs": {"run_id": 50906830201, "artifact_id": 17486751344,
                   "artifact_sha256": sha(raw), "artifact_bytes": len(raw), "inventory_sha256": sha(ir),
                   "graph_sha256": sha(gr)},
        "consumers": sorted(rows, key=lambda x: x["path"]), "dll": DLL,
        "symbols": sorted({s for x in rows for s in x["symbols"]}),
    }
    encoded = (json.dumps(j, indent=2, sort_keys=True) + "\n").encode()
    historical_scope(encoded)
    return encoded


def verify_manifest(raw: bytes):
    need(sha(raw) == MANIFEST_SHA, "independent v6 manifest digest mismatch")


def symbol_ordinal(symbol):
    need(isinstance(symbol, str) and 1 <= len(symbol) <= 512 and symbol.isascii() and
         all(33 <= ord(c) <= 126 and c not in "/\\:" for c in symbol), "invalid export symbol")
    if symbol.startswith("#"):
        need(re.fullmatch(r"#[1-9][0-9]{0,4}", symbol) is not None, "invalid export ordinal")
        n = int(symbol[1:])
        need(n <= 65535, "ordinal exceeds Win32 range")
        return n
    return None


def forward_target(value):
    need(isinstance(value, str) and "." in value, "malformed export forwarder")
    name, symbol = value.rsplit(".", 1)
    name = name.lower()
    if not name.endswith(".dll"):
        name += ".dll"
    need(DLL_RE.fullmatch(name) is not None and ".." not in name, "unsafe forwarder module")
    symbol_ordinal(symbol)
    return name, symbol


class PEExports:
    """Small defensive PE32+ export parser. Never maps executable pages."""
    def __init__(self, data: bytes):
        self.data = data
        need(0 < len(data) <= MAX_PE and data[:2] == b"MZ", "invalid DOS header")
        pe = self.unpack("<I", 0x3C)[0]
        need(64 <= pe <= len(data) - 24 and data[pe:pe+4] == b"PE\0\0", "invalid PE signature")
        machine, nsec, _, _, _, optsize, flags = self.unpack("<HHIIIHH", pe + 4)
        need(machine == 0x8664 and 0 < nsec <= 96 and flags & 0x2000, "PE is not AMD64 DLL")
        opt = pe + 24
        need(optsize >= 120 and opt + optsize + 40*nsec <= len(data) and
             self.unpack("<H", opt)[0] == 0x20B, "invalid PE32+ optional header")
        self.image_size, self.headers_size = self.unpack("<II", opt + 56)
        need(0 < self.headers_size <= len(data) and self.image_size >= self.headers_size,
             "invalid PE image/header size")
        ndirs = self.unpack("<I", opt + 108)[0]
        need(ndirs >= 1, "no export-directory slot")
        self.export_rva, self.export_size = self.unpack("<II", opt + 112)
        need(self.export_rva > 0 and self.export_size >= 40 and
             self.export_rva + self.export_size <= self.image_size, "invalid export directory")
        self.sections = []
        for i in range(nsec):
            o = opt + optsize + 40*i
            vs, va, rs, ro = self.unpack("<IIII", o + 8)
            characteristics = self.unpack("<I", o + 36)[0]
            need(va + max(vs, rs) <= self.image_size and
                 (not rs or (ro >= self.headers_size and ro + rs <= len(data))), "invalid PE section")
            self.sections.append((va, vs, ro, rs, characteristics))
        directory = self.rva_bytes(self.export_rva, 40)
        _, _, _, _, _, base, nf, nn, af, an, ao = struct.unpack("<IIHHIIIIIII", directory)
        need(0 < base <= 65535 and 0 < nf <= 65536 and base + nf - 1 <= 65535 and
             0 <= nn <= 65536, "invalid export counts")
        self.base, self.functions, self.names = base, struct.unpack(f"<{nf}I", self.rva_bytes(af, 4*nf)), {}
        if nn:
            names = struct.unpack(f"<{nn}I", self.rva_bytes(an, 4*nn))
            ords = struct.unpack(f"<{nn}H", self.rva_bytes(ao, 2*nn))
            for addr, ix in zip(names, ords):
                label = self.cstring(addr)
                need(ix < nf and label not in self.names, "bad export-name table")
                symbol_ordinal(label)
                self.names[label] = ix

    def unpack(self, fmt, offset):
        need(0 <= offset and offset + struct.calcsize(fmt) <= len(self.data), "PE offset out of bounds")
        return struct.unpack_from(fmt, self.data, offset)

    def range_for(self, rva, count):
        need(type(rva) is int and 0 <= rva < self.image_size and count > 0 and
             rva + count <= self.image_size, "RVA outside image")
        choices = []
        if rva < self.headers_size and rva + count <= self.headers_size:
            choices.append((rva, self.headers_size - rva, 0))
        for va, vs, ro, rs, characteristics in self.sections:
            if va <= rva and rva + count <= va + rs:
                choices.append((ro + rva-va, rs-(rva-va), characteristics))
        need(len(choices) == 1, "RVA is not unambiguously file-backed")
        return choices[0]

    def rva_bytes(self, rva, count):
        off, _, _ = self.range_for(rva, count)
        return self.data[off:off+count]

    def cstring(self, rva, max_bytes=512):
        off, available, _ = self.range_for(rva, 1)
        raw = self.data[off:off+min(max_bytes+1, available)]
        end = raw.find(b"\0")
        need(0 < end <= max_bytes, "invalid export string")
        value = raw[:end].decode("ascii")
        need(all(33 <= ord(c) <= 126 for c in value), "invalid export text")
        return value

    def slot(self, symbol):
        ordinal = symbol_ordinal(symbol)
        if ordinal is None:
            ix = self.names.get(symbol)
        else:
            ix = ordinal - self.base if self.base <= ordinal < self.base + len(self.functions) else None
        if ix is None:
            return {"symbol": symbol, "present": False, "reason": "outside export table or absent name"}
        actual_ordinal = self.base + ix
        rva = self.functions[ix]
        record = {"symbol": symbol, "ordinal": actual_ordinal, "rva": rva, "present": bool(rva),
                  "names": sorted(n for n, k in self.names.items() if k == ix)}
        if not rva:
            record["reason"] = "zero EAT slot"
        elif self.export_rva <= rva < self.export_rva + self.export_size:
            fw = self.cstring(rva, min(512, self.export_rva + self.export_size - rva - 1))
            dll, target = forward_target(fw)
            record.update(kind="forwarder", forwarder=fw, forwarder_module=dll, forwarder_symbol=target)
        else:
            _, _, flags = self.range_for(rva, 1)
            need(bool(flags & 0x20000000), "requested export RVA is not executable")
            record["kind"] = "direct"
        return record

    def identity(self):
        return {"bytes": len(self.data), "sha256": sha(self.data), "machine": "AMD64",
                "image_size": self.image_size, "export_ordinal_base": self.base,
                "eat_slots": len(self.functions), "named_exports": len(self.names)}


def sxs_directory(name: str):
    need(SXS_DIR_RE.fullmatch(name) is not None, "unexpected Common Controls assembly directory")
    return name


def assembly_identity(value):
    need(len(value) <= 2048 and value.isascii() and all(32 <= ord(c) < 127 for c in value),
         "invalid activation identity encoding")
    chunks = [c.strip() for c in value.split(",")]
    need(chunks and chunks[0].casefold() == "microsoft.windows.common-controls", "wrong assembly name")
    attrs = {}
    for chunk in chunks[1:]:
        mat = re.fullmatch(r'([A-Za-z0-9]+)\s*=\s*(?:"([A-Za-z0-9_.-]+)"|([A-Za-z0-9_.-]+))', chunk)
        need(mat is not None and mat[1].casefold() not in attrs, "invalid assembly identity field")
        attrs[mat[1].casefold()] = (mat[2] or mat[3]).casefold()
    need(attrs.get("processorarchitecture") == "amd64" and
         attrs.get("publickeytoken") == "6595b64144ccf1df" and attrs.get("type") == "win32" and
         re.fullmatch(r"6\.0\.\d+\.\d+", attrs.get("version", "")) is not None,
         "wrong Common Controls activation identity")
    return {"name": chunks[0], **attrs}


class ACTCTXW(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("dwFlags", ctypes.c_uint32),
                ("lpSource", ctypes.c_wchar_p), ("wProcessorArchitecture", ctypes.c_uint16),
                ("wLangId", ctypes.c_uint16), ("lpAssemblyDirectory", ctypes.c_wchar_p),
                ("lpResourceName", ctypes.c_wchar_p), ("lpApplicationName", ctypes.c_wchar_p),
                ("hModule", ctypes.c_void_p)]


class ASSEMBLY_METADATA(ctypes.Structure):
    _fields_ = [("lpInformation", ctypes.c_void_p), ("lpSectionBase", ctypes.c_void_p),
                ("ulSectionLength", ctypes.c_uint32), ("lpSectionGlobalDataBase", ctypes.c_void_p),
                ("ulSectionGlobalDataLength", ctypes.c_uint32)]


class KEYED_DATA(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint32), ("ulDataFormatVersion", ctypes.c_uint32),
                ("lpData", ctypes.c_void_p), ("ulLength", ctypes.c_uint32),
                ("lpSectionGlobalData", ctypes.c_void_p), ("ulSectionGlobalDataLength", ctypes.c_uint32),
                ("lpSectionBase", ctypes.c_void_p), ("ulSectionTotalLength", ctypes.c_uint32),
                ("hActCtx", ctypes.c_void_p), ("ulAssemblyRosterIndex", ctypes.c_uint32),
                ("ulFlags", ctypes.c_uint32), ("AssemblyMetadata", ASSEMBLY_METADATA)]


class ASSEMBLY_INFO(ctypes.Structure):
    _fields_ = [("ulFlags", ctypes.c_uint32), ("ulEncodedAssemblyIdentityLength", ctypes.c_uint32),
                ("ulManifestPathType", ctypes.c_uint32), ("ulManifestPathLength", ctypes.c_uint32),
                ("liManifestLastWriteTime", ctypes.c_int64),
                ("ulPolicyPathType", ctypes.c_uint32), ("ulPolicyPathLength", ctypes.c_uint32),
                ("liPolicyLastWriteTime", ctypes.c_int64), ("ulMetadataSatelliteRosterIndex", ctypes.c_uint32),
                ("ulManifestVersionMajor", ctypes.c_uint32), ("ulManifestVersionMinor", ctypes.c_uint32),
                ("ulPolicyVersionMajor", ctypes.c_uint32), ("ulPolicyVersionMinor", ctypes.c_uint32),
                ("ulAssemblyDirectoryNameLength", ctypes.c_uint32),
                ("lpAssemblyEncodedAssemblyIdentity", ctypes.c_void_p),
                ("lpAssemblyManifestPath", ctypes.c_void_p), ("lpAssemblyPolicyPath", ctypes.c_void_p),
                ("lpAssemblyDirectoryName", ctypes.c_void_p), ("ulFileCount", ctypes.c_uint32)]


class Win32:
    def __init__(self):
        need(os.name == "nt" and sys.flags.isolated == 1 and ctypes.sizeof(ctypes.c_void_p) == 8,
             "requires fresh isolated Windows AMD64 Python")
        from ctypes import wintypes as w
        self.k = ctypes.WinDLL("kernel32.dll", winmode=0x800, use_last_error=True)
        self.n = ctypes.WinDLL("ntdll.dll", winmode=0x800, use_last_error=True)
        P = ctypes.POINTER
        for dll, name, args, rest in (
            (self.k,"GetCurrentProcess",[],w.HANDLE),
            (self.k,"IsWow64Process2",[w.HANDLE,P(w.USHORT),P(w.USHORT)],w.BOOL),
            (self.k,"GetSystemDirectoryW",[w.LPWSTR,w.UINT],w.UINT),
            (self.k,"GetWindowsDirectoryW",[w.LPWSTR,w.UINT],w.UINT),
            (self.k,"GetModuleHandleW",[w.LPCWSTR],w.HMODULE),
            (self.k,"GetModuleFileNameW",[w.HMODULE,w.LPWSTR,w.DWORD],w.DWORD),
            (self.k,"GetModuleHandleExW",[w.DWORD,ctypes.c_void_p,P(w.HMODULE)],w.BOOL),
            (self.k,"LoadLibraryExW",[w.LPCWSTR,w.HANDLE,w.DWORD],w.HMODULE),
            (self.k,"GetProcAddress",[w.HMODULE,ctypes.c_void_p],ctypes.c_void_p),
            (self.k,"FreeLibrary",[w.HMODULE],w.BOOL),
            (self.k,"CreateActCtxW",[P(ACTCTXW)],w.HANDLE),
            (self.k,"ActivateActCtx",[w.HANDLE,P(ctypes.c_size_t)],w.BOOL),
            (self.k,"DeactivateActCtx",[w.DWORD,ctypes.c_size_t],w.BOOL),
            (self.k,"ReleaseActCtx",[w.HANDLE],None),
            (self.k,"GetCurrentActCtx",[P(w.HANDLE)],w.BOOL),
            (self.k,"FindActCtxSectionStringW",[w.DWORD,ctypes.c_void_p,w.ULONG,w.LPCWSTR,P(KEYED_DATA)],w.BOOL),
            (self.k,"QueryActCtxW",[w.DWORD,w.HANDLE,ctypes.c_void_p,w.ULONG,ctypes.c_void_p,ctypes.c_size_t,P(ctypes.c_size_t)],w.BOOL),
            (self.n,"RtlGetVersion",[ctypes.c_void_p],w.LONG),
        ):
            f = getattr(dll, name)
            f.argtypes, f.restype = args, rest
        self.w = w
        process, native = w.USHORT(), w.USHORT()
        self.success(self.k.IsWow64Process2(self.k.GetCurrentProcess(), ctypes.byref(process), ctypes.byref(native)),
                     "IsWow64Process2")
        need(process.value == 0 and native.value == 0x8664, "not native AMD64")
        self.windows = self.directory(self.k.GetWindowsDirectoryW)
        self.system32 = self.directory(self.k.GetSystemDirectoryW)
        need(self.same(self.system32, self.windows / "System32"), "System32 not in Windows root")
        self.winsxs = (self.windows / "WinSxS").resolve(strict=True)
        need(self.same(self.winsxs.parent, self.windows), "WinSxS outside Windows root")
        self.cache = {}

    @staticmethod
    def success(value, api):
        need(bool(value), f"{api} failed: {ctypes.get_last_error()}")
        return value

    @staticmethod
    def same(a, b):
        return os.path.normcase(str(a)) == os.path.normcase(str(b))

    def directory(self, f):
        buf = ctypes.create_unicode_buffer(32768)
        n = f(buf, len(buf))
        need(0 < n < len(buf), "Windows directory query failed")
        p = Path(buf.value).resolve(strict=True)
        need(p.is_absolute() and p.is_dir(), "invalid Windows directory")
        return p

    def host(self):
        class Version(ctypes.Structure):
            _fields_ = [(k, ctypes.c_uint32) for k in ("size","major","minor","build","platform")] + [
                ("servicepack",ctypes.c_wchar*128)]
        v = Version()
        v.size = ctypes.sizeof(v)
        need(self.n.RtlGetVersion(ctypes.byref(v)) == 0, "RtlGetVersion failed")
        need((v.major,v.minor,v.build) == (10,0,26100), "not reviewed current Windows 26100 host")
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Microsoft\Windows NT\CurrentVersion",0,
                winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
            ubr, typ = winreg.QueryValueEx(key,"UBR")
        need(typ == winreg.REG_DWORD and type(ubr) is int and ubr >= 0, "invalid host UBR")
        return {"version":[v.major,v.minor,v.build], "servicing_revision":ubr, "native_amd64":True}

    def safe_label(self, path, *, common=False):
        p = path.resolve(strict=True)
        need(p.is_file() and not p.is_symlink() and DLL_RE.fullmatch(p.name) is not None and
             ".." not in p.name, "invalid loaded PE path")
        if self.same(p.parent, self.system32):
            need(not common or p.name.casefold() == DLL, "wrong Common Controls basename")
            return "System32/" + p.name.casefold()
        # WinSxS admissibility is limited to the exact Common Controls x64 family.
        need(self.same(p.parent.parent, self.winsxs) and p.name.casefold() == DLL, "PE not in reviewed OS path")
        return "WinSxS/" + sxs_directory(p.parent.name) + "/" + DLL

    def module_path(self, handle):
        buf = ctypes.create_unicode_buffer(32768)
        n = self.k.GetModuleFileNameW(handle, buf, len(buf))
        need(0 < n < len(buf), "GetModuleFileNameW failed or truncated")
        p = Path(buf.value).resolve(strict=True)
        self.safe_label(p)
        return p

    def image(self, path):
        label = self.safe_label(path)
        # Re-read final loaded image bytes below to detect changes across measurement.
        if label not in self.cache:
            self.cache[label] = PEExports(read_regular(path, MAX_PE))
        return self.cache[label]

    def current_ctx(self, expected=None):
        h = self.w.HANDLE()
        self.success(self.k.GetCurrentActCtx(ctypes.byref(h)), "GetCurrentActCtx")
        try:
            if expected is not None:
                need(h.value == expected, "synthetic activation context not current on calling thread")
            return bool(h.value)
        finally:
            if h.value:
                self.k.ReleaseActCtx(h)

    @staticmethod
    def buffer_text(buf, ptr, length):
        base, size = ctypes.addressof(buf), ctypes.sizeof(buf)
        need(type(length) is int and 0 < length <= 8192 and length % 2 == 0 and ptr is not None and
             base <= ptr and ptr + length <= base + size, "activation buffer string outside bounds")
        value = ctypes.string_at(ptr,length).decode("utf-16le").rstrip("\0")
        need(value and "\0" not in value, "invalid activation buffer string")
        return value

    def redirect(self, expected_ctx=None):
        d = KEYED_DATA()
        d.cbSize = ctypes.sizeof(d)
        # FIND_ACTCTX_SECTION_KEY_RETURN_HACTCTX, ACTIVATION_CONTEXT_SECTION_DLL_REDIRECTION
        if not self.k.FindActCtxSectionStringW(1, None, 2, DLL, ctypes.byref(d)):
            e = ctypes.get_last_error()
            need(expected_ctx is None and e in (14000,14007), f"Common Controls redirection lookup failed: {e}")
            return {"lookup_attempted":True,"present":False,"not_found_winerror":e,
                    "context_handle_present":False}, self.system32 / DLL
        # The startup lookup may succeed without returning a queryable context
        # handle. The search can extend beyond the calling thread's context.
        # Neither an absent handle nor the startup thread's context proves
        # the origin of that returned redirection entry. Do not query NULL as
        # though it were the same roster, infer System32, or load a provider.
        if not d.hActCtx:
            need(expected_ctx is None, "explicit v6 redirection returned no context")
            return {"lookup_attempted":True,"present":True,
                    "context_handle_present":False,"provider_identified":False,
                    "result":"inconclusive-no-context",
                    "data_format_version_observed":d.ulDataFormatVersion,
                    "roster_index_observed":d.ulAssemblyRosterIndex,
                    "data_length_observed":d.ulLength,
                    "data_pointer_present":bool(d.lpData)}, None
        try:
            if expected_ctx is not None:
                need(d.hActCtx == expected_ctx, "redirection came from another activation context")
            need(d.ulDataFormatVersion == 1 and d.ulAssemblyRosterIndex > 0 and bool(d.lpData) and
                 d.ulLength > 0, "invalid activation redirection metadata")
            ix = ctypes.c_uint32(d.ulAssemblyRosterIndex)
            buf = ctypes.create_string_buffer(64*1024)
            n = ctypes.c_size_t()
            self.success(self.k.QueryActCtxW(0,d.hActCtx,ctypes.cast(ctypes.byref(ix),ctypes.c_void_p),3,
                                              ctypes.cast(buf,ctypes.c_void_p),ctypes.sizeof(buf),ctypes.byref(n)),
                         "QueryActCtxW")
            need(ctypes.sizeof(ASSEMBLY_INFO) <= n.value <= ctypes.sizeof(buf), "invalid activation assembly buffer size")
            info = ASSEMBLY_INFO.from_buffer(buf)
            identity = assembly_identity(self.buffer_text(buf,info.lpAssemblyEncodedAssemblyIdentity,info.ulEncodedAssemblyIdentityLength))
            directory = self.buffer_text(buf,info.lpAssemblyDirectoryName,info.ulAssemblyDirectoryNameLength)
            # SDK may return directory basename or absolute Windows assembly path.
            candidate = Path(directory)
            if candidate.is_absolute():
                need(self.same(candidate.resolve(strict=True).parent,self.winsxs), "activation assembly outside WinSxS")
            label = sxs_directory(candidate.name)
            need(candidate.is_absolute() or directory == label, "unsafe activation assembly path")
            need(label.casefold().split("_")[3] == identity["version"], "activation directory version differs")
            selected = (self.winsxs / label / DLL).resolve(strict=True)
            self.safe_label(selected, common=True)
            return {"lookup_attempted":True,"present":True,"context_handle_present":True,
                    "provider_identified":True,"lookup_from_explicit_context":expected_ctx is not None,
                    "assembly_identity":identity,"assembly_directory":label,
                    "roster_index":d.ulAssemblyRosterIndex}, selected
        finally:
            self.k.ReleaseActCtx(d.hActCtx)

    def create_context(self, path, raw):
        verify_manifest(raw)
        need(read_regular(path,8192) == raw, "manifest changed before context creation")
        ctx = ACTCTXW()
        ctx.cbSize = ctypes.sizeof(ctx)
        ctx.lpSource = str(path)
        h = self.k.CreateActCtxW(ctypes.byref(ctx))
        need(h is not None and h != ctypes.c_void_p(-1).value,
             f"CreateActCtxW failed: {ctypes.get_last_error()}")
        return h

    def find_address(self, handle, symbol):
        ordinal = symbol_ordinal(symbol)
        keep = None
        if ordinal is not None:
            ptr = ctypes.c_void_p(ordinal)
        else:
            keep = ctypes.c_char_p(symbol.encode("ascii"))
            ptr = ctypes.cast(keep,ctypes.c_void_p)
        return self.k.GetProcAddress(handle,ptr)

    def export_owner(self,address):
        owner = self.w.HMODULE()
        self.success(self.k.GetModuleHandleExW(0x4|0x2,ctypes.c_void_p(address),ctypes.byref(owner)),
                     "GetModuleHandleExW(FROM_ADDRESS)")
        return owner.value, self.module_path(owner.value)

    def resolve_slot(self,handle,path,symbol,slot,seen=()):
        """Direct exact RVA/address match; recursively verify already-loaded forwarder targets.
        Unresolved/API-set forwarder targets fail closed, never widen DLL loads.
        """
        need(slot["present"], "refusing runtime lookup of absent/zero export")
        key = (self.safe_label(path),symbol)
        need(key not in seen and len(seen) < 8, "forwarder cycle or depth bound")
        if slot["kind"] == "direct":
            address = self.find_address(handle,symbol)
            need(bool(address), f"GetProcAddress failed: {ctypes.get_last_error()}")
            owner, owner_path = self.export_owner(address)
            need(address == handle + slot["rva"] and owner == handle and self.same(path,owner_path),
                 "direct EAT slot does not match loaded function address/owner")
            return {"owner": self.safe_label(owner_path), "chain":[{"provider":key[0],"symbol":symbol}],
                    "runtime_address_matches_eat":True}
        target_name, target_symbol = slot["forwarder_module"], slot["forwarder_symbol"]
        target = self.k.GetModuleHandleW(target_name)
        need(bool(target), "forwarder target not an already-loaded module")
        target_path = self.module_path(target)
        need(target_path.name.casefold() == target_name, "forwarder target module differs")
        target_slot = self.image(target_path).slot(target_symbol)
        linked = self.resolve_slot(target,target_path,target_symbol,target_slot,seen+(key,))
        # Do not let GetProcAddress implicitly widen DLL search. The complete
        # forwarder chain has been checked against already-loaded OS modules.
        address = self.find_address(handle,symbol)
        need(bool(address), f"GetProcAddress forwarder failed: {ctypes.get_last_error()}")
        owner, owner_path = self.export_owner(address)
        need(self.find_address(target,target_symbol) == address and
             linked["owner"] == self.safe_label(owner_path), "forwarder resolution does not match actual address owner")
        return {"owner":linked["owner"],"chain":[{"provider":key[0],"symbol":symbol,
                        "forwarder":slot["forwarder"]}]+linked["chain"],"runtime_address_matches_eat":True}

    def verify_unchanged(self):
        for label,image in self.cache.items():
            raw = read_regular(self.windows / Path(label), MAX_PE)
            need(sha(raw) == sha(image.data), "provider bytes changed during probe")


def native_probe(mode, manifest, report):
    win = Win32()
    report["host"] = win.host()
    report["python"] = {"version": list(sys.version_info[:3]), "isolated": True}
    system32 = win.system32 / DLL
    pe = win.image(system32)
    report["system32_file_static_only"] = {
        "relative_path": win.safe_label(system32, common=True), "identity":pe.identity(),
        "exports":[pe.slot(s) for s in REQUIRED]}
    need(not win.k.GetModuleHandleW(DLL), "Common Controls already loaded before test")
    report["common_controls_not_preloaded"] = True
    report["startup_current_thread_context_handle_present"] = win.current_ctx()
    # The explicit-v6 probe starts in a separate process and must not depend
    # on whether an unrelated process/system startup redirection has a
    # queryable context handle. Its own context and selection are the gate.
    if mode == "default":
        startup, startup_selected = win.redirect()
        report["startup_redirection"] = startup
    else:
        report["startup_redirection"] = {"lookup_attempted":False,
            "reason":"explicit v6 measured independently after activation"}
    hctx = None
    cookie = ctypes.c_size_t()
    activated = False
    module = None
    try:
        if mode == "v6":
            raw = read_regular(manifest,8192)
            verify_manifest(raw)
            hctx = win.create_context(manifest,raw)
            win.success(win.k.ActivateActCtx(hctx,ctypes.byref(cookie)),"ActivateActCtx")
            activated = True
            win.current_ctx(hctx)
            context, predicted = win.redirect(hctx)
            need(context["present"], "synthetic v6 activation lacked DLL redirection")
            report["explicit_manifest"] = {"sha256":sha(raw),"bytes":len(raw),"thread_activation_verified":True}
        else:
            report["explicit_manifest"] = None
            context, predicted = startup,startup_selected
        report["load_context_redirection"] = context
        if predicted is None:
            need(mode == "default" and context.get("result") == "inconclusive-no-context",
                 "no independently verified provider")
            # A bounded, successful observation can be inconclusive. The
            # passive System32 image is not necessarily the actual provider.
            # No native provider load, runtime symbol lookup or NULL-context
            # inference is allowed on this branch.
            win.verify_unchanged()
            report["provider_bytes_unchanged"] = True
            report["result"] = "inconclusive-no-context"
            report["runtime_not_attempted_reason"] = "startup redirection lacked a queryable context handle"
            return
        predicted = predicted.resolve(strict=True)
        report["predicted_provider"] = win.safe_label(predicted, common=True)
        preimage = win.image(predicted)
        # Only a single literal DLL request with dependency search pinned to System32;
        # SxS redirection validated before loading. No app/PATH/current-dir search.
        need(not win.k.GetModuleHandleW(DLL), "Common Controls unexpectedly loaded before LoadLibraryEx")
        report["runtime_load_attempted"] = True
        module = win.success(win.k.LoadLibraryExW(DLL,None,0x800),"LoadLibraryExW(System32)")
        loaded = win.module_path(module)
        need(win.same(loaded,predicted), "loaded provider differs from prevalidated OS provider")
        report["actual_provider_path_validated"] = True
        report["loaded_provider"] = {"relative_path":win.safe_label(loaded,common=True),"identity":preimage.identity()}
        results = []
        report["symbols"] = results
        for s in REQUIRED:
            slot = preimage.slot(s)
            row = dict(slot)
            results.append(row)
            if slot["present"]:
                row["runtime_lookup"] = win.resolve_slot(module,loaded,s,slot)
            else:
                row["runtime_lookup"] = None
                row["lookup_not_attempted_reason"] = "absent or zero export slot; non-null pointer could be misleading"
        win.verify_unchanged()
        report["provider_bytes_unchanged"] = True
        report["all_five_present_and_resolved"] = all(r["present"] and r["runtime_lookup"] is not None for r in results)
        # The default mode observes rather than forces legacy behavior; absent
        # default exports do not constitute an incomplete observation. Explicit
        # v6 is the positive gate.
        need(mode != "v6" or report["all_five_present_and_resolved"], "synthetic v6 provider lacks required export")
        report["observation_complete"] = True
        report["result"] = "observed-runtime-provider"
    finally:
        try:
            if module:
                win.success(win.k.FreeLibrary(module),"FreeLibrary")
        finally:
            try:
                if activated:
                    win.success(win.k.DeactivateActCtx(0,cookie.value),"DeactivateActCtx")
            finally:
                if hctx:
                    win.k.ReleaseActCtx(hctx)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--mode",choices=("default","v6"),required=True)
    p.add_argument("--manifest",type=Path)
    p.add_argument("--report",type=Path,required=True)
    a = p.parse_args(argv)
    need((a.mode == "v6") == (a.manifest is not None), "manifest required only for v6 mode")
    need(not a.report.exists() and not a.report.is_symlink(), "report must be a new file")
    scope_raw = read_regular(Path(__file__).with_name("historical-common-controls-scope.json"),8192)
    scope = historical_scope(scope_raw)
    report = {"schema":"tt-r174-common-controls-provider-observation-v2","historical_scope_sha256":sha(scope_raw),
              "historical_graph":scope,"mode":a.mode,"observation_complete":False,"result":"failed",
              "runtime_load_attempted":False,"actual_provider_path_validated":False,
              "all_five_present_and_resolved":False,"functions_invoked":False,"application_loaded":False,
              "actual_frozen_manifest_validated":False,"minimum_windows_validated":False,"installed_acceptance":False,
              "scope":"read-only current host + bounded loading of OS Common Controls only; synthetic process activation"}
    try:
        path = a.manifest.resolve(strict=True) if a.manifest else None
        native_probe(a.mode,path,report)
        need((report["observation_complete"] and report["result"] == "observed-runtime-provider" and
              report["runtime_load_attempted"] and report["actual_provider_path_validated"] and
              (a.mode == "default" or report["all_five_present_and_resolved"])) or
             (a.mode == "default" and report["result"] == "inconclusive-no-context" and
              not report["observation_complete"] and not report["runtime_load_attempted"] and
              not report["actual_provider_path_validated"] and not report["all_five_present_and_resolved"]),
             "unexpected diagnostic result")
        report["success"] = True
    except Exception as exc:
        # No absolute host paths or addresses in artifact.
        report["success"] = False
        report["result"] = "failed"
        report["error"] = {"exception":type(exc).__name__}
        if isinstance(exc,ValueError):
            text = str(exc)
            if len(text) <= 512 and text.isprintable() and "/" not in text and "\\" not in text:
                report["error"]["reason"] = text
        for k in ("winerror","errno"):
            number = getattr(exc,k,None)
            if type(number) is int:
                report["error"][k] = number
    with a.report.open("x",encoding="utf-8",newline="\n") as f:
        json.dump(report,f,indent=2,sort_keys=True,allow_nan=False)
        f.write("\n")
    print(f"Common Controls {a.mode}: result={report['result']} complete={report['observation_complete']} "
          f"all-five={report['all_five_present_and_resolved']} success={report['success']}; "
          "not actual TransTools activation or minimum Windows")
    if not report["success"]:
        print(json.dumps(report.get("error", {}),sort_keys=True))
    return 0 if report["success"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
