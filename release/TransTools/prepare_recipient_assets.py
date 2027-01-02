"""Prepare private copies of specifically reviewed TT recipient materials.

This does not determine legal sufficiency, scan nested sources for private data,
create an offer, or publish anything. Use only a closed private workspace after
candidate-specific materials, selected contents and delivery rights are reviewed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from typing import Any
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from final_file_ledger import (
    MAX_FILES, SHA256, canonical_rows, hash_regular_file, read_pinned_json,
    relative_path, safe_stat,
)
from source_materials import read_manifest, verify_private_payload_separation

VERSION = "1.0.0.0"
SCHEMA = "tt-recipient-assets-v1"
ASSET = re.compile(r"transtools-1\.0\.0\.0-[a-z0-9][a-z0-9-]{0,62}\.zip\Z")
MAX_ASSET = 2 * 1024**3
# Private review records, build logs and toolchain references are never copied.
PUBLIC_KINDS = {"source_archive", "source_manifest", "source_file", "patch",
                "build_recipe", "build_configuration", "build_input", "relink_material"}
BLOCKED_SUFFIXES = {".msix", ".msixbundle", ".appx", ".appxbundle", ".pfx",
                    ".p12", ".key", ".pem", ".exe", ".dll", ".pyd", ".msi", ".log"}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def sha_ok(value: Any) -> bool:
    return isinstance(value, str) and SHA256.fullmatch(value) is not None


def project(plan: Any, manifest: dict[str, Any], manifest_sha: str,
            candidate_sha: str, package_sha: str) -> list[tuple[str, list[dict[str, Any]]]]:
    require(isinstance(plan, dict) and set(plan) == {"schema", "version", "private_manifest_sha256",
            "candidate_ledger_sha256", "unsigned_msix_sha256", "assets"} and plan["schema"] == SCHEMA
            and plan["version"] == VERSION, "Unexpected recipient selection")
    require(all(sha_ok(v) for v in (manifest_sha, candidate_sha, package_sha))
            and plan["private_manifest_sha256"] == manifest_sha
            and plan["candidate_ledger_sha256"] == manifest["candidate_ledger_sha256"] == candidate_sha
            and plan["unsigned_msix_sha256"] == package_sha, "Selection is not bound to selected version")
    require(all(d["disposition"] == "reviewed" for d in manifest["decisions"]), "Unreviewed private material decisions")
    materials = {row["path"]: row for row in manifest["materials"]}
    require(isinstance(plan["assets"], list) and 1 <= len(plan["assets"]) <= 999, "Invalid asset count")
    assets: set[str] = set()
    count = 0
    result = []
    for asset in plan["assets"]:
        require(isinstance(asset, dict) and set(asset) == {"name", "members"}, "Invalid asset")
        name = asset["name"]
        require(isinstance(name, str) and ASSET.fullmatch(name) is not None and name not in assets,
                "Invalid or repeated asset name")
        assets.add(name)
        require(isinstance(asset["members"], list) and asset["members"], "No selected members")
        rows = []
        for member in asset["members"]:
            require(isinstance(member, dict) and set(member) == {"source", "path"}, "Invalid member selection")
            source, path = relative_path(member["source"]), relative_path(member["path"])
            require(source in materials and materials[source]["kind"] in PUBLIC_KINDS,
                    "Member is not selected reviewed distributable material")
            require(Path(source).suffix.lower() not in BLOCKED_SUFFIXES and
                    Path(path).suffix.lower() not in BLOCKED_SUFFIXES, "Forbidden direct member type")
            item = materials[source]
            rows.append({"source": source, "path": path, "bytes": item["bytes"], "sha256": item["sha256"]})
            count += 1
            require(count <= MAX_FILES, "Too many selected members")
        canonical_rows([{k: r[k] for k in ("path", "bytes", "sha256")} for r in rows])
        require(sum(r["bytes"] for r in rows) < MAX_ASSET, "Split oversized material asset")
        result.append((name, sorted(rows, key=lambda r: r["path"])))
    return sorted(result)


def digest_member(archive: ZipFile, name: str) -> str:
    with archive.open(name) as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prepare(private_root: Path, payload_root: Path, out: Path, selection: list[tuple[str, list[dict[str, Any]]]],
            candidate_sha: str, package_sha: str) -> dict[str, Any]:
    verify_private_payload_separation(private_root, payload_root)
    private_root, payload_root = private_root.resolve(strict=True), payload_root.resolve(strict=True)
    out = out.absolute()
    require(not out.exists() and not out.is_symlink() and ".." not in out.parts, "Use a fresh output directory")
    for ancestor in reversed(out.parents):
        safe_stat(ancestor, directory=True)
    checkout = Path(__file__).resolve().parents[2]
    require(not any(out.is_relative_to(root) or root.is_relative_to(out)
                    for root in (private_root, payload_root, checkout)),
            "Output must be separate from private source, app payload and checkout")
    # Verify just the chosen retained bytes, not the entire already inventoried private tree.
    for _, rows in selection:
        for row in rows:
            file = private_root / row["source"]
            for ancestor in file.parents:
                if ancestor.is_relative_to(private_root):
                    safe_stat(ancestor, directory=True)
            require(hash_regular_file(file) == (row["bytes"], row["sha256"]), "Selected retained file differs")
    out.mkdir()
    assets = []
    for name, rows in selection:
        target = out / name
        with ZipFile(target, "x", compression=ZIP_DEFLATED, compresslevel=6) as archive:
            for row in rows:
                member = ZipInfo(row["path"], (1980, 1, 1, 0, 0, 0))
                member.compress_type = ZIP_DEFLATED
                member.external_attr = 0o100644 << 16
                with (private_root / row["source"]).open("rb") as src, archive.open(member, "w") as dst:
                    shutil.copyfileobj(src, dst)
        # Read back the exact archive contents; never include private source paths in the index.
        public = [{k: row[k] for k in ("path", "bytes", "sha256")} for row in rows]
        with ZipFile(target) as archive:
            require(archive.namelist() == [r["path"] for r in public], "Archive roster differs")
            require(all(archive.getinfo(r["path"]).file_size == r["bytes"] and
                        digest_member(archive, r["path"]) == r["sha256"] for r in public), "Archive bytes differ")
        size, digest = hash_regular_file(target)
        require(size < MAX_ASSET, "Asset exceeds GitHub size limit")
        assets.append({"name": name, "bytes": size, "sha256": digest, "members": public})
    index = {"schema": SCHEMA, "version": VERSION, "candidate_ledger_sha256": candidate_sha,
             "unsigned_msix_sha256": package_sha, "assets": assets}
    with (out / "recipient-index.json").open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(index, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    return index


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("private-root", "payload-root", "output", "private-manifest", "plan"):
        parser.add_argument("--" + name, type=Path, required=True)
    for name in ("private-manifest-sha256", "plan-sha256", "candidate-ledger-sha256", "unsigned-msix-sha256"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--confirm-private-approved-asset-preparation", action="store_true")
    args = parser.parse_args()
    require(args.confirm_private_approved_asset_preparation, "Explicit private material preparation required")
    manifest = read_manifest(args.private_manifest.read_bytes(), args.private_manifest_sha256)
    plan = read_pinned_json(args.plan.read_bytes(), args.plan_sha256, label="Recipient selection")
    selection = project(plan, manifest, args.private_manifest_sha256, args.candidate_ledger_sha256,
                        args.unsigned_msix_sha256)
    prepare(args.private_root, args.payload_root, args.output, selection,
            args.candidate_ledger_sha256, args.unsigned_msix_sha256)
    print("Private recipient assets prepared and read back; no publication or legal clearance.")


if __name__ == "__main__":
    main()
