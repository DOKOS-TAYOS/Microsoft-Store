"""Verify a public OpenBLAS tar archive against an immutable Git tree (no extraction)."""

from __future__ import annotations

import argparse
import hashlib
import json
import tarfile
from pathlib import Path, PurePosixPath


def git_hash(kind: str, data: bytes) -> str:
    return hashlib.sha1(
        f"{kind} {len(data)}\0".encode() + data, usedforsecurity=False
    ).hexdigest()


def inspect(path: Path, commit: str, tree: str, wrapper: dict | None = None) -> dict:
    prefix = "openblas-libs-" if wrapper else "OpenBLAS-"
    expected = (
        {r["path"]: r for r in wrapper["entries"] if r["type"] == "blob"}
        if wrapper
        else {}
    )
    if wrapper and (wrapper["commit"] != commit or wrapper["tree"] != tree):
        raise ValueError("Wrapper roster does not match selected immutable identity")
    normalized = []
    roster = {}
    trees = {}
    notices = []
    with tarfile.open(path, "r:gz") as archive:
        for member in archive:
            parts = PurePosixPath(member.name).parts
            if (
                not parts
                or parts[0] != f"{prefix}{commit}"
                or ".." in parts
                or PurePosixPath(member.name).is_absolute()
                or "\\" in member.name
            ):
                raise ValueError(f"Unsafe/unexpected member: {member.name}")
            if member.isdir():
                continue
            if not member.isfile() or len(parts) < 2:
                raise ValueError("Unexpected archive member type")
            relative = "/".join(parts[1:])
            if relative in roster:
                raise ValueError(f"Duplicate source file: {relative}")
            with archive.extractfile(member) as stream:
                data = stream.read()
            if len(data) != member.size:
                raise ValueError("Incorrect member size")
            mode = "100755" if member.mode & 0o111 else "100644"
            blob = git_hash("blob", data)
            if wrapper:
                row = expected[relative]
                if row["mode"] != mode:
                    raise ValueError(f"Unexpected mode: {relative}")
                if row["sha"] != blob:
                    alternate = data.replace(b"\r\n", b"\n")
                    if git_hash("blob", alternate) != row["sha"]:
                        raise ValueError(f"Unexpected wrapper bytes: {relative}")
                    normalized.append(
                        {
                            "path": relative,
                            "archive_sha256": hashlib.sha256(data).hexdigest(),
                            "raw_git_blob": row["sha"],
                            "transform": "CRLF to LF",
                        }
                    )
                    data = alternate
                    blob = row["sha"]
            parent, name = (
                relative.rsplit("/", 1) if "/" in relative else ("", relative)
            )
            trees.setdefault(parent, {})[name] = (mode, blob)
            roster[relative] = {
                "mode": mode,
                "blob": blob,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
            if name.lower().startswith(("license", "copying", "notice", "copyright")):
                notices.append({"path": relative, **roster[relative]})
    gitlinks = []
    if wrapper:
        if set(roster) != set(expected):
            raise ValueError("Incomplete wrapper source archive")
        for row in wrapper["entries"]:
            if row["type"] == "commit":
                parent, name = (
                    row["path"].rsplit("/", 1)
                    if "/" in row["path"]
                    else ("", row["path"])
                )
                if row["mode"] != "160000" or name in trees.setdefault(parent, {}):
                    raise ValueError("Unexpected submodule entry")
                trees[parent][name] = ("160000", row["sha"])
                gitlinks.append(row)
    for parent in sorted(trees, key=lambda x: -len(x.split("/")) if x else 1):
        # Create intermediate dirs if archive contains no direct files there.
        grand = parent
        while grand:
            grand, _ = grand.rsplit("/", 1) if "/" in grand else ("", grand)
            trees.setdefault(grand, {})
    for parent in sorted(trees, key=lambda x: -(x.count("/") + 1) if x else 0):
        entries = trees[parent]
        data = b"".join(
            mode.encode() + b" " + name.encode("utf-8") + b"\0" + bytes.fromhex(sha)
            for name, (mode, sha) in sorted(
                entries.items(),
                key=lambda x: (x[0] + ("/" if x[1][0] == "40000" else "")).encode(
                    "utf-8"
                ),
            )
        )
        digest = git_hash("tree", data)
        if parent:
            grand, name = parent.rsplit("/", 1) if "/" in parent else ("", parent)
            if name in trees[grand]:
                raise ValueError("Tree/file collision")
            trees[grand][name] = ("40000", digest)
        else:
            actual_tree = digest
    if actual_tree != tree:
        raise ValueError(f"Source tree differs: {actual_tree} != {tree}")
    encoded = json.dumps(
        roster, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode()
    return {
        "commit": commit,
        "git_tree": tree,
        "archive_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "archive_bytes": path.stat().st_size,
        "files": len(roster),
        "subtrees": len(trees) - 1,
        "uncompressed_bytes": sum(row["bytes"] for row in roster.values()),
        "member_roster_sha256": hashlib.sha256(encoded).hexdigest(),
        "notice_candidates": sorted(notices, key=lambda row: row["path"]),
        "gitlinks": gitlinks,
        "documented_archive_line_ending_transforms": normalized,
        "scope": "exact public source tree verified, not original linked-object identity, toolchain, build or rights clearance",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--tree", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--wrapper-roster", type=Path)
    args = parser.parse_args()
    result = inspect(
        args.archive,
        args.commit,
        args.tree,
        json.loads(args.wrapper_roster.read_text(encoding="utf-8"))
        if args.wrapper_roster
        else None,
    )
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(result, file, indent=2)
        file.write("\n")
