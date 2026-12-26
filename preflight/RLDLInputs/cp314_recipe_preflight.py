"""Package-free exact input/notice verification for the CP314 RL/DL draft.

Never installs, freezes, packs, edits binaries or authorizes distribution.
The diagnostic wheel locks and notices are not yet production-approved.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import re
import struct
import sys
import sysconfig
from pathlib import Path, PurePosixPath
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
VERSION = (3, 14, 11)
LICENSE_SHA = "935cf13e19f8c31b497d20b05d73623431a226b230c3599bc30fa3348979bc68"
MANIFEST_SHA = "6aa1327fdca8d64855746f78011ec6f3dc9041034f7a804822f5a4c8e85ebb7a"
WHEEL_FILES = {
    "rl": (
        "9c74ac189957f1d0170e212ff66e5b5f3bbc0b008dc5bbb354c12a8c13d33c9e",
        "b56a5bcf85122a098a527b75dc10bac0683211f04d4a9f1e10b691be42d1c989",
    ),
    "dl": (
        "b2d69d83bf1ae43401b6f7fb0e8cb48d2b3f5712a7d080a11ff428bcda3a21d1",
        "54cc9ef72de7189d62fd45232c7379bd8f76a5759ae180c43c9e83d70d11ed98",
    ),
    "tools": (
        "afefd2946ded1530df226882fc5817882b18a565dabd8e8691ab40c34b85534f",
        "071e94a06114d7e722b728c71c9704a6ebc26cd8ac9196facba660e537f649cf",
    ),
}
CORE = {
    "Tcl": {
        "container": "DLLs/tcl90.dll",
        "sha256": "84d22b1922b899b8f1e9ad63aa8e7dde50dda0d218de721789e9d3c90cc0006c",
        "marker": "tcl_library/init.tcl",
        "marker_sha": "d88d74cb72a4ba19cde515bb1e561476f88f068a33fb0733f75283530ee87419",
        "notice": "tcl_library/license.terms",
        "notice_sha": "41613eabfc08921a7da9c4bfd7f3ce5d5406f55214b253d89f392ed86eebeb8f",
    },
    "Tk": {
        "container": "DLLs/tcl9tk90.dll",
        "sha256": "fcb418d143703b9cee33ca0a246f388b47c2574cb37c210d2a19f34dbbd1a316",
        "marker": "tk_library/tk.tcl",
        "marker_sha": "ff6ba1df4197c0be1978ade48ee219cf9ab171ca15a94a6ac723080d500e762d",
        "notice": "tk_library/license.terms",
        "notice_sha": "0d1e4405f6273f091732764ed89b57066be63ce64869be6c71ea337dc4f2f9b5",
    },
}
# Exact reference selection, including conservative conditional notices.
# None of these candidates establishes final frozen provider inclusion.
REFERENCE_FILES = {
    "OpenSSL/LICENSE.txt": "openssl-3.5.10/LICENSE.txt",
    "Expat/LICENSE.txt": "expat-2.11.0/COPYING",
    "zlib-ng/LICENSE.md": "zlib-ng-2.2.5/LICENSE.md",
    "libffi/LICENSE": "libffi-3.4.4/LICENSE",
    "LibTomMath/LICENSE": "tcl-9.0.5.0/libtommath/LICENSE",
    "bzip2/LICENSE": "bzip2-1.0.8/LICENSE",
    "HACL/LICENSE": "hacl-star-8ba599b2f6c9701b3dc961db895b0856a2210f76/LICENSE",
    "HACL/dist-LICENSE.txt": "hacl-star-8ba599b2f6c9701b3dc961db895b0856a2210f76/dist/LICENSE.txt",
    "mpdecimal/COPYRIGHT.txt": "mpdecimal-4.0.0/COPYRIGHT.txt",
    "XZ/COPYING": "xz-5.2.5/COPYING",
    "zstd/LICENSE": "zstd-1.6.0/LICENSE",
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def verified(path: Path, expected: str) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing/nonregular input: {path.name}")
    data = path.read_bytes()
    if sha(data) != expected:
        raise ValueError(f"Unreviewed bytes: {path.name}")
    return data


def require_target() -> None:
    if (
        sys.platform != "win32"
        or platform.python_implementation() != "CPython"
        or sys.version_info[:3] != VERSION
        or sys.version_info.releaselevel != "final"
        or struct.calcsize("P") != 8
        or platform.machine().lower() not in ("amd64", "x86_64")
        or sysconfig.get_config_var("Py_GIL_DISABLED")
    ):
        raise ValueError("Require conventional CPython 3.14.11 Windows x64")


def safe_path(root: Path, value: str) -> Path:
    item = PurePosixPath(value)
    if (
        not item.parts
        or item.is_absolute()
        or ".." in item.parts
        or ":" in value
        or "\\" in value
    ):
        raise ValueError("Unsafe path")
    path = root.joinpath(*item.parts)
    if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
        raise ValueError("Linked/outside path")
    return path


def read_core(base: Path, component: str, spec: dict) -> bytes:
    container = safe_path(base, spec["container"])
    verified(container, spec["sha256"])
    with ZipFile(container) as archive:
        for member in (spec["marker"], spec["notice"]):
            if archive.namelist().count(member) != 1:
                raise ValueError(f"Missing or duplicate {component} embedded member")
        text = archive.read(spec["marker"])
        notice = archive.read(spec["notice"])
    if sha(text) != spec["marker_sha"] or sha(notice) != spec["notice_sha"]:
        raise ValueError(f"Unreviewed {component} core members")
    marker = rf"package require -exact {component.lower()}[ \t]+9\.0\.5"
    if not any(
        re.fullmatch(marker, line.strip(), re.IGNORECASE)
        for line in text.decode("utf-8").splitlines()
    ):
        raise ValueError(f"Unexpected {component} core script patchlevel")
    return notice


def reference_material(reference: Path, manifest_file: Path) -> dict[str, bytes]:
    manifest = json.loads(verified(manifest_file, MANIFEST_SHA))
    by_path = {r["reference_path"]: r for r in manifest["files"]}
    if len(by_path) != len(manifest["files"]):
        raise ValueError("Duplicate reference path")
    materials = {}
    for dest, origin in REFERENCE_FILES.items():
        rec = by_path[origin]
        data = verified(safe_path(reference, origin), rec["sha256"])
        if len(data) != rec["bytes"]:
            raise ValueError("Incorrect reference notice size")
        materials[dest] = data
    return materials


def wheel_inputs(reference: Path, wheel_root: Path, app: str) -> dict:
    groups = (app, "tools")
    stats = {}
    for group in groups:
        inventory_sha, lock_sha = WHEEL_FILES[group]
        evidence = reference / f"{group}-evidence"
        verified(evidence / "requirements.lock.txt", lock_sha)
        rows = json.loads(verified(evidence / "wheel-inventory.json", inventory_sha))[
            "wheels"
        ]
        expected = {r["filename"]: r for r in rows}
        if len(expected) != len(rows):
            raise ValueError("Duplicate candidate wheel filename")
        directory = wheel_root / group
        if directory.is_symlink() or not directory.is_dir():
            raise ValueError("Missing or linked wheel directory")
        if {path.name for path in directory.iterdir()} != set(expected):
            raise ValueError(f"Missing or extra input in {group}")
        for name, rec in expected.items():
            data = verified(safe_path(directory, name), rec["sha256"])
            if len(data) != rec["bytes"]:
                raise ValueError("Incorrect wheel size")
        stats[group] = len(rows)
    return stats


def stage_material(
    base: Path, reference: Path, manifest_file: Path, output: Path
) -> None:
    materials = reference_material(reference, manifest_file)
    materials["Python/LICENSE.txt"] = verified(base / "LICENSE.txt", LICENSE_SHA)
    for name, spec in CORE.items():
        materials[f"{name}/license.terms"] = read_core(base, name, spec)
    # Complete all verification before writing. New directory only.
    output.mkdir(parents=False, exist_ok=False)
    for dest, data in materials.items():
        path = safe_path(output, dest)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    index = {
        "status": "NOT_APPROVED_FOR_BUILD",
        "scope": "reference notices; actual final collected native components and rights still require review",
        "files": [
            {
                "path": dest,
                "bytes": len(data),
                "sha256": sha(data),
                "basis": REFERENCE_FILES.get(dest, "exact installed CP314.11 runtime"),
            }
            for dest, data in sorted(materials.items())
        ],
    }
    (output / "PREVIEW_ONLY.json").write_text(
        json.dumps(index, indent=2) + "\n", encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", choices=["rl", "dl"], required=True)
    parser.add_argument("--wheel-root", type=Path, required=True)
    parser.add_argument(
        "--notice-reference", type=Path, default=ROOT / "cp314-native-reference"
    )
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require_target()
    counts = wheel_inputs(ROOT, args.wheel_root, args.app)
    stage_material(
        Path(sys.base_prefix),
        args.notice_reference,
        ROOT / "runtime-notice-reference/manifest.json",
        args.output,
    )
    print(
        f"PASS exact diagnostic wheel bytes {counts}; notice preview only. No build authorized."
    )


if __name__ == "__main__":
    main()
