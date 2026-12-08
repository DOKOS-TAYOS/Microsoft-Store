"""Use Windows' own UCRT and API-set hosts on the supported desktop baseline."""

from __future__ import annotations

import ctypes
import hashlib
import os
from importlib import metadata
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Callable

# Exact files observed in both reviewed Windows distributions. Never delete an
# arbitrary DLL merely because its name begins with api-ms-win-.
SYSTEM_NAMES = frozenset("""
api-ms-win-core-console-l1-1-0.dll
api-ms-win-core-datetime-l1-1-0.dll
api-ms-win-core-debug-l1-1-0.dll
api-ms-win-core-errorhandling-l1-1-0.dll
api-ms-win-core-fibers-l1-1-0.dll
api-ms-win-core-fibers-l1-1-1.dll
api-ms-win-core-file-l1-1-0.dll
api-ms-win-core-file-l1-2-0.dll
api-ms-win-core-file-l2-1-0.dll
api-ms-win-core-handle-l1-1-0.dll
api-ms-win-core-heap-l1-1-0.dll
api-ms-win-core-interlocked-l1-1-0.dll
api-ms-win-core-kernel32-legacy-l1-1-1.dll
api-ms-win-core-libraryloader-l1-1-0.dll
api-ms-win-core-localization-l1-2-0.dll
api-ms-win-core-memory-l1-1-0.dll
api-ms-win-core-namedpipe-l1-1-0.dll
api-ms-win-core-processenvironment-l1-1-0.dll
api-ms-win-core-processthreads-l1-1-0.dll
api-ms-win-core-processthreads-l1-1-1.dll
api-ms-win-core-profile-l1-1-0.dll
api-ms-win-core-rtlsupport-l1-1-0.dll
api-ms-win-core-string-l1-1-0.dll
api-ms-win-core-synch-l1-1-0.dll
api-ms-win-core-synch-l1-2-0.dll
api-ms-win-core-sysinfo-l1-1-0.dll
api-ms-win-core-sysinfo-l1-2-0.dll
api-ms-win-core-timezone-l1-1-0.dll
api-ms-win-core-util-l1-1-0.dll
api-ms-win-crt-conio-l1-1-0.dll
api-ms-win-crt-convert-l1-1-0.dll
api-ms-win-crt-environment-l1-1-0.dll
api-ms-win-crt-filesystem-l1-1-0.dll
api-ms-win-crt-heap-l1-1-0.dll
api-ms-win-crt-locale-l1-1-0.dll
api-ms-win-crt-math-l1-1-0.dll
api-ms-win-crt-private-l1-1-0.dll
api-ms-win-crt-process-l1-1-0.dll
api-ms-win-crt-runtime-l1-1-0.dll
api-ms-win-crt-stdio-l1-1-0.dll
api-ms-win-crt-string-l1-1-0.dll
api-ms-win-crt-time-l1-1-0.dll
api-ms-win-crt-utility-l1-1-0.dll
ucrtbase.dll
""".split())
NATIVE = {".dll", ".pyd", ".exe"}
NS = {"f": "http://schemas.microsoft.com/appx/manifest/foundation/windows10"}


def desktop_minimum(manifest: bytes) -> str:
    targets = ET.fromstring(manifest).findall("f:Dependencies/f:TargetDeviceFamily", NS)
    if len(targets) != 1 or targets[0].get("Name") != "Windows.Desktop":
        raise ValueError("System runtime exclusion requires a single Windows.Desktop target")
    minimum = targets[0].attrib["MinVersion"]
    version = tuple(map(int, minimum.split(".")))
    if len(version) != 4 or version < (10, 0, 19041, 0):
        raise ValueError("System runtime exclusion requires Windows 10 build 19041 or newer")
    return minimum


def imports_for(path: Path, names: set[str]) -> dict[str, set[str]]:
    import pefile

    pe = pefile.PE(str(path), fast_load=True)
    result: dict[str, set[str]] = {}
    try:
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY[n] for n in (
            "IMAGE_DIRECTORY_ENTRY_IMPORT", "IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT")])
        for attribute in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"):
            for entry in getattr(pe, attribute, []):
                name = entry.dll.decode("ascii", errors="strict").lower()
                if name in names:
                    result.setdefault(name, set()).update(
                        i.name.decode("ascii", errors="strict") if i.name else f"#{i.ordinal}"
                        for i in entry.imports)
    finally:
        pe.close()
    return result


def resolve_system(name: str, symbols: set[str]) -> str:
    if os.name != "nt":
        raise OSError("System API resolution must run on Windows")
    library = ctypes.WinDLL(name, winmode=0x800)  # LOAD_LIBRARY_SEARCH_SYSTEM32
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetModuleFileNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_uint]
    kernel.GetModuleFileNameW.restype = ctypes.c_uint
    kernel.GetSystemDirectoryW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint]
    kernel.GetSystemDirectoryW.restype = ctypes.c_uint
    module = ctypes.create_unicode_buffer(32768)
    system = ctypes.create_unicode_buffer(32768)
    a = kernel.GetModuleFileNameW(library._handle, module, len(module))
    b = kernel.GetSystemDirectoryW(system, len(system))
    if not 0 < a < len(module) or not 0 < b < len(system):
        raise OSError("Cannot determine actual system DLL location")
    if Path(module.value).resolve().parent != Path(system.value).resolve():
        raise ValueError(f"Not an OS-provided module: {name}: {module.value}")
    for symbol in sorted(symbols):
        library[int(symbol[1:]) if symbol.startswith("#") else symbol]
    return Path(module.value).name.lower()


# Reviewed upstream SciPy 1.18.1 test, not a generic exception for test files.
SCIPY_TEST_PATH = "scipy/integrate/tests/test_quadpack.py"
SCIPY_TEST_BLOB = "af55e1af7cea85dbd54302dc612017cff1abd7bb"
SCIPY_TEST_DLL = "api-ms-win-crt-math-l1-1-0.dll"
SCIPY_TEST_SYMBOLS = frozenset({"sin", "cos", "tan"})


def reviewed_test_reference(item: dict) -> bool:
    if (item.get("distribution") != "scipy" or item.get("path") != SCIPY_TEST_PATH
            or item.get("aliases") != [SCIPY_TEST_DLL]):
        return False
    dist = metadata.distribution("scipy")
    if dist.version != "1.18.1":
        return False
    source = Path(dist.locate_file(SCIPY_TEST_PATH)).read_bytes().replace(b"\r\n", b"\n")
    blob = hashlib.sha1(f"blob {len(source)}\0".encode("ascii") + source).hexdigest()
    return blob == SCIPY_TEST_BLOB


def remove_system_copies(
    staging: Path,
    manifest: bytes,
    *,
    read_imports: Callable[[Path, set[str]], dict[str, set[str]]] = imports_for,
    resolve: Callable[[str, set[str]], str] = resolve_system,
    check_loader: Callable[[set[str]], list[dict]] | None = None,
    review_reference: Callable[[dict], bool] = reviewed_test_reference,
) -> dict:
    """Validate every recorded import of removed DLLs before changing staging."""
    minimum = desktop_minimum(manifest)
    native = sorted(p for p in staging.rglob("*") if p.is_file() and p.suffix.lower() in NATIVE)
    copies = [p for p in native if p.name.lower() == "ucrtbase.dll" or p.name.lower().startswith("api-ms-win-")]
    for path in copies:
        if path.parent != staging / "_internal" or path.name.lower() not in SYSTEM_NAMES:
            raise ValueError(f"Unexpected system runtime copy: {path.relative_to(staging)}")
    names = {p.name.lower() for p in copies}
    requirements: dict[str, set[str]] = {name: set() for name in names}
    reviewed_dynamic = []
    if check_loader is not None and names:
        references = check_loader(names)
        for item in references:
            if not item.get("aliases"):
                continue
            if (item.get("distribution") != "scipy" or item.get("path") != SCIPY_TEST_PATH
                    or item.get("aliases") != [SCIPY_TEST_DLL]
                    or SCIPY_TEST_DLL not in names or not review_reference(item)):
                raise ValueError(f"Wheel loader references excluded system files: {item}")
            requirements[SCIPY_TEST_DLL].update(SCIPY_TEST_SYMBOLS)
            reviewed_dynamic.append({**item, "upstream_git_blob": SCIPY_TEST_BLOB,
                                     "symbols": sorted(SCIPY_TEST_SYMBOLS)})
    for path in native:
        if path not in copies:
            for name, symbols in read_imports(path, names).items():
                requirements[name].update(symbols)
    resolved = [{"name": name, "host": resolve(name, symbols), "symbols": sorted(symbols)}
                for name, symbols in sorted(requirements.items()) if symbols]
    removed = [{"path": p.relative_to(staging).as_posix(),
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for p in copies]
    for path in copies:
        path.unlink()
    return {"minimum_windows": minimum, "removed": removed, "resolved_on_build_host": resolved,
            "reviewed_dynamic_references": reviewed_dynamic,
            "limitation": "Static normal/delay imports checked on build host only; not a clean Windows 10 test or exhaustive dynamic loader proof."}
