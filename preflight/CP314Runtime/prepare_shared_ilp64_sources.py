"""Private, source-only retention for the unchanged NumPy OpenBLAS ILP64 DLL.

Reuse exact local Git objects and optionally an existing pair of canonical
raw-blob TARs. No fetch, checkout, compilation, package edits or publication.
This receipt does not establish licensing sufficiency or actual source delivery.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from prepare_tt_exact_source_archives import (
    file_sha, need, plain_root, readback, sha, tree_rows, write_archive,
)

PINS = {
    "openblas-ilp64-source": (
        "1ad90fb122f1e5d06646c40d807c7d48f38f7d9b",
        "e7f527d234c6d020962007ecf039ea72203a569f", 12622, 186026368,
    ),
    "openblas-ilp64-recipe": (
        "596ed7c42625e6a85b03cd1112b019d2e4c4b350",
        "c2ef989a093a65b0d1907486348299487cbf139f", 49, 2205911,
    ),
}
DLL_SHA256 = "4e39871015dc1470c682dc512497ee22cc0dd189fc35aac1d6767605843f2a7a"
NOTICE_SHA256 = "7317b3a9eb806cc83a0cc6b1c7c2fbe6018eed556daa9996e6e3a727a2a5bfbe"


def checked_file(path):
    path = path.absolute()
    parent = plain_root(path.parent)
    need(not path.is_symlink() and path.is_file(), "Missing or linked retained TAR")
    return parent / path.name


def prepare(roots, out, existing=None):
    need(set(roots) == set(PINS), "Both exact Git repositories required")
    roots = {kind: plain_root(root) for kind, root in roots.items()}
    out = plain_root(out, False)
    hub = Path(__file__).resolve().parents[2]
    need(all(not out.is_relative_to(r) and not r.is_relative_to(out)
             for r in (*roots.values(), hub)), "Separate private output required")
    if existing is not None:
        need(set(existing) == set(PINS), "Both existing TARs required")
        existing = {name: checked_file(path) for name, path in existing.items()}
        need(len(set(existing.values())) == len(PINS), "Distinct retained TARs required")

    selected = {}
    for name, (commit, tree, count, size) in PINS.items():
        link = PINS["openblas-ilp64-source"][0] if name.endswith("-recipe") else None
        rows, links = tree_rows(roots[name], commit, tree, link)
        need(len(rows) == count, "Exact ILP64 file count differs")
        selected[name] = commit, tree, size, rows, links

    out.mkdir()
    receipts = []
    for name, (commit, tree, size, rows, links) in selected.items():
        if existing is None:
            record = write_archive(roots[name], rows, out / (name + ".tar"))
        else:
            archive = existing[name]
            need(archive.stat().st_size <= 512 * 1024**2, "Retained TAR exceeds size bound")
            total = readback(archive, rows)
            record = {
                "archive": archive.name, "bytes": archive.stat().st_size,
                "sha256": file_sha(archive), "file_count": len(rows),
                "unpacked_bytes": total,
                "source_member_manifest_sha256": sha(b"".join(
                    f"{oid}\t{path}\n".encode() for path, oid, _ in rows
                )),
            }
        need(record["unpacked_bytes"] == size, "Exact ILP64 blob size differs")
        receipts.append({"component": name, "commit": commit, "tree": tree,
                         "gitlinks": links, **record})

    result = {
        "status": "exact-blob-readback-pass",
        "mode": "verified-existing" if existing is not None else "created",
        "applies_to_dll_sha256": DLL_SHA256,
        "wheel_notice_sha256": NOTICE_SHA256,
        "archives": receipts,
        "scope": "Private source/recipe retention only; original linker map, "
                 "exception coverage, other toolchain materials, recipient delivery "
                 "and redistribution approval are not established by this receipt.",
    }
    with (out / "shared-ilp64-source-receipt.json").open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-git", type=Path, required=True)
    parser.add_argument("--recipe-git", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--existing-source-tar", type=Path)
    parser.add_argument("--existing-recipe-tar", type=Path)
    parser.add_argument("--confirm-private-source-retention", action="store_true")
    args = parser.parse_args()
    need(args.confirm_private_source_retention, "Explicit private retention required")
    need(bool(args.existing_source_tar) == bool(args.existing_recipe_tar), "Supply both existing TARs or neither")
    source, recipe = PINS
    existing = ({source: args.existing_source_tar, recipe: args.existing_recipe_tar}
                if args.existing_source_tar else None)
    print(json.dumps(prepare({source: args.source_git, recipe: args.recipe_git},
                             args.output, existing), indent=2))


if __name__ == "__main__":
    main()
