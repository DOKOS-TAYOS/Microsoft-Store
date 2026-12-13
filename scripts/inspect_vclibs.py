"""Read-only inspection of native MSIX imports and Microsoft VCLibs exports."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from importlib import metadata
from pathlib import Path
from typing import Any

import pefile

FRAMEWORK = "Microsoft.VCLibs.140.00.UWPDesktop"
PUBLISHER = "CN=Microsoft Corporation, O=Microsoft Corporation, L=Redmond, S=Washington, C=US"
URL = "https://aka.ms/Microsoft.VCLibs.x64.14.00.Desktop.appx"
NS = {"f": "http://schemas.microsoft.com/appx/manifest/foundation/windows10"}
RUNTIME = re.compile(
    r"((?:msvcp140|vcruntime140|concrt140|vcomp140|vccorlib140)(?:_[a-z0-9_]+)?)"
    r"(?:-[0-9a-f]{32})?\.dll", re.IGNORECASE
)


def canonical(name: str) -> str | None:
    match = RUNTIME.fullmatch(name)
    return match.group(1).lower() + ".dll" if match else None


def symbol(name: bytes | None, ordinal: int) -> str:
    return name.decode("ascii", errors="backslashreplace") if name else f"#{ordinal}"


def inspect_pe(data: bytes, *, exports: bool = False) -> dict[str, Any]:
    pe = pefile.PE(data=data, fast_load=True)
    try:
        names = ["IMAGE_DIRECTORY_ENTRY_IMPORT", "IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT",
                 "IMAGE_DIRECTORY_ENTRY_RESOURCE"]
        if exports:
            names.append("IMAGE_DIRECTORY_ENTRY_EXPORT")
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY[n] for n in names])
        imports = []
        for attribute in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"):
            for entry in getattr(pe, attribute, []):
                dll = entry.dll.decode("ascii", errors="backslashreplace").lower()
                if canonical(dll):
                    imports.append({"dll": dll, "delay": attribute.endswith("DELAY_IMPORT"),
                                    "symbols": sorted({symbol(i.name, i.ordinal) for i in entry.imports})})
        versions = getattr(pe, "VS_FIXEDFILEINFO", [])
        version = None
        if versions:
            v = versions[0]
            version = [v.FileVersionMS >> 16, v.FileVersionMS & 65535,
                       v.FileVersionLS >> 16, v.FileVersionLS & 65535]
        result = {"version": version, "machine": pe.FILE_HEADER.Machine, "imports": imports}
        if exports:
            symbols = getattr(getattr(pe, "DIRECTORY_ENTRY_EXPORT", None), "symbols", [])
            result["exports"] = sorted({s for i in symbols for s in (
                symbol(i.name, i.ordinal), f"#{i.ordinal}")})
        return result
    finally:
        pe.close()


def inspect_framework(data: bytes, source: str) -> dict[str, Any]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        manifest = ET.fromstring(archive.read("AppxManifest.xml"))
        identity = manifest.find("f:Identity", NS)
        if identity is None or any(identity.get(k) != v for k, v in {
            "Name": FRAMEWORK, "Publisher": PUBLISHER, "ProcessorArchitecture": "x64"
        }.items()) or manifest.findtext("f:Properties/f:Framework", namespaces=NS) != "true":
            raise ValueError("Not the expected Microsoft x64 desktop framework")
        libraries = {}
        for path in archive.namelist():
            name = Path(path).name.lower()
            if canonical(name) != name:
                continue
            if name in libraries:
                raise ValueError(f"Ambiguous framework DLL: {name}")
            dll = archive.read(path)
            libraries[name] = {"path": path, "sha256": hashlib.sha256(dll).hexdigest(),
                               **inspect_pe(dll, exports=True)}
        return {"source": source, "identity": identity.attrib,
                "sha256": hashlib.sha256(data).hexdigest(), "libraries": libraries}


def compare(runtime_files: list[dict[str, Any]], consumers: list[dict[str, Any]],
            framework: dict[str, Any]) -> dict[str, Any]:
    libraries = framework["libraries"]
    versions = []
    for item in runtime_files:
        target = libraries.get(canonical(Path(item["path"]).name))
        old, new = item["version"], target["version"] if target else None
        versions.append({"path": item["path"], "bundled_version": old,
                         "framework_version": new,
                         "not_older": new >= old if old is not None and new is not None else None})
    imports = []
    for item in consumers:
        target = libraries.get(canonical(item["dll"]))
        missing = sorted(set(item["symbols"]) - set(target["exports"] if target else []))
        imports.append({"path": item["path"], "dll": item["dll"], "delay": item["delay"],
                        "missing_symbols": missing, "framework_dll_exists": target is not None})
    return {"source": framework["source"], "identity": framework["identity"],
            "sha256": framework["sha256"], "versions": versions, "imports": imports,
            "all_imports_resolved": all(i["framework_dll_exists"] and not i["missing_symbols"] for i in imports),
            "all_copies_not_older": all(i["not_older"] is True for i in versions)}


def wheel_loader_references(aliases: set[str]) -> list[dict[str, Any]]:
    results = []
    for package in ("numpy", "scipy", "pandas", "pyarrow"):
        try:
            dist = metadata.distribution(package)
        except metadata.PackageNotFoundError:
            continue
        for item in dist.files or []:
            if not (item.suffix == ".py" or "load-order" in item.name.lower()):
                continue
            path = Path(dist.locate_file(item))
            if path.is_file():
                data = path.read_bytes().lower()
                matches = sorted(name for name in aliases if name.encode("ascii") in data)
                if matches or "load-order" in item.name.lower():
                    results.append({"distribution": package, "path": str(item), "aliases": matches})
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    runtime_files, consumers, system_copies, openblas = [], [], [], []
    with zipfile.ZipFile(args.package) as archive:
        for path in archive.namelist():
            if Path(path).suffix.lower() not in {".dll", ".pyd", ".exe"}:
                continue
            data = archive.read(path)
            name = Path(path).name.lower()
            info = inspect_pe(data)
            if canonical(name):
                runtime_files.append({"path": path, "version": info["version"],
                                      "machine": info["machine"], "sha256": hashlib.sha256(data).hexdigest()})
            elif name == "ucrtbase.dll" or name.startswith("api-ms-win-"):
                system_copies.append({"path": path, "version": info["version"]})
            else:
                consumers.extend({"path": path, **entry} for entry in info["imports"])
            if "openblas" in name:
                openblas.append({"path": path, "version": info["version"],
                                 "sha256": hashlib.sha256(data).hexdigest()})
    aliases = {Path(i["path"]).name.lower() for i in runtime_files
               if canonical(Path(i["path"]).name) != Path(i["path"]).name.lower()}
    report = {"runtime_files": runtime_files, "consumers": consumers, "system_copies": system_copies,
              "openblas": openblas, "wheel_loader_references": wheel_loader_references(aliases),
              "frameworks": [], "errors": [],
              "limitations": "Static comparison only; not a redistribution approval or Windows load test."}
    try:
        with urllib.request.urlopen(URL, timeout=60) as response:
            data = response.read(64 * 1024 * 1024 + 1)
        if len(data) > 64 * 1024 * 1024:
            raise ValueError("Framework package exceeds inspection size limit")
        report["frameworks"].append(compare(runtime_files, consumers, inspect_framework(data, URL)))
    except Exception as exc:
        report["errors"].append({"source": URL, "error": str(exc)})
    sdk = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / (
        "Microsoft SDKs/Windows Kits/10/ExtensionSDKs/Microsoft.VCLibs.Desktop/14.0"
    )
    for path in sorted(sdk.glob("**/Retail/x64/*.appx")):
        try:
            report["frameworks"].append(compare(runtime_files, consumers,
                                                inspect_framework(path.read_bytes(), str(path))))
        except Exception as exc:
            report["errors"].append({"source": str(path), "error": str(exc)})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Runtime copies: {len(runtime_files)}; importing modules: {len(consumers)}; "
          f"framework candidates: {len(report['frameworks'])}")
    if not report["frameworks"]:
        raise SystemExit("No Microsoft framework could be inspected; see report")


if __name__ == "__main__":
    main()
