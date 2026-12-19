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


PORTAUDIO_NAME = "libportaudio64bit.dll"
PORTAUDIO_SHA256 = "ec080194f01e4095c7fb43dbd7ed05af922c5b34295056a9ff56782741d65481"
PORTAUDIO_VARIANTS = {
    "libportaudio32bit-asio.dll",
    "libportaudio32bit.dll",
    "libportaudio64bit-asio.dll",
    PORTAUDIO_NAME,
    "libportaudioarm64-asio.dll",
    "libportaudioarm64.dll",
}


def sha(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def lock_entries(path: Path) -> dict[str, tuple[str, str]]:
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


def check_tools(runtime: Path, tools: Path, output: Path) -> None:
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


def prepare_resources(root: Path) -> None:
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


def machine(path: Path) -> str:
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


def prune_portaudio(root: Path, output: Path) -> None:
    """Keep the exact x64 non-ASIO PortAudio wheel member in a frozen tree."""
    roots = [
        path
        for path in root.rglob("portaudio-binaries")
        if path.is_dir() and path.parent.name == "_sounddevice_data"
    ]
    if len(roots) != 1:
        raise ValueError(f"Expected one bundled PortAudio directory, found {len(roots)}")

    directory = roots[0]
    dlls = {path.name: path for path in directory.glob("libportaudio*.dll")}
    if set(dlls) != PORTAUDIO_VARIANTS:
        raise ValueError(f"Unexpected PortAudio DLL variants: {sorted(dlls)}")

    selected = dlls[PORTAUDIO_NAME]
    if sha(selected) != PORTAUDIO_SHA256:
        raise ValueError("The selected PortAudio DLL does not match the reviewed x64 non-ASIO wheel member")

    removed = []
    for path in directory.iterdir():
        if path.name.startswith("libportaudio") and path != selected:
            if not path.is_file() or path.is_symlink():
                raise ValueError(f"Unexpected PortAudio package entry: {path.name}")
            removed.append({"name": path.name, "bytes": path.stat().st_size, "sha256": sha(path)})
            path.unlink()

    output.write_text(
        json.dumps(
            {
                "kept": {"name": PORTAUDIO_NAME, "bytes": selected.stat().st_size, "sha256": sha(selected)},
                "removed": sorted(removed, key=lambda item: item["name"]),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def inventory(root: Path, entry: str, output: Path) -> None:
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
        machine_type = machine(path)
        if machine_type != "not-pe" or path.suffix.lower() in {".exe", ".dll", ".pyd"}:
            item["machine"] = machine_type
        files.append(item)
    by_path = {x["path"]: x for x in files}
    if len(by_path) != len({p.lower() for p in by_path}):
        raise ValueError("Case collision")
    if by_path.get(entry, {}).get("machine") != "x64":
        raise ValueError("Missing x64 entry")
    pe_files = [item for item in files if item.get("machine", "not-pe") != "not-pe"]
    non_x64 = [item for item in pe_files if item["machine"] != "x64"]
    if non_x64:
        raise ValueError(f"Non-x64 PE files remain: {non_x64}")
    portaudio_files = [item for item in files if Path(item["path"]).name.lower().startswith("libportaudio")]
    expected_portaudio_path = f"_sounddevice_data/portaudio-binaries/{PORTAUDIO_NAME}"
    selected_portaudio = [item for item in portaudio_files if item["path"].endswith(expected_portaudio_path)]
    if len(portaudio_files) != 1 or len(selected_portaudio) != 1:
        raise ValueError(f"Unexpected PortAudio payload: {portaudio_files}")
    if selected_portaudio[0]["sha256"] != PORTAUDIO_SHA256 or selected_portaudio[0].get("machine") != "x64":
        raise ValueError("Frozen PortAudio payload is not the reviewed x64 non-ASIO DLL")
    for resource in ("images/TransTools_logo.png", "_internal/data/contacts.json",
                     "_internal/locales/en.json", "_internal/locales/es.json"):
        if resource not in by_path:
            raise ValueError(f"Resource missing: {resource}")
    output.write_text(json.dumps({"entry": entry, "file_count": len(files), "pe_count": len(pe_files),
                                 "pe_architectures": {"x64": len(pe_files)}, "portaudio": selected_portaudio[0],
                                 "files": files}, indent=2) + "\n", encoding="utf-8")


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
    portaudio = sub.add_parser("prune-portaudio")
    portaudio.add_argument("root", type=Path)
    portaudio.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "environment":
        check_tools(args.runtime, args.tools, args.output)
    elif args.command == "inventory":
        inventory(args.root, args.entry, args.output)
    elif args.command == "prepare-resources":
        prepare_resources(args.root)
    else:
        prune_portaudio(args.root, args.output)
