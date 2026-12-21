"""Read-only PE and build-configuration checks for the isolated DLL diagnostic."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from wave_diagnostic import BASELINE_SHA, require, write_json

CODEC_LIBRARY = re.compile(
    r"(?i)(?:^|[\\/\s;])(?:lib)?(?:flac|vorbis(?:enc|file)?|ogg|opus|mpg123|mp3lame|lame|speex)"
    r"(?:[-_][\w.-]+)?(?:\.(?:a|lib|dll)(?=[:;\s]|$)|(?=:))"
)
SYSTEM_DLLS = frozenset({
    "kernel32.dll", "kernelbase.dll", "ntdll.dll", "advapi32.dll", "user32.dll",
    "winmm.dll", "ole32.dll", "ucrtbase.dll", "msvcrt.dll",
    "vcruntime140.dll", "vcruntime140_1.dll", "msvcp140.dll",
})
OFF_FLAGS = (
    "ENABLE_EXTERNAL_LIBS", "ENABLE_MPEG", "ENABLE_EXPERIMENTAL", "BUILD_PROGRAMS",
    "BUILD_EXAMPLES", "BUILD_REGTEST", "ENABLE_CPACK", "CMAKE_FIND_PACKAGE_PREFER_CONFIG",
)
OPTIONAL_PACKAGES = ("Ogg", "Vorbis", "FLAC", "Opus", "mp3lame", "mpg123", "Speex", "SQLite3")


def pe_report(path: Path) -> dict:
    import pefile  # Exact existing freezer-tool lock entry, never added to runtime.

    raw = path.read_bytes()
    pe = pefile.PE(data=raw, fast_load=True)
    try:
        require(pe.FILE_HEADER.Machine == 0x8664
                and pe.OPTIONAL_HEADER.Magic == 0x20B
                and bool(pe.FILE_HEADER.Characteristics & 0x2000), "Expected an x64 PE DLL")
        directories = (
            ("IMAGE_DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_IMPORT"),
            ("IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT"),
            ("IMAGE_DIRECTORY_ENTRY_EXPORT", "DIRECTORY_ENTRY_EXPORT"),
        )
        pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY[name] for name, _ in directories])
        for name, attr in directories:
            entry = pe.OPTIONAL_HEADER.DATA_DIRECTORY[pefile.DIRECTORY_ENTRY[name]]
            require(not entry.VirtualAddress or hasattr(pe, attr), f"Could not parse {name}")

        def imports(attr: str) -> list:
            result = []
            for dll in getattr(pe, attr, []):
                result.append({
                    "dll": dll.dll.decode("ascii").lower(),
                    "symbols": sorted(item.name.decode("ascii") if item.name is not None
                                      else f"ordinal:{item.ordinal}" for item in dll.imports),
                })
            return sorted(result, key=lambda row: row["dll"])

        symbols = getattr(getattr(pe, "DIRECTORY_ENTRY_EXPORT", None), "symbols", [])
        exports = sorted(item.name.decode("ascii") for item in symbols if item.name is not None)
        require(bool(exports) and len(exports) == len(set(exports)), "Invalid named export inventory")
        return {
            "machine": "x64", "size": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "imports": imports("DIRECTORY_ENTRY_IMPORT"),
            "delay_imports": imports("DIRECTORY_ENTRY_DELAY_IMPORT"),
            "named_exports": exports,
            "unnamed_exports": sum(item.name is None for item in symbols),
        }
    finally:
        pe.close()


def compare_pe(baseline: dict, candidate: dict) -> dict:
    require(baseline["sha256"] == BASELINE_SHA and candidate["sha256"] != BASELINE_SHA,
            "Unexpected native identities")
    required = {name for name in baseline["named_exports"] if name.startswith("sf_")}
    require("sf_version_string" in required and "sf_open_virtual" in required,
            "Original SoundFile API exports missing")
    missing = sorted(required - set(candidate["named_exports"]))
    actual_imports = {row["dll"] for field in ("imports", "delay_imports") for row in candidate[field]}
    unexpected = sorted(name for name in actual_imports if name not in SYSTEM_DLLS
                        and not re.fullmatch(r"(?:api|ext)-ms-win-[a-z0-9-]+\.dll", name))
    return {
        "baseline": baseline, "candidate": candidate,
        "baseline_sf_exports": len(required), "missing_sf_exports": missing,
        "unexpected_candidate_imports": unexpected,
        "pass": not missing and not unexpected,
        "note": "Import/export compatibility is only a static gate; static linkage and calls require separate evidence.",
    }


def cache_values(text: str) -> dict[str, str]:
    result = {}
    for line in text.splitlines():
        if line.startswith(("#", "//")):
            continue
        match = re.fullmatch(r"([^:=]+):[^=]+=(.*)", line)
        if match:
            name, value = match.groups()
            require(name not in result, f"Duplicate cache entry: {name}")
            result[name] = value
    return result


def verify_config(cache: str, config: str, project: str, shared: bool) -> dict:
    values = cache_values(cache)
    expected = {name: "OFF" for name in OFF_FLAGS}
    expected.update({f"CMAKE_DISABLE_FIND_PACKAGE_{name}": "TRUE" for name in OPTIONAL_PACKAGES})
    expected.update({
        "BUILD_SHARED_LIBS": "ON" if shared else "OFF",
        "BUILD_TESTING": "OFF" if shared else "ON",
        "CMAKE_MSVC_RUNTIME_LIBRARY": "MultiThreadedDLL",
        "CMAKE_POLICY_DEFAULT_CMP0091": "NEW",
        "CMAKE_GENERATOR": "Visual Studio 18 2026",
        "CMAKE_GENERATOR_PLATFORM": "x64,version=10.0.26100.0",
    })
    for name, expected_value in expected.items():
        require(values.get(name) == expected_value, f"Unexpected configuration: {name}")
    require(not values.get("CMAKE_TOOLCHAIN_FILE"), "External toolchain unexpectedly active")
    require(re.fullmatch(r"v145,host=x64,version=14\.52\.\d+", values.get("CMAKE_GENERATOR_TOOLSET", "")) is not None,
            "Unexpected generator toolset")
    for macro in ("HAVE_EXTERNAL_XIPH_LIBS", "HAVE_MPEG"):
        require(re.search(rf"^\s*#define\s+{macro}\s+0\s*$", config, re.MULTILINE) is not None,
                f"Unexpected generated macro: {macro}")

    ns = {"m": "http://schemas.microsoft.com/developer/msbuild/2003"}
    xml = ET.fromstring(project)
    release = [group for group in xml.findall("m:ItemDefinitionGroup", ns)
               if re.search(r"==\s*'Release\|x64'", group.attrib.get("Condition", ""))]
    require(len(release) == 1, "Missing exact Release|x64 compiler configuration")
    runtime = release[0].findtext("m:ClCompile/m:RuntimeLibrary", namespaces=ns)
    require(runtime == "MultiThreadedDLL", "Generated project does not select the dynamic Release CRT")
    deps = release[0].findtext("m:Link/m:AdditionalDependencies", default="", namespaces=ns)
    require(CODEC_LIBRARY.search(deps) is None, "External codec in generated link dependencies")
    if shared:
        options = release[0].findtext("m:Link/m:AdditionalOptions", default="", namespaces=ns)
        generated_map = release[0].findtext("m:Link/m:GenerateMapFile", default="", namespaces=ns)
        require("/MAP" in options.upper() or generated_map.lower() == "true", "No link-map generation")
    return {"verified_cache": expected, "generator_toolset": values["CMAKE_GENERATOR_TOOLSET"],
            "external_xiph": False, "mpeg": False, "release_runtime": runtime,
            "shared": shared, "codec_link_dependencies_found": False}


def verify_map(text: str) -> dict:
    require("Lib:Object" in text and "Publics by Value" in text, "Unexpected MSVC link-map format")
    require(CODEC_LIBRARY.search(text) is None, "External codec library detected in link map")
    # Keep the full sanitized map for human review, including static symbols.
    objects = sorted(set(re.findall(r"(?im)\b[^\s]+\.(?:obj|lib|a|o)(?=\s*$)", text)))
    require(bool(objects), "No link-map object entries")
    return {"object_entries": len(objects), "codec_archive_name_found": False,
            "note": "Map name check does not establish exact source or complete static-link licensing."}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    pe = sub.add_parser("pe")
    pe.add_argument("baseline", type=Path)
    pe.add_argument("candidate", type=Path)
    pe.add_argument("report", type=Path)
    config = sub.add_parser("config")
    config.add_argument("build_dir", type=Path)
    config.add_argument("kind", choices=["shared", "static"])
    config.add_argument("report", type=Path)
    link = sub.add_parser("map")
    link.add_argument("map_file", type=Path)
    link.add_argument("report", type=Path)
    args = parser.parse_args()
    if args.command == "pe":
        result = compare_pe(pe_report(args.baseline), pe_report(args.candidate))
    elif args.command == "config":
        build = args.build_dir
        result = verify_config((build / "CMakeCache.txt").read_text(encoding="utf-8"),
                               (build / "src/config.h").read_text(encoding="utf-8"),
                               (build / "sndfile.vcxproj").read_text(encoding="utf-8-sig"),
                               args.kind == "shared")
    else:
        result = verify_map(args.map_file.read_text(encoding="utf-8-sig"))
    write_json(args.report, result)
    require(result.get("pass", True), "Native comparison failed")


if __name__ == "__main__":
    main()
