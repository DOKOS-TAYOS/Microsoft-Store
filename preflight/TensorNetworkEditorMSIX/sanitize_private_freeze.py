"""Derive a private TNE freeze without its local installation-origin metadata.

Only the confirmed non-editable local direct_url.json and its validated RECORD
row are omitted. No rebuild, source/venv mutation, signing, packaging or approval.
The original tree and inventory are reverified; the new digest requires review.
"""
from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import io
import json
import re
import shutil
from pathlib import Path, PureWindowsPath
from typing import Any
from urllib.parse import unquote, urlsplit

from prepare_msix import (
    _unique_json,
    read_reviewed_inventory,
    require_no_install_origin,
    sha,
    verify_tree,
)

DIST_INFO = "tensor_network_editor-1.1.1.dist-info"
ORIGIN = f"_internal/{DIST_INFO}/direct_url.json"
RECORD = f"_internal/{DIST_INFO}/RECORD"
ORIGIN_ROW = f"{DIST_INFO}/direct_url.json"
MAX_ORIGIN_BYTES = 16 * 1024
MAX_RECORD_BYTES = 4 * 1024**2


def checked_local_origin(raw: bytes) -> None:
    """Accept only the narrowly reviewed local, non-editable directory origin.

    Never return, print or reconstruct the private path as a filesystem path.
    Unexpected metadata shapes require a new review, not a guessed rewrite.
    """
    try:
        if not 0 < len(raw) <= MAX_ORIGIN_BYTES:
            raise ValueError
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_json)
        if not isinstance(data, dict) or set(data) != {"url", "dir_info"}:
            raise ValueError
        url, info = data["url"], data["dir_info"]
        if (
            not isinstance(url, str)
            or any(ord(char) < 32 or ord(char) == 127 for char in url)
            or not isinstance(info, dict)
            or set(info) - {"editable"}
            or info.get("editable", False) is not False
        ):
            raise ValueError
        parts = urlsplit(url)
        decoded = unquote(parts.path, errors="strict")
        if (
            parts.scheme != "file"
            or parts.netloc not in {"", "localhost"}
            or "?" in url or "#" in url or parts.query or parts.fragment
            or not re.match(r"^/[A-Za-z]:/", decoded)
            or not PureWindowsPath(decoded[1:]).is_absolute()
            or any(ord(char) < 32 or char == "\\" for char in decoded)
        ):
            raise ValueError
    except (ValueError, UnicodeError, RecursionError):
        raise ValueError("Unexpected installation origin; stop for separate review.") from None


def remove_origin_record(raw: bytes, origin: bytes) -> tuple[bytes, int]:
    """Remove exactly one checked CSV row, preserving every other original byte."""
    try:
        if not 0 < len(raw) <= MAX_RECORD_BYTES:
            raise ValueError
        rows = list(csv.reader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True))
        lines = raw.splitlines(keepends=True)
        if len(rows) != len(lines):
            raise ValueError
        names: set[str] = set()
        found: int | None = None
        record_self = f"{DIST_INFO}/RECORD"
        for index, (row, line) in enumerate(zip(rows, lines, strict=True)):
            # pip's installed RECORD is one CSV record per physical line here.
            if (
                len(row) != 3 or not row[0]
                or row[0].casefold() in names
                or list(csv.reader([line.decode("utf-8")], strict=True)) != [row]
            ):
                raise ValueError
            names.add(row[0].casefold())
            if row[0].casefold() == record_self.casefold() and row != [record_self, "", ""]:
                raise ValueError
            if row[0].casefold() == ORIGIN_ROW.casefold():
                expected_hash = "sha256=" + base64.urlsafe_b64encode(
                    hashlib.sha256(origin).digest()
                ).rstrip(b"=").decode("ascii")
                if row != [ORIGIN_ROW, expected_hash, str(len(origin))]:
                    raise ValueError
                found = index
        if found is None or record_self.casefold() not in names:
            raise ValueError
        cleaned = b"".join(line for index, line in enumerate(lines) if index != found)
        return cleaned, len(rows) - 1
    except (ValueError, UnicodeError, csv.Error):
        raise ValueError("Unexpected RECORD origin row or CSV; stop for separate review.") from None


def _bounded_checked_bytes(
    root: Path, expected: dict[str, dict[str, Any]], name: str, limit: int,
) -> bytes:
    row = expected[name]
    if not 0 < row["bytes"] <= limit:
        raise ValueError("Unexpected metadata size.")
    with (root / name).open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) != row["bytes"] or hashlib.sha256(raw).hexdigest() != row["sha256"]:
        raise ValueError("Original metadata no longer matches the specified inventory.")
    return raw


def derive(
    frozen: Path, inventory: Path, digest: str, work: Path,
) -> dict[str, Any]:
    """Create a separate sanitized tree and text evidence; no digest adoption.

    Caller must close all writers and keep both trees private. No protection
    changes or executable launch. An unsuccessful derivation may leave a
    partial new workspace: do not use it as an approved freeze.
    """
    if frozen.is_symlink() or frozen.is_junction() or not frozen.is_dir():
        raise ValueError("Unsafe original frozen directory.")
    frozen = frozen.resolve(strict=True)
    if inventory.is_symlink() or inventory.is_junction() or not inventory.is_file():
        raise ValueError("Unsafe original inventory.")
    inventory = inventory.resolve(strict=True)
    if work.exists() or work.is_symlink() or work.is_junction():
        raise ValueError("Derivation workspace must be absent.")
    work = work.parent.resolve(strict=True) / work.name
    if (
        work.is_relative_to(frozen) or frozen.is_relative_to(work)
        or inventory.is_relative_to(frozen) or inventory.is_relative_to(work)
        or work.is_relative_to(inventory)
    ):
        raise ValueError("Original tree, inventory and new workspace must be separate.")
    expected = read_reviewed_inventory(inventory, digest)
    origins = {
        name for name in expected if name.rsplit("/", 1)[-1].casefold() == "direct_url.json"
    }
    if origins != {ORIGIN} or RECORD not in expected:
        raise ValueError("Exact reviewed TNE origin and RECORD required; no guessing.")
    verify_tree(frozen, expected)
    origin = _bounded_checked_bytes(frozen, expected, ORIGIN, MAX_ORIGIN_BYTES)
    checked_local_origin(origin)
    record = _bounded_checked_bytes(frozen, expected, RECORD, MAX_RECORD_BYTES)
    cleaned, remaining_rows = remove_origin_record(record, origin)
    derived_expected = {
        name: row for name, row in expected.items() if name not in {ORIGIN, RECORD}
    }
    derived_expected[RECORD] = {
        "path": RECORD,
        "bytes": len(cleaned),
        "sha256": hashlib.sha256(cleaned).hexdigest(),
    }
    require_no_install_origin(derived_expected)

    # No copy of the private origin is placed in the derived workspace.
    work.mkdir(exist_ok=False)
    derived = work / "frozen"
    derived.mkdir()
    for name in sorted(derived_expected):
        target = derived / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if name == RECORD:
            with target.open("xb") as stream:
                stream.write(cleaned)
        else:
            source = frozen / name
            if source.is_symlink() or source.is_junction() or not source.is_file():
                raise ValueError("Original file changed; preserve both workspaces.")
            shutil.copy2(source, target, follow_symlinks=False)
    verify_tree(derived, derived_expected)
    verify_tree(frozen, expected)
    if sha(inventory) != digest:
        raise ValueError("Original inventory changed; preserve both workspaces.")

    # Canonical LF JSON independent of the builder's platform newline mode.
    rows = [derived_expected[name] for name in sorted(derived_expected)]
    raw = (json.dumps(rows, indent=2, sort_keys=True) + "\n").encode("utf-8")
    new_digest = hashlib.sha256(raw).hexdigest()
    new_inventory = work / "derived-inventory.json"
    with new_inventory.open("xb") as stream:
        stream.write(raw)
    verified = read_reviewed_inventory(new_inventory, new_digest)
    if verified != derived_expected:
        raise ValueError("Derived inventory could not be verified.")
    report = {
        "status": "derived-review-required",
        "original_inventory_sha256": digest,
        "derived_inventory_sha256": new_digest,
        "original_files": len(expected),
        "derived_files": len(rows),
        "original_bytes": sum(row["bytes"] for row in expected.values()),
        "derived_bytes": sum(row["bytes"] for row in rows),
        "unchanged_files": len(expected) - 2,
        "removed": expected[ORIGIN],
        "modified": {"before": expected[RECORD], "after": derived_expected[RECORD]},
        "record_rows_before": remaining_rows + 1,
        "record_rows_after": remaining_rows,
        "original_reverified": True,
        "derived_tree_verified": True,
        "actual_startup": "pending",
        "pack_digest_selected": False,
        "msix_created": False,
        "distribution_approved": False,
    }
    with (work / "sanitization.json").open("xb") as stream:
        stream.write((json.dumps(report, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frozen", required=True, type=Path)
    parser.add_argument("--inventory", required=True, type=Path)
    parser.add_argument("--inventory-sha256", required=True)
    parser.add_argument("--work", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = derive(args.frozen, args.inventory, args.inventory_sha256, args.work)
    except (OSError, ValueError, UnicodeError, RecursionError):
        # Do not log any raw private origin, content or filesystem path.
        raise SystemExit("Derivation refused; retain original and report sanitized checks.") from None
    print("Private derived freeze verified; SHA256=" + result["derived_inventory_sha256"])
    print("Review required. No package generated or digest selected for packing.")


if __name__ == "__main__":
    main()
