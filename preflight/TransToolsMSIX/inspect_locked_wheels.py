"""Passive hash and text-notice inspection of previously locked wheels.

No dependency resolution, installation, extraction to the host, or binary execution.
This is not a legal determination or the eventual frozen package inventory.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from record_wheelhouse import record


def member_hash(archive: ZipFile, name: str) -> str:
    with archive.open(name) as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def machine(archive: ZipFile, name: str) -> str:
    with archive.open(name) as stream:
        head = stream.read(1024 * 1024)
    if head.startswith(b"!<arch>\n"):
        return "archive"
    if head.startswith(b"MZ") and len(head) >= 64:
        offset = int.from_bytes(head[60:64], "little")
        if offset + 6 <= len(head) and head[offset:offset + 4] == b"PE\0\0":
            return f"PE-0x{int.from_bytes(head[offset+4:offset+6], 'little'):04x}"
    return "other-or-unidentified"


def inspect(wheelhouse: Path, requirements: Path, lock: Path) -> dict:
    generated, inventory = record(wheelhouse, requirements)
    if generated.encode("utf-8") != lock.read_bytes():
        raise ValueError("Wheelhouse does not exactly match the retained SHA-256 lock")
    result = []
    for item in inventory["wheels"]:
        notices, native = [], []
        with ZipFile(wheelhouse / item["filename"]) as archive:
            for name in item["notice_member_candidates"]:
                info = archive.getinfo(name)
                notice = {"member": name, "bytes": info.file_size, "sha256": member_hash(archive, name)}
                if info.file_size <= 4 * 1024 * 1024:
                    raw = archive.read(name)
                    try:
                        decoded = raw.decode("utf-8")
                        if "\x00" not in decoded:
                            notice["utf8_text"] = decoded
                        else:
                            notice["review"] = "NUL-containing; text not exported"
                    except UnicodeDecodeError:
                        notice["review"] = "Not UTF-8; content not exported"
                else:
                    notice["review"] = "Exceeds notice text limit; content not exported"
                notices.append(notice)
            for name in item["native_member_candidates"]:
                native.append({"member": name, "bytes": archive.getinfo(name).file_size,
                               "sha256": member_hash(archive, name), "format": machine(archive, name)})
        result.append({"name": item["name"], "version": item["version"],
                       "wheel_sha256": item["sha256"], "notices": notices, "native": native})
    return {"requirements_sha256": inventory["requirements_sha256"],
            "lock_sha256": hashlib.sha256(lock.read_bytes()).hexdigest(), "wheels": result}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wheelhouse", type=Path)
    parser.add_argument("requirements", type=Path, help="Original reviewed runtime requirements")
    parser.add_argument("lock", type=Path)
    parser.add_argument("report", type=Path, help="New JSON outside the wheelhouse")
    args = parser.parse_args()
    if args.wheelhouse.resolve() in args.report.resolve().parents:
        parser.error("Report must be outside wheelhouse")
    result = inspect(args.wheelhouse, args.requirements, args.lock)
    with args.report.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    print(f"Inspected {len(result['wheels'])} exact locked wheels; text evidence only.")


if __name__ == "__main__":
    main()
