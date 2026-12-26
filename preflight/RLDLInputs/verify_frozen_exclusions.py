"""RL/DL-only passive final named-module and SQLite DLL import gate.

Run only on a later explicitly authorized private onedir, not on Store
installations or the source environment. Reuse the reviewed PyInstaller reader.
No execution, extraction, writes to payload, or broad vulnerability clearance.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile, is_zipfile

import pefile

from cp314_recipe_preflight import CORE

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "PillowApplicability"))
from verify_payload import archive_names, digest, names_digest, tree_files

APP = {"rl": "RegressionLab.exe", "dl": "DifferentialLab.exe"}
BASE_LIBRARY = "_internal/base_library.zip"
ARCHIVES = (".zip", ".whl", ".egg", ".pkg", ".pyz", ".msix", ".7z", ".npz")
PILLOW = re.compile(
    r"(?:^|[/.\\])(?:imagemath|_imagingmath)(?:$|[/.\\])", re.IGNORECASE
)
SQLITE = re.compile(
    r"(?:^|[/.\\])(?:_?sqlite3|libsqlite3)(?:$|[/.\\_-]|\d)", re.IGNORECASE
)
ALLOWED_TCL = {
    Path(spec["container"]).name.lower(): spec["sha256"] for spec in CORE.values()
}
ALLOWED_TCL.update(
    {
        "libtcl9.0.5.zip": "348438bfa0a23077a2e12f320b44bdd16fcedf3b9ad999f7a186f1d7ef8cfb56",
        "libtk9.0.5.zip": "d7c6613fce92bca146cad815771ebc92e320635cc30aad56254b2d5e53d10792",
    }
)

# Exact numeric sample-data archives from the reviewed Matplotlib 3.11.2
# CP314 Windows x64 wheel (ecea603dd2fbf8242fd31a305a8b12a4ece2de28096870c65fdd0d1e35b8d9a6).
# Do not allow arbitrary NPZs or deserialize arrays/pickle; only read names/CRC.
MATPLOTLIB_DATA = {
    "_internal/matplotlib/mpl-data/sample_data/goog.npz": (
        "400917cf30e6b664f7b0da93d7c745860d3aa9008da8b7f160d2dd12e6a318b1",
        ("price_data.npy",),
    ),
    "_internal/matplotlib/mpl-data/sample_data/jacksboro_fault_dem.npz": (
        "d493f50a33e82a4420494c54d1fca1539d177bdc27ab190bc5fe6e92f62fb637",
        (
            "elevation.npy",
            "dx.npy",
            "xmax.npy",
            "dy.npy",
            "xmin.npy",
            "ymin.npy",
            "ymax.npy",
        ),
    ),
    "_internal/matplotlib/mpl-data/sample_data/topobathy.npz": (
        "0244e03291702df45024dcb5cacbc4f3d4cb30d72dfa7fd371c4ac61c42b4fbf",
        ("topo.npy", "longitude.npy", "latitude.npy"),
    ),
}


def zip_names(path: Path) -> list[str]:
    with ZipFile(path) as archive:
        names = archive.namelist()
        if not names or any(name.lower().endswith(ARCHIVES) for name in names):
            raise ValueError(f"Unexpected nested archive in {path.name}")
        if archive.testzip() is not None:
            raise ValueError(f"Corrupt archive: {path.name}")
        return names


def sqlite_imports(path: Path) -> list[str]:
    if path.suffix.lower() not in (".exe", ".dll", ".pyd"):
        return []
    pe = pefile.PE(str(path), fast_load=True)
    try:
        pe.parse_data_directories(
            directories=[
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],
                pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"],
            ]
        )
        return sorted(
            {
                entry.dll.decode("ascii")
                for attr in ("DIRECTORY_ENTRY_IMPORT", "DIRECTORY_ENTRY_DELAY_IMPORT")
                for entry in getattr(pe, attr, [])
                if SQLITE.search(entry.dll.decode("ascii"))
            }
        )
    finally:
        pe.close()


def verify(root: Path, app: str, expected_entry: str) -> dict:
    if not re.fullmatch(r"[a-f0-9]{64}", expected_entry):
        raise ValueError("Require exact reviewed entry SHA-256")
    files = tree_files(root)
    roster = {p.relative_to(root).as_posix(): digest(p) for p in files}
    if len({s.casefold() for s in roster}) != len(roster):
        raise ValueError("Case-colliding payload names")
    if roster.get(APP[app]) != expected_entry:
        raise ValueError("Missing or changed executable")
    if sorted(p for p in roster if p.lower().endswith(".exe")) != [APP[app]]:
        raise ValueError("Unexpected additional executables")
    if BASE_LIBRARY not in roster:
        raise ValueError("Missing base library")
    groups = {"loose": list(roster), "base_library": zip_names(root / BASE_LIBRARY)}
    outer, inner = archive_names(root / APP[app])
    groups.update({"carchive": outer, "pyz": inner})
    for path in files:
        relative = path.relative_to(root).as_posix()
        if relative == BASE_LIBRARY:
            continue
        if is_zipfile(path) or relative.lower().endswith(ARCHIVES):
            sample = MATPLOTLIB_DATA.get(relative)
            if sample is not None:
                if sample[0] != roster[relative]:
                    raise ValueError(f"Changed Matplotlib sample data: {relative}")
                names = zip_names(path)
                if tuple(names) != sample[1]:
                    raise ValueError(
                        f"Unexpected Matplotlib sample members: {relative}"
                    )
            elif ALLOWED_TCL.get(path.name.lower()) == roster[relative]:
                names = zip_names(path)
            else:
                raise ValueError(f"Unreviewed additional archive: {relative}")
            groups[f"archive:{relative}"] = names
        imports = sqlite_imports(path)
        if imports:
            groups[f"imports:{relative}"] = imports
    matches = {
        label: {
            category: sorted(name for name in names if expr.search(name))
            for category, expr in (("pillow", PILLOW), ("sqlite", SQLITE))
        }
        for label, names in groups.items()
    }
    if tree_files(root) != files or any(
        digest(root / path) != value for path, value in roster.items()
    ):
        raise ValueError("Payload changed during scan")
    return {
        "scope": "exact private onedir, named loose/archive modules and SQLite PE imports; not full security or rights clearance",
        "app": app,
        "entry_sha256": expected_entry,
        "inventory_sha256": hashlib.sha256(
            json.dumps(roster, sort_keys=True).encode()
        ).hexdigest(),
        "name_list_sha256": {
            group: names_digest(names) for group, names in groups.items()
        },
        "matches": matches,
        "assessment": "REVIEW"
        if any(any(row.values()) for row in matches.values())
        else "NOT_FOUND",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--app", choices=APP, required=True)
    parser.add_argument("--entry-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = verify(args.root, args.app, args.entry_sha256)
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(result, file, indent=2)
        file.write("\n")
    return 0 if result["assessment"] == "NOT_FOUND" else 1


if __name__ == "__main__":
    raise SystemExit(main())
