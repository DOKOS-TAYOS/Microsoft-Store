"""Read-only, exact Step85 notice-delta projection; never copies or packs payloads.

The CLI pins the original inventory and unsigned MSIX. Its result is a proposed
prepack ledger, not proof of materialization, package validity or legal approval.
The existing package SHA binds the complete previously verified package; future
independent stage/pack/postflight must prove actual unchanged bytes.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from derive_tne import file_sha, inventory_digest, require, row, safe_path, sha

Inventory = dict[str, dict[str, Any]]
PLAN = {
    "tne": {
        "inventory_sha256": "481a3b448f306e94be3cae15cbae6128f39d272d21bd1deb7ea0e8753d746ac2",
        "files": 1374, "bytes": 93183964,
        "package_sha256": "f09c8ffa8ce293bc5d83dca995322218b38a07c62ebb275917e312a83a66ed95",
        "package_bytes": 46612149, "package_files": 1381, "package_payload_bytes": 93317087,
        "manifest_sha256": "8bb2df70bbceb8b2a1e91775d0257d5944d51cbd128f43761140a9b5f5774a6c",
        "base_version": "1.2.0.0",
    },
    "transtools": {
        "inventory_sha256": "18b3f68095779d9ba09d485b312f0bfa59174a0d9c622aff7a8dcee5c989200c",
        "files": 1702, "bytes": 344500237,
        "package_sha256": "8c3e240b747c5db3f8306e5f8fca34de61e3876723415175536570655402cd21",
        "package_bytes": 150895077, "package_files": 1709, "package_payload_bytes": 344563844,
        "manifest_sha256": "cbd9e7014eabadf6eaa47c276e08ff0d0b05c98b1f7ae2402c9b10d6ece6d099",
        "base_version": "1.0.0.0",
    },
}
ZSTD = (
    "docs/recipient-materials/supplements/zstd-1.6.0/Zstandard-1.6.0-threading-NOTICE.txt",
    "licenses/runtime/CPython-3.14.11/zstd/threading-NOTICE.txt",
    468, "bc7cabc82e9e352141083bba3fd2b193c53fa6efc47de4997061d868f0999934",
)
FRONTEND = (
    ("docs/recipient-materials/supplements/tne-frontend/Cytoscape-3.30.2-LICENSE.txt",
     "licenses/application/frontend/Cytoscape-3.30.2-LICENSE.txt", 1082,
     "a29c0d78a54de204b78357976c3d272a573b8592d0478b9db07af3f1da31a65a"),
    ("docs/recipient-materials/supplements/tne-frontend/Prism-1.30.0-LICENSE.txt",
     "licenses/application/frontend/Prism-1.30.0-LICENSE.txt", 1066,
     "2b947f0901a7ffcf08a89957da9783c0e9c6e72cb6ce8e959f501ab5409e4d2b"),
)
NOTICE_SPECS = {"tne": (ZSTD, *FRONTEND), "transtools": (ZSTD,)}
LIMIT = 16 * 1024**2


def unique_pairs(items):
    result = {}
    for key, value in items:
        require(key not in result, "Duplicate JSON key")
        result[key] = value
    return result


def parse_inventory(raw: bytes) -> Inventory:
    require(len(raw) <= LIMIT, "Inventory too large")
    value = json.loads(raw, object_pairs_hook=unique_pairs)
    require(isinstance(value, list) and 0 < len(value) <= 10000, "Invalid roster")
    result: Inventory = {}
    seen: set[str] = set()
    for entry in value:
        require(isinstance(entry, dict) and set(entry) == {"path", "bytes", "sha256"},
                "Invalid inventory row")
        require(isinstance(entry["path"], str), "Invalid path type")
        name = safe_path(entry["path"])
        digest = entry["sha256"]
        require(name.casefold() not in seen and type(entry["bytes"]) is int and
                0 <= entry["bytes"] <= 1024**3 and isinstance(digest, str) and
                len(digest) == 64 and all(c in "0123456789abcdef" for c in digest),
                "Conflicting or invalid inventory row")
        seen.add(name.casefold())
        result[name] = entry
    require(sum(r["bytes"] for r in result.values()) <= 1024**3, "Oversized inventory")
    return result


def encode(rows: Inventory) -> bytes:
    return (json.dumps(sorted(rows.values(), key=lambda r: r["path"]), indent=2) + "\n").encode()


def _file_tree(rows: Inventory) -> dict[str, str]:
    """Fail closed on case aliases and file/directory conflicts."""
    names: dict[str, str] = {}
    folded_files = {p.casefold() for p in rows}
    for path in rows:
        parts = path.split("/")
        for i in range(1, len(parts) + 1):
            prefix = "/".join(parts[:i])
            folded = prefix.casefold()
            require(names.setdefault(folded, prefix) == prefix, "Case-alias path")
            require(i == len(parts) or folded not in folded_files, "File/directory collision")
    return names


def project(raw: bytes, spec: dict, notices: tuple, sources: dict[str, bytes]):
    """Pure transformation against explicit pins, with no writes or side effects."""
    require(sha(raw) == spec["inventory_sha256"], "Wrong exact baseline inventory")
    base = parse_inventory(raw)
    require(len(base) == spec["files"] and sum(r["bytes"] for r in base.values()) == spec["bytes"],
            "Baseline count or size differs")
    _file_tree(base)
    require(set(sources) == {s[0] for s in notices}, "Missing or unexpected notice inputs")
    projected = dict(base)
    added = {}
    for source, target, size, digest in notices:
        data = sources[source]
        safe_path(target)
        require(target.startswith("licenses/") and target.endswith(".txt"),
                "Only approved textual notices under licenses/ allowed")
        require(len(data) == size and sha(data) == digest, "Wrong exact notice bytes")
        require(b"\x00" not in data, "Not a text notice")
        data.decode("utf-8")
        require(target.casefold() not in {p.casefold() for p in projected}, "Notice path collision")
        added[target] = row(target, data)
        projected[target] = added[target]
    _file_tree(projected)
    require(set(projected) - set(base) == set(added) and all(projected[k] == v for k, v in base.items()),
            "Unexpected base row change")
    return base, projected, added


def verify_projected(raw: bytes, expected: Inventory) -> None:
    require(parse_inventory(raw) == expected and raw == encode(expected),
            "Actual projected inventory differs from exact expected canonical bytes")


def clean_existing_file(p: Path) -> Path:
    p = p.absolute()
    require(".." not in p.parts and all(not x.is_symlink() and
            not getattr(x, "is_junction", lambda: False)() for x in (p, *p.parents)),
            "Linked or unsafe input path")
    require(p.is_file(), "Missing input file")
    return p


def read_limited(p: Path, limit: int) -> bytes:
    p = clean_existing_file(p)
    require(p.stat().st_size <= limit, "Oversized input")
    with p.open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit, "Oversized input")
    return data


def package_gate(package: Path, spec: dict) -> None:
    p = clean_existing_file(package)
    require(p.stat().st_size == spec["package_bytes"] and file_sha(p) == spec["package_sha256"],
            "Wrong exact original unsigned MSIX")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", choices=tuple(PLAN), required=True)
    for name in ("hub", "inventory", "package"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--verify-projected", type=Path,
                        help="Optional actual prepack inventory to compare; read only")
    parser.add_argument("--emit-inventory", action="store_true", help="Print projected canonical JSON roster")
    args = parser.parse_args()
    spec = PLAN[args.app]
    package_gate(args.package, spec)
    raw = read_limited(args.inventory, LIMIT)
    notices = NOTICE_SPECS[args.app]
    sources = {s[0]: read_limited(args.hub / s[0], s[2]) for s in notices}
    base, result, added = project(raw, spec, notices, sources)
    if args.verify_projected is not None:
        verify_projected(read_limited(args.verify_projected, LIMIT), result)
    report = {
        "status": "PROJECTED_READ_ONLY_NOT_MATERIALIZED",
        "app": args.app, "baseline": spec,
        "base_canonical_sha256": inventory_digest(base),
        "unchanged_base_rows": len(base),
        "unchanged_non_license_rows": sum(not p.startswith("licenses/") for p in base),
        "additions": list(added.values()),
        "expected_prepack_rows": len(result),
        "expected_prepack_bytes": sum(r["bytes"] for r in result.values()),
        "expected_prepack_inventory_sha256": sha(encode(result)),
        "expected_prepack_canonical_sha256": inventory_digest(result),
        "verified_projected_inventory": args.verify_projected is not None,
        "limits": [
            "Original MSIX identity matched; no member reread or output package produced.",
            "All original prepack rows preserved by projection, not actual stage bytes verified.",
            "Manifest/version, six generated assets and package metadata are separate pack/postflight decisions.",
            "No materialization, pack, signing, install, distribution or legal approval.",
        ],
    }
    if args.emit_inventory:
        print(encode(result).decode(), end="")
    else:
        print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
