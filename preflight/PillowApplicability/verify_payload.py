"""Passive CVE-2026-137940 implementation-presence check for reviewed onedir trees."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
from importlib.metadata import version
from pathlib import Path
from typing import Any
from zipfile import ZipFile

FREEZER_VERSION = "6.22.3"
ENTRIES = {
    "tne": "TensorNetworkEditor.exe",
    "tt": "TransTools.exe",
    "rl": "RegressionLab.exe",
    "dl": "DifferentialLab.exe",
}
BASE_LIBRARY = "_internal/base_library.zip"
AFFECTED = re.compile(r"(?:^|[/.\\])(?:imagemath|_imagingmath)(?:$|[/.\\])", re.I)
ARCHIVES = (".zip", ".whl", ".egg", ".pkg", ".pyz", ".msix", ".7z")
SHA256 = re.compile(r"[0-9a-f]{64}")

# Optional positive-presence contract for the reviewed CP314 x64 recipes.
# Keep it independent of the narrow ImageMath assessment: absence of vulnerable
# names is not evidence that the required application code was collected.
TNE_MODULES = (
    "matplotlib", "matplotlib.pyplot", "matplotlib.patches", "matplotlib.path",
    "matplotlib.backends.backend_agg", "matplotlib.backends.backend_svg",
    "matplotlib.backends.backend_pdf", "PIL.Image", "PIL.PngImagePlugin",
    "contourpy", "cycler", "fontTools", "kiwisolver", "dateutil", "pyparsing",
)
TNE_FILES = (
    "_internal/matplotlib/backends/_backend_agg.cp314-win_amd64.pyd",
    "_internal/matplotlib/ft2font.cp314-win_amd64.pyd",
    "_internal/matplotlib/_image.cp314-win_amd64.pyd",
    "_internal/matplotlib/_path.cp314-win_amd64.pyd",
    "_internal/PIL/_imaging.cp314-win_amd64.pyd",
    "_internal/contourpy/_contourpy.cp314-win_amd64.pyd",
    "_internal/kiwisolver/_cext.cp314-win_amd64.pyd",
    "_internal/matplotlib/mpl-data/matplotlibrc",
    "_internal/matplotlib/mpl-data/fonts/ttf/DejaVuSans.ttf",
)
TT_MODULES = (
    "store_portaudio", "sounddevice", "soundfile", "librosa", "reportlab",
    "matplotlib.backends.backend_tkagg", "matplotlib.backends.backend_agg", "PIL.Image",
)
TT_SCRIPTS = ("store_main", "store_portaudio_hook")
TT_FILES = (
    "images/TransTools_logo.png",
    "_internal/data/contacts.json",
    "_internal/locales/en.json",
    "_internal/locales/es.json",
    "_internal/_sounddevice_data/portaudio-binaries/libportaudio64bit.dll",
    "_internal/_soundfile_data/libsndfile_x64.dll",
)


# These are the analysis-only namespaces observed through TNE's collected
# webview.__pyinstaller.hook-webview. The ordinary bootloader/runtime hooks
# and setuptools/wheel are deliberately outside this narrowly reviewed profile.
TNE_BUILD_TOOLING = (
    "webview.__pyinstaller", "PyInstaller", "altgraph", "pefile", "win32ctypes",
)


def tne_build_tooling_presence(groups: dict[str, list[str]]) -> dict[str, Any]:
    """Report named build-tool code; never infer import reachability or licensing."""

    def matches(name: str, prefix: str, group: str) -> bool:
        normalized = name.replace("\\", "/").casefold()
        if group == "loose":
            normalized = normalized.removeprefix("_internal/")
        if any(part.endswith((".dist-info", ".egg-info")) for part in normalized.split("/")):
            return False
        normalized = normalized.replace("/", ".")
        prefix = prefix.casefold()
        return normalized == prefix or normalized.startswith(prefix + ".")

    found = {
        prefix: {
            group: sorted(name for name in names if matches(name, prefix, group))
            for group, names in groups.items()
        }
        for prefix in TNE_BUILD_TOOLING
    }
    return {
        "profile": "reviewed-tne-webview-build-hook-exclusion",
        "assessment": "build_tooling_names_found"
        if any(names for groups_ in found.values() for names in groups_.values())
        else "not_found",
        "matches": found,
        "scope": "Named analysis-tool namespaces only; ordinary PyInstaller runtime "
                 "scripts, license metadata, setuptools and wheel are not excluded by this "
                 "profile. Not import reachability, functionality or legal clearance.",
    }


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def names_digest(names: list[str]) -> str:
    return hashlib.sha256(
        json.dumps(sorted(names), ensure_ascii=True).encode()
    ).hexdigest()


def tree_files(root: Path) -> list[Path]:
    """Fail closed for links, junctions, special files and walk errors."""
    if root.is_symlink() or root.is_junction() or not root.is_dir():
        raise ValueError("Expected an ordinary frozen directory")

    def fail(error: OSError) -> None:
        raise error

    files = []
    for directory, dirs, filenames in root.walk(on_error=fail):
        for name in dirs + filenames:
            path = directory / name
            mode = path.lstat().st_mode
            if path.is_symlink() or path.is_junction():
                raise ValueError("Linked payload paths are unsupported")
            if stat.S_ISREG(mode):
                files.append(path)
            elif not stat.S_ISDIR(mode):
                raise ValueError("Special payload files are unsupported")
    return sorted(files, key=lambda path: path.relative_to(root).as_posix())


def archive_names(executable: Path) -> tuple[list[str], list[str]]:
    """Use the exact reviewed PyInstaller reader; do not extract or execute modules."""
    if version("PyInstaller") != FREEZER_VERSION:
        raise ValueError("Expected the reviewed PyInstaller archive reader version")
    from PyInstaller.archive.readers import CArchiveReader

    archive = CArchiveReader(str(executable))
    if "pyi-contents-directory _internal" not in archive.options:
        raise ValueError("Expected the reviewed _internal onedir layout")
    outer = list(archive.toc)
    inner: list[str] = []
    embedded_count = 0
    for name, row in archive.toc.items():
        typecode = row[-1]
        if typecode == "z":
            embedded_count += 1
            inner.extend(archive.open_embedded_archive(name).toc)
        elif typecode in {"Z", "d"} or name.lower().endswith(ARCHIVES):
            raise ValueError("Unsupported additional embedded archive or dependency")
    if embedded_count != 1 or not outer or not inner:
        raise ValueError("Expected the normal nonempty CArchive and single PYZ")
    return outer, inner


def app_component_presence(app: str, groups: dict[str, list[str]]) -> dict[str, Any]:
    """Names only: accept PYZ code or actual loose module paths, not metadata."""
    if app not in ENTRIES:
        raise ValueError("Unknown application component profile")
    loose, outer, inner = (set(groups[name]) for name in ("loose", "carchive", "pyz"))
    modules, files, scripts = (
        (TNE_MODULES, TNE_FILES, ()) if app == "tne"
        else (TT_MODULES, TT_FILES, TT_SCRIPTS)
    )
    found: dict[str, list[str]] = {}
    for module in modules:
        path = "_internal/" + module.replace(".", "/")
        # PyInstaller can collect some modules as loose source instead of PYZ.
        candidates = (
            path + ".py", path + ".pyc",
            path + "/__init__.py", path + "/__init__.pyc",
        )
        found["module:" + module] = sorted(
            (["pyz:" + module] if module in inner else [])
            + ["loose:" + name for name in candidates if name in loose]
        )
    for script in scripts:
        found["carchive:" + script] = ["carchive:" + script] if script in outer else []
    for path in files:
        found["file:" + path] = ["loose:" + path] if path in loose else []
    missing = sorted(key for key, names in found.items() if not names)
    return {
        "assessment": "required_names_missing" if missing else "required_names_present",
        "profile": "reviewed-cp314-x64-" + app,
        "matches": found,
        "missing": missing,
        "scope": "Named code/resources only; not full import closure, resource identity, "
                 "native loading or functional acceptance",
    }


def verify(
    root: Path,
    app: str,
    expected_entry: str,
    *,
    require_app_components: bool = False,
    require_tne_no_build_tooling: bool = False,
) -> dict[str, Any]:
    """Bind the narrow check to the complete file roster and exact entry digest."""
    if require_tne_no_build_tooling and app != "tne":
        raise ValueError("Build-tooling exclusion profile applies only to TNE")
    if not SHA256.fullmatch(expected_entry):
        raise ValueError("Expected entry SHA-256 must be lowercase hex")
    files = tree_files(root)
    roster = []
    paths = []
    for path in files:
        relative = path.relative_to(root).as_posix()
        paths.append(relative)
        roster.append(
            {"path": relative, "bytes": path.stat().st_size, "sha256": digest(path)}
        )
    if len({path.casefold() for path in paths}) != len(paths):
        raise ValueError("Case-colliding payload names")
    entry = ENTRIES[app]
    by_path = {row["path"]: row for row in roster}
    if entry not in by_path or by_path[entry]["sha256"] != expected_entry:
        raise ValueError("Missing or mismatched reviewed executable")
    if [path for path in paths if path.lower().endswith(".exe")] != [entry]:
        raise ValueError("Unexpected additional executable")
    if [path for path in paths if path.lower().endswith(ARCHIVES)] != [BASE_LIBRARY]:
        raise ValueError("Unexpected or missing loose archive")
    with ZipFile(root / BASE_LIBRARY) as base:
        base_names = base.namelist()
        if not base_names or any(
            name.lower().endswith(ARCHIVES) for name in base_names
        ):
            raise ValueError("Unexpected base library archive structure")
        if base.testzip() is not None:
            raise ValueError("Corrupt base library archive")
    outer, inner = archive_names(root / entry)
    groups = {
        "loose": paths,
        "carchive": outer,
        "pyz": inner,
        "base_library": base_names,
    }
    matches = {
        group: sorted(name for name in names if AFFECTED.search(name))
        for group, names in groups.items()
    }
    # Bind the scan to an unchanged candidate. A later packing or installation
    # requires evidence that these exact payload files were retained.
    if tree_files(root) != files or any(
        digest(root / row["path"]) != row["sha256"] for row in roster
    ):
        raise ValueError("Payload changed during inspection")
    report = {
        "schema": "pillow-imagemath-payload-check-v1",
        "advisory": "CVE-2026-137940 / GHSA-rr9w-vmjp-9cg9",
        "app": app,
        "entry_sha256": expected_entry,
        "freezer_reader_version": FREEZER_VERSION,
        "inventory_sha256": hashlib.sha256(
            json.dumps(roster, sort_keys=True, ensure_ascii=True).encode()
        ).hexdigest(),
        "counts": {group: len(names) for group, names in groups.items()},
        "name_list_sha256": {
            group: names_digest(names) for group, names in groups.items()
        },
        "matches": matches,
        "assessment": "implementation_name_found"
        if any(matches.values())
        else "not_found",
        "scope": "Named modules in a reviewed ordinary onedir payload; not general security clearance",
    }
    if require_app_components:
        report["app_components"] = app_component_presence(app, groups)
    if require_tne_no_build_tooling:
        report["tne_build_tooling"] = tne_build_tooling_presence(groups)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--app", choices=ENTRIES, required=True)
    parser.add_argument("--entry-sha256", required=True)
    parser.add_argument(
        "--require-app-components", action="store_true",
        help="Also require named code/resources for the reviewed CP314 x64 application recipe",
    )
    parser.add_argument(
        "--require-tne-no-build-tooling", action="store_true",
        help="Require absence of the five reviewed TNE analysis-tool namespaces; "
             "only for a separately approved candidate path",
    )
    args = parser.parse_args()
    try:
        report = verify(
            args.root, args.app, args.entry_sha256,
            require_app_components=args.require_app_components,
            require_tne_no_build_tooling=args.require_tne_no_build_tooling,
        )
    except Exception as error:
        # Never echo private paths or untrusted parser diagnostics.
        print(
            json.dumps({"assessment": "incomplete", "error_type": type(error).__name__})
        )
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return int(
        report["assessment"] != "not_found"
        or (
            args.require_app_components
            and report["app_components"]["assessment"] != "required_names_present"
        )
        or (
            args.require_tne_no_build_tooling
            and report["tne_build_tooling"]["assessment"] != "not_found"
        )
    )


if __name__ == "__main__":
    raise SystemExit(main())
