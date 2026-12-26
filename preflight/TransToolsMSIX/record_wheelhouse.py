"""Record exact wheel bytes before offline install; no network or extraction.

This records a candidate closure, not dependency solving, legal clearance, or
an inventory of a later frozen executable. Run pip check and inspect payloads.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from email import policy
from email.parser import BytesParser
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")
VERSION = re.compile(r"[0-9][A-Za-z0-9.!+_-]*")
NATIVE_SUFFIXES = {".dll", ".pyd", ".exe", ".so", ".dylib", ".lib", ".a"}


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def wheel_record(path: Path) -> dict:
    with ZipFile(path) as wheel:
        members = wheel.infolist()
        names = [entry.filename for entry in members]
        if len(set(names)) != len(names):
            raise ValueError(f"Duplicate member in {path.name}")
        for name in names:
            if (not name or name.startswith("/") or "\\" in name or ":" in name
                    or ".." in PurePosixPath(name).parts):
                raise ValueError(f"Unsafe wheel member in {path.name}")
        metadata = [n for n in names if re.fullmatch(r"[^/]+\.dist-info/METADATA", n)]
        if len(metadata) != 1:
            raise ValueError(f"Expected exactly one root METADATA in {path.name}")
        info = wheel.getinfo(metadata[0])
        if info.file_size > 8 * 1024 * 1024:
            raise ValueError(f"Unexpectedly large METADATA in {path.name}")
        msg = BytesParser(policy=policy.default).parsebytes(wheel.read(info))
        name, version = msg.get_all("Name", []), msg.get_all("Version", [])
        if (len(name) != 1 or len(version) != 1 or not NAME.fullmatch(name[0])
                or not VERSION.fullmatch(version[0])):
            raise ValueError(f"Unsafe/ambiguous name or version in {path.name}")
        normalized = re.sub(r"[-_.]+", "-", name[0]).lower()
        # Review these candidates manually. The names alone are not licenses.
        notices = [n for n in names if not n.endswith("/") and (
            re.search(r"(^|/)(licen[cs]es?|copying|notice|copyright|authors?)([._/-]|$)", n, re.I)
            # Some resources prefix the notice name with a component name,
            # e.g. font-family-copying.txt or font-family-license.txt.
            or re.search(r"[._-](licen[cs]es?|copying|notice|copyright)([._-]|$)",
                         PurePosixPath(n).name, re.I))]
        native = [n for n in names if not n.endswith("/") and (
            PurePosixPath(n).suffix.lower() in NATIVE_SUFFIXES or ".so." in n.lower())]
        return {
            "name": normalized, "version": str(version[0]), "filename": path.name,
            "bytes": path.stat().st_size, "sha256": digest(path),
            "requires_python": str(msg.get("Requires-Python", "")),
            "requires_dist": [str(v) for v in msg.get_all("Requires-Dist", [])],
            "license_expression": str(msg.get("License-Expression", "")),
            "metadata_license": str(msg.get("License", "")),
            "license_file_fields": [str(v) for v in msg.get_all("License-File", [])],
            "notice_member_candidates": sorted(notices),
            "native_member_candidates": sorted(native),
        }


def record(wheelhouse: Path, requirements: Path) -> tuple[str, dict]:
    if not wheelhouse.is_dir() or not requirements.is_file():
        raise ValueError("Wheelhouse and input requirements must exist")
    paths = sorted(wheelhouse.iterdir(), key=lambda p: p.name.casefold())
    if not paths or any(p.is_symlink() or not p.is_file() or p.suffix != ".whl" for p in paths):
        raise ValueError("Use a fresh nonempty directory containing only regular .whl files")
    records = sorted((wheel_record(p) for p in paths), key=lambda r: r["name"])
    if len({r["name"] for r in records}) != len(records):
        raise ValueError("Expected exactly one wheel per normalized distribution name")
    lock = "# Exact recorded wheel candidates; validate offline install and pip check.\n"
    lock += "".join(f'{r["name"]}=={r["version"]} --hash=sha256:{r["sha256"]}\n' for r in records)
    return lock, {"requirements_sha256": digest(requirements), "wheels": records}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheelhouse", type=Path)
    parser.add_argument("requirements", type=Path)
    parser.add_argument("output", type=Path, help="New evidence directory, outside wheelhouse")
    args = parser.parse_args()
    if args.wheelhouse.resolve() in (args.output.resolve(), *args.output.resolve().parents):
        parser.error("Output must be outside wheelhouse")
    lock, inventory = record(args.wheelhouse, args.requirements)
    args.output.mkdir(parents=False, exist_ok=False)
    (args.output / "requirements.lock.txt").write_text(lock, encoding="utf-8", newline="\n")
    (args.output / "wheel-inventory.json").write_text(
        json.dumps(inventory, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
