"""Diagnostic frozen inventory only: no binary retention or license clearance."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import struct
import subprocess
from importlib.metadata import distributions


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def lock_entries(path):
    entries = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        match = re.fullmatch(r"([a-z0-9-]+)==([^\s]+) --hash=sha256:([a-f0-9]{64})", line)
        if not match or match[1] in entries:
            raise ValueError(f"Unexpected lock line: {line}")
        entries[match[1]] = (match[2], match[3])
    if not entries:
        raise ValueError("Empty lock")
    return entries


def check_tools(runtime, tools, output):
    entries = lock_entries(runtime)
    tool_entries = lock_entries(tools)
    for name in entries.keys() & tool_entries.keys():
        if entries[name] != tool_entries[name]:
            raise ValueError(f"Build tool changed locked wheel: {name}")
    expected = entries | tool_entries
    if tool_entries.get("pyinstaller", (None,))[0] != "6.22.3":
        raise ValueError("Unexpected freezer")
    actual = {}
    for dist in distributions():
        name = re.sub(r"[-_.]+", "-", dist.metadata["Name"]).lower()
        if name in actual:
            raise ValueError(f"Duplicate installed distribution: {name}")
        actual[name] = dist.version
    if set(actual) - set(expected) - {"pip"} or any(actual.get(n) != v for n, (v, _) in expected.items()):
        raise ValueError("Installed runtime/tool versions differ from exact locks")
    output.write_text(json.dumps({"installed": actual, "runtime_count": len(entries),
                                 "tool_count": len(tool_entries)}, indent=2) + "\n", encoding="utf-8")


def prepare_resources(root):
    # Checkout can apply CRLF conversion on Windows. The diagnostic and freeze
    # consume the exact selected Git blob bytes instead. Reject other changes.
    from probe import RESOURCE_BLOBS, resource_blob
    paths = ("src/data/contacts.json", "src/locales/en.json", "src/locales/es.json",
             "images/TransTools_logo.png")
    for rel in paths:
        path = root / rel
        blob = subprocess.check_output(["git", "-C", str(root), "show", f"HEAD:{rel}"])
        current = path.read_bytes()
        if current != blob and (path.suffix != ".json" or current.replace(b"\r\n", b"\n") != blob):
            raise ValueError(f"Unexpected checkout difference: {rel}")
        if current != blob:
            path.write_bytes(blob)
            print(f"Restored exact Git blob line endings: {rel}")
        if resource_blob(path) != RESOURCE_BLOBS[path.name]:
            raise ValueError(f"Unexpected Git blob: {rel}")


def machine(path):
    with path.open("rb") as f:
        if f.read(2) != b"MZ":
            return "not-pe"
        f.seek(60)
        offset = struct.unpack("<I", f.read(4))[0]
        f.seek(offset)
        if f.read(4) != b"PE\0\0":
            return "not-pe"
        code = struct.unpack("<H", f.read(2))[0]
    return {0x8664: "x64", 0x14C: "x86", 0xAA64: "arm64"}.get(code, hex(code))


def inventory(root, entry, output):
    files = []
    for path in sorted(root.rglob("*"), key=lambda p: p.as_posix().lower()):
        info = path.lstat()
        if path.is_symlink() or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Unexpected link/reparse point in payload")
        if path.is_dir():
            continue
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("Unexpected non-regular payload file")
        item = {"path": path.relative_to(root).as_posix(), "bytes": info.st_size, "sha256": sha(path)}
        if path.suffix.lower() in {".exe", ".dll", ".pyd"}:
            item["machine"] = machine(path)
        files.append(item)
    by_path = {x["path"]: x for x in files}
    if len(by_path) != len({p.lower() for p in by_path}):
        raise ValueError("Case collision")
    if by_path.get(entry, {}).get("machine") != "x64":
        raise ValueError("Missing x64 entry")
    for resource in ("images/TransTools_logo.png", "_internal/data/contacts.json",
                     "_internal/locales/en.json", "_internal/locales/es.json"):
        if resource not in by_path:
            raise ValueError(f"Resource missing: {resource}")
    output.write_text(json.dumps({"entry": entry, "file_count": len(files), "files": files}, indent=2)
                      + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    env = sub.add_parser("environment")
    env.add_argument("runtime", type=Path)
    env.add_argument("tools", type=Path)
    env.add_argument("output", type=Path)
    payload = sub.add_parser("inventory")
    payload.add_argument("root", type=Path)
    payload.add_argument("entry")
    payload.add_argument("output", type=Path)
    resources = sub.add_parser("prepare-resources")
    resources.add_argument("root", type=Path)
    args = parser.parse_args()
    if args.command == "environment":
        check_tools(args.runtime, args.tools, args.output)
    elif args.command == "inventory":
        inventory(args.root, args.entry, args.output)
    else:
        prepare_resources(args.root)
