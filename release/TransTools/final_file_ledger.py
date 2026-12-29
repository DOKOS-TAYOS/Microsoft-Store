"""Dormant TransTools verifier: deterministic closed-file ledger.

Uses the existing TNE {path, bytes, sha256} row shape. A separate native graph
remains authoritative for PE scope. No candidate pins, package operations or
Windows compatibility claim. Ordinary default file streams only; no ADS
enumeration. Requires an isolated, non-concurrent private builder.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import stat
import unicodedata
from pathlib import Path
from typing import Any

SHA256 = re.compile(r"[a-f0-9]{64}\Z")
BAD_NAME = re.compile(r'[<>:"\\|?*\x00-\x1f]')
DEVICE = re.compile(r"(?:con|prn|aux|nul|conin\$|conout\$|com[1-9¹²³]|lpt[1-9¹²³])\Z", re.I)
MAX_FILES = 10000
MAX_LEDGER_BYTES = 16 * 1024**2
MAX_PATH_UNITS = 1024
MAX_PATH_DEPTH = 64
MAX_PATH_ENTRIES = MAX_FILES * 8
MAX_FILE_BYTES = 2**63 - 1
MAX_JSON_DEPTH = 64
MAX_JSON_NODES = 1_000_000
WINDOWS = os.name == "nt"


def relative_path(value: Any) -> str:
    """Strict slash-delimited relative path with conservative Windows name rules."""
    if type(value) is not str or not value or len(value) > MAX_PATH_UNITS:
        raise ValueError("Invalid relative path")
    parts = value.split("/")
    if len(parts) > MAX_PATH_DEPTH:
        raise ValueError("Relative path exceeds depth limit")
    for part in parts:
        if (
            part in {"", ".", ".."} or part.endswith((".", " "))
            or BAD_NAME.search(part)
            or any(unicodedata.category(char) in {"Cc", "Cf", "Cs"} or
                   ord(char) & 0xFFFF in (0xFFFE, 0xFFFF) for char in part)
            or DEVICE.fullmatch(part.split(".", 1)[0].rstrip(" "))
            or unicodedata.normalize("NFC", part) != part
            or len(part.encode("utf-16-le")) > 510
        ):
            raise ValueError(f"Unsafe Windows path component: {part!r}")
    if len(value.encode("utf-16-le")) // 2 > MAX_PATH_UNITS:
        raise ValueError("Relative path exceeds UTF-16 limit")
    return value


def collision_key(path: str) -> str:
    """Conservative Unicode collision key, not an NTFS case-table emulator."""
    return unicodedata.normalize("NFC", path.upper().casefold())


class PathRegistry:
    """Track files and directory spelling, not just leaf collisions."""

    def __init__(self) -> None:
        self.entries: dict[str, tuple[str, str]] = {}

    def add(self, path: str, kind: str) -> None:
        relative_path(path)
        if kind not in {"directory", "file"}:
            raise ValueError("Unknown path type")
        parts = path.split("/")
        for count in range(1, len(parts) + 1):
            prefix = "/".join(parts[:count])
            entry_kind = kind if count == len(parts) else "directory"
            key = collision_key(prefix)
            prior = self.entries.get(key)
            if prior is not None and (
                prior != (prefix, entry_kind) or entry_kind == "file"
            ):
                raise ValueError(f"Duplicate or conflicting path: {prefix!r}")
            self.entries[key] = (prefix, entry_kind)
            if len(self.entries) > MAX_PATH_ENTRIES:
                raise ValueError("Too many path entries")


def canonical_rows(rows: Any) -> list[dict[str, Any]]:
    if type(rows) is not list or not 1 <= len(rows) <= MAX_FILES:
        raise ValueError("Invalid ledger row count")
    paths = PathRegistry()
    result = []
    sizes: dict[str, int] = {}
    for row in rows:
        if type(row) is not dict or set(row) != {"path", "bytes", "sha256"}:
            raise ValueError("Invalid ledger row schema")
        path = relative_path(row["path"])
        if (type(row["bytes"]) is not int or not 0 <= row["bytes"] <= MAX_FILE_BYTES
                or type(row["sha256"]) is not str or not SHA256.fullmatch(row["sha256"])):
            raise ValueError(f"Invalid byte count or digest: {path!r}")
        if sizes.setdefault(row["sha256"], row["bytes"]) != row["bytes"]:
            raise ValueError(f"Conflicting size of one content digest: {path!r}")
        paths.add(path, "file")
        result.append(dict(row))
    return sorted(result, key=lambda row: row["path"])


def encode_ledger(rows: Any) -> bytes:
    raw = (json.dumps(canonical_rows(rows), sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    if len(raw) > MAX_LEDGER_BYTES:
        raise ValueError("Ledger is too large")
    return raw


def ledger_digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def unique_json(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key!r}")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> Any:
    raise ValueError(f"Nonfinite JSON constant: {value}")


def _finite_json_float(value: str) -> float:
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError("Nonfinite JSON number")
    return parsed


def read_pinned_json(raw: bytes, expected_sha256: str, *, label: str) -> Any:
    """Read bounded, exact-hash JSON without silently discarding duplicate keys."""
    if (type(raw) is not bytes or len(raw) > MAX_LEDGER_BYTES
            or type(expected_sha256) is not str or not SHA256.fullmatch(expected_sha256)
            or ledger_digest(raw) != expected_sha256):
        raise ValueError(f"{label} identity differs or exceeds bounds")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_json,
                           parse_constant=_reject_json_constant,
                           parse_float=_finite_json_float)
    except RecursionError as exc:
        raise ValueError(f"{label} exceeds JSON nesting bounds") from exc
    stack = [(value, 0)]
    visited = 0
    while stack:
        item, depth = stack.pop()
        visited += 1
        if depth > MAX_JSON_DEPTH or visited > MAX_JSON_NODES:
            raise ValueError(f"{label} exceeds JSON structure bounds")
        if type(item) in (dict, list):
            children = item.values() if type(item) is dict else item
            if len(children) + len(stack) + visited > MAX_JSON_NODES:
                raise ValueError(f"{label} exceeds JSON structure bounds")
            stack.extend((child, depth + 1) for child in children)
    return value


def read_ledger(raw: bytes, expected_sha256: str) -> list[dict[str, Any]]:
    rows = read_pinned_json(raw, expected_sha256, label="Ledger")
    if raw != encode_ledger(rows):
        raise ValueError("Ledger is not in canonical form")
    return canonical_rows(rows)


def safe_stat(path: Path, *, directory: bool) -> os.stat_result:
    info = path.lstat()
    reparse = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    if reparse or stat.S_ISLNK(info.st_mode) or not (
        stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode)
    ) or (not directory and info.st_nlink != 1):
        raise ValueError(f"Unsafe {'directory' if directory else 'file'}: {path}")
    return info


def file_identity(info: os.stat_result) -> tuple[int, int, int, int, int, int, int]:
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns, info.st_nlink)


def same_path_handle(path_info: os.stat_result, handle_info: os.stat_result) -> bool:
    """Compare equivalent fields across a path lookup and an open handle."""
    path_identity = file_identity(path_info)
    handle_identity = file_identity(handle_info)
    if not WINDOWS:
        return path_identity == handle_identity
    # CPython Windows path stat can expose creation time as ctime while fstat
    # exposes metadata change time (CPython #157671). Compare actual birthtime
    # across views; retain ctime in all same-view comparisons.
    # CPython Windows path stat also synthesizes all execute bits for
    # .exe/.bat/.cmd/.com; fstat derives mode from file attributes only.
    # Permit precisely that regular-file path-only difference, not changes
    # to file type, read/write bits or mode between observations of one view.
    path_mode, handle_mode = path_info.st_mode, handle_info.st_mode
    equivalent_mode = path_mode == handle_mode or (
        stat.S_ISREG(path_mode)
        and not (handle_mode & 0o111)
        and path_mode == (handle_mode | 0o111)
    )
    try:
        return (path_identity[:2] == handle_identity[:2]
                and equivalent_mode
                and path_identity[3:5] == handle_identity[3:5]
                and path_identity[6] == handle_identity[6]
                and path_info.st_birthtime_ns == handle_info.st_birthtime_ns)
    except AttributeError as exc:
        raise ValueError("Windows file identity lacks birthtime") from exc


def unchanged_after_read(path: Path, before: os.stat_result, after: os.stat_result,
                         fd: int) -> bool:
    """Recheck the path and the still-open handle, including same-view ctime."""
    final = safe_stat(path, directory=False)
    last = os.fstat(fd)
    return (file_identity(final) == file_identity(before)
            and same_path_handle(final, after)
            and file_identity(last) == file_identity(after)
            and same_path_handle(final, last))


def hash_regular_file(path: Path) -> tuple[int, str]:
    before = safe_stat(path, directory=False)
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0)
                 | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as stream:
        opened = os.fstat(stream.fileno())
        if not same_path_handle(before, opened):
            raise ValueError(f"File changed before hashing: {path}")
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        after = os.fstat(stream.fileno())
        if file_identity(after) != file_identity(opened):
            raise ValueError(f"File changed during hashing: {path}")
        if not unchanged_after_read(path, before, after, stream.fileno()):
            raise ValueError(f"File changed after hashing: {path}")
    return after.st_size, digest


def capture_tree(root: Path) -> list[dict[str, Any]]:
    """Enumerate a closed tree of regular files and their exact ancestors.

    Reject empty (unrepresented) directories. Callers must normalize/review
    such directories explicitly before closure, not silently lose them.
    """
    root = Path(root)
    if ".." in root.parts or (root.drive and not root.is_absolute()):
        raise ValueError("Root path contains a parent traversal")
    root = root.absolute()
    # Reject a link/reparse point anywhere in the supplied absolute root chain.
    # This is not a concurrent-filesystem adversary boundary.
    for ancestor in reversed(root.parents):
        safe_stat(ancestor, directory=True)
    safe_stat(root, directory=True)
    paths = PathRegistry()
    rows = []

    def visit(directory: Path, relative: str = "") -> None:
        safe_stat(directory, directory=True)
        with os.scandir(directory) as iterator:
            children = []
            for entry in iterator:
                children.append(entry)
                if len(children) > MAX_PATH_ENTRIES:
                    raise ValueError("Too many directory entries")
        if not children:
            raise ValueError(f"Unrepresented empty directory: {directory}")
        children.sort(key=lambda entry: entry.name)
        for child in children:
            name = child.name if not relative else relative + "/" + child.name
            relative_path(name)
            path = Path(child.path)
            if child.is_dir(follow_symlinks=False):
                safe_stat(path, directory=True)
                paths.add(name, "directory")
                visit(path, name)
            else:
                paths.add(name, "file")
                size, digest = hash_regular_file(path)
                rows.append({"path": name, "bytes": size, "sha256": digest})
                if len(rows) > MAX_FILES:
                    raise ValueError("Too many ledger files")

    visit(root)
    return canonical_rows(rows)


def verify_tree(root: Path, reviewed_raw: bytes, reviewed_sha256: str) -> None:
    """Fail if any path, byte count or content digest differs from reviewed input."""
    reviewed = read_ledger(reviewed_raw, reviewed_sha256)
    actual = capture_tree(root)
    if actual != reviewed:
        raise ValueError("Actual file tree differs from the reviewed ledger")
