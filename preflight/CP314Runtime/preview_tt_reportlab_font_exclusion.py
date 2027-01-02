"""Prepare a private, test-only copy of step-42 TT without optional ReportLab fonts.

Default: predict only from the pinned inventory. No live installation, source,
raw, or baseline changes. No launch, freeze, native build, pack, or rights approval.
A separate functional review must decide whether this exclusion is acceptable.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

from derive_tne import inventory_digest, require, sha
from stage_tt_retained_native import inventory, link, read_pinned, verify_tree

BASE_FILE_SHA = "d7b29ad23cf9c70c6474b555351a6872c96440fdf19491cceeccff41908b25b5"
BASE_DIGEST = "c0c9d8e325f0bd427aa15232955aedf701db04012acc04535a8ecdfb95049850"
REMOVE_DIGEST = "79f7815e69e7db99af6f6db27b72b9544b7ae62b6614851b687d3b5af479527c"
RESULT_DIGEST = "2c72af39071c66e7457e35dc294b867a017e768ba3bcd04f8666266bd6709341"
PREFIX = "_internal/reportlab/fonts/"


def project(base):
    require(len(base) == 1577 and inventory_digest(base) == BASE_DIGEST,
            "Not the reviewed step-42 native candidate")
    removed = {n: r for n, r in base.items() if n.startswith(PREFIX)}
    kept = {n: r for n, r in base.items() if n not in removed}
    require(len(removed) == 48 and sum(r["bytes"] for r in removed.values()) == 1837671
            and inventory_digest(removed) == REMOVE_DIGEST,
            "Unexpected optional fonts roster")
    require(len(kept) == 1529 and sum(r["bytes"] for r in kept.values()) == 343728561
            and inventory_digest(kept) == RESULT_DIGEST,
            "Unexpected retained projection")
    return removed, kept


def safe_root(path, *, existing):
    # Reject junction/symlink ancestors before resolving any caller paths.
    p = path.absolute()
    require(not any(link(a) for a in (p, *p.parents)), "Linked input/output root")
    if existing:
        require(p.is_dir(), "Missing native candidate")
        return p.resolve(strict=True)
    require(not p.exists() and p.parent.is_dir(), "Use a fresh output directory")
    return p.parent.resolve(strict=True) / p.name


def write_test_copy(source, output, base, kept):
    src = safe_root(source, existing=True)
    dst = safe_root(output, existing=False)
    hub = Path(__file__).resolve().parents[2]
    require(not dst.is_relative_to(src) and not src.is_relative_to(dst)
            and not dst.is_relative_to(hub) and not hub.is_relative_to(dst),
            "Output must be disjoint from the retained candidate and hub")
    verify_tree(src, base)
    require(not dst.exists(), "Output already exists")
    dst.mkdir()
    # Copy only allowed files; never unlink anything from the baseline.
    payload = dst / "payload"
    payload.mkdir()
    for name in sorted(kept):
        src_file, dest_file = src / name, payload / name
        require(not any(link(a) for a in (src_file, *src_file.parents)), "Linked source file")
        dest_file.parent.mkdir(parents=True, exist_ok=True)
        with src_file.open("rb") as inp, dest_file.open("xb") as out:
            shutil.copyfileobj(inp, out, length=1024 * 1024)
    verify_tree(payload, kept)
    verify_tree(src, base)
    raw = (json.dumps(sorted(kept.values(), key=lambda r: r["path"]), indent=2) + "\n").encode()
    (dst / "test-inventory.json").write_bytes(raw)
    return sha(raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path, required=True)
    parser.add_argument("--native-payload", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--confirm-private-test-copy", action="store_true")
    args = parser.parse_args()
    base = inventory(read_pinned(args.inventory, BASE_FILE_SHA))
    removed, kept = project(base)
    report = {"scope": "Test-only projection; no functional or distribution approval",
              "base_digest": BASE_DIGEST, "removed_digest": REMOVE_DIGEST,
              "removed_files": len(removed), "removed_bytes": sum(r["bytes"] for r in removed.values()),
              "retained_files": len(kept), "retained_bytes": sum(r["bytes"] for r in kept.values()),
              "retained_digest": RESULT_DIGEST, "materialized": False}
    if args.confirm_private_test_copy:
        require(sys.platform == "win32" and sys.version_info[:3] == (3, 14, 11) and sys.maxsize > 2**32,
                "Use the reviewed CP314 Windows x64 environment")
        require(args.native_payload and args.output, "Missing private-copy inputs")
        report["inventory_file_sha256"] = write_test_copy(args.native_payload, args.output, base, kept)
        report["materialized"] = True
        (args.output / "projection-result.json").write_text(json.dumps(report, indent=2) + "\n",
                                                            encoding="utf-8", newline="\n")
    else:
        require(args.native_payload is None and args.output is None,
                "Explicit confirmation required to materialize the private copy")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
