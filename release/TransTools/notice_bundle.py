"""Dormant verification of reviewed notice manifests and closed file bundles.

No legal conclusions, source acquisition, package operations, or production pins.
Uses the separately reviewed sibling file-ledger verifier; see README.
"""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

from final_file_ledger import (
    MAX_FILES, MAX_LEDGER_BYTES, SHA256, PathRegistry, canonical_rows,
    capture_tree, collision_key, read_ledger, read_pinned_json, relative_path,
)

SCHEMA = "tt-notice-bundle-v1"
DISPOSITIONS = {"reviewed", "unresolved", "unsupported"}
COMPONENT_ID = re.compile(r"[a-z0-9][a-z0-9._+@:-]{0,255}\Z")
REVIEW_PLACEHOLDER = re.compile(r"\b(?:TODO|TBD|FIXME|PLACEHOLDER|CHANGEME|UNREVIEWED)\b", re.I)


def _text(value: Any, label: str) -> str:
    if (
        type(value) is not str or not value or value.strip() != value
        or len(value) > 2048 or unicodedata.normalize("NFC", value) != value
        or any(unicodedata.category(c).startswith("C") for c in value)
    ):
        raise ValueError(f"Invalid {label}")
    return value


def _component(value: Any) -> str:
    if type(value) is not str or not COMPONENT_ID.fullmatch(value):
        raise ValueError("Invalid lowercase stable component_id")
    return value


def _source(value: Any) -> dict[str, str] | None:
    if value is None:
        return None
    if type(value) is not dict or set(value) != {"reference", "sha256"}:
        raise ValueError("Invalid source identity")
    ref = _text(value["reference"], "source reference")
    digest = value["sha256"]
    if type(digest) is not str or not SHA256.fullmatch(digest):
        raise ValueError("Invalid source SHA-256")
    return {"reference": ref, "sha256": digest}


def canonical_components(expected: Any) -> list[dict[str, Any]]:
    """External trusted roster for this exact input/candidate mapping.

    This does not discover components. A null source records unresolved identity;
    it can never satisfy a reviewed component.
    """
    if type(expected) is not list or not 1 <= len(expected) <= MAX_FILES:
        raise ValueError("Invalid expected component count")
    result = []
    seen = set()
    for entry in expected:
        if type(entry) is not dict or set(entry) != {"component_id", "source"}:
            raise ValueError("Invalid expected component schema")
        component = _component(entry["component_id"])
        if component in seen:
            raise ValueError("Duplicate component identity")
        seen.add(component)
        result.append({"component_id": component, "source": _source(entry["source"])})
    return sorted(result, key=lambda row: row["component_id"])


def canonical_manifest(value: Any) -> dict[str, Any]:
    """Strict, canonical, closed manifest with per-component notice attribution.

    Each notice physically belongs to exactly one component row and has a path
    unique across the bundle. Equal bytes at different paths never merge rows.
    """
    if type(value) is not dict or set(value) != {"schema", "components"} or value["schema"] != SCHEMA:
        raise ValueError("Invalid notice manifest schema")
    entries = value["components"]
    if type(entries) is not list or not 1 <= len(entries) <= MAX_FILES:
        raise ValueError("Invalid manifest component count")
    output = []
    seen = set()
    rows = []
    source_identities: dict[tuple[str, str], tuple[str, int, str]] = {}
    for entry in entries:
        if type(entry) is not dict or set(entry) != {
            "component_id", "source", "disposition", "review_ref", "notices"
        }:
            raise ValueError("Invalid notice component schema")
        component = _component(entry["component_id"])
        if component in seen:
            raise ValueError("Duplicate component identity")
        seen.add(component)
        source = _source(entry["source"])
        disposition = entry["disposition"]
        if type(disposition) is not str or disposition not in DISPOSITIONS:
            raise ValueError("Invalid component disposition")
        review = _text(entry["review_ref"], "review reference or blocker reason")
        notices = entry["notices"]
        if type(notices) is not list or len(notices) > MAX_FILES:
            raise ValueError("Invalid notice list")
        if disposition == "reviewed" and (source is None or not notices):
            raise ValueError("Reviewed component requires source identity and notices")
        if disposition == "reviewed" and REVIEW_PLACEHOLDER.search(review):
            raise ValueError("Reviewed component contains an unresolved review placeholder")
        if source is None and notices:
            raise ValueError("Notices require source attribution")

        normalized = []
        source_members = PathRegistry()
        for row in notices:
            if type(row) is not dict or set(row) != {"source_member", "path", "bytes", "sha256"}:
                raise ValueError("Invalid notice row schema")
            # A member is an exact relative path in the declared input source
            # (or a named single-file source); do not normalize it.
            member = relative_path(row["source_member"])
            source_members.add(member, "file")
            dest = relative_path(row["path"])
            octets, digest = row["bytes"], row["sha256"]
            if type(octets) is not int or octets <= 0:
                raise ValueError("Notice must have positive byte count")
            if type(digest) is not str or not SHA256.fullmatch(digest):
                raise ValueError("Invalid notice SHA-256")
            # Exact same source bytes and member path cannot produce two
            # contradictory identities. Keep distinct component attribution
            # and distinct physical destination paths for equal notices.
            key = (source["sha256"], collision_key(member))
            identity = (member, octets, digest)
            if source_identities.setdefault(key, identity) != identity:
                raise ValueError("Conflicting notice member identity for one source")
            file_row = {"path": dest, "bytes": octets, "sha256": digest}
            rows.append(file_row)
            if len(rows) > MAX_FILES:
                raise ValueError("Too many notice rows")
            normalized.append({"source_member": member, **file_row})
        output.append({
            "component_id": component, "source": source, "disposition": disposition,
            "review_ref": review, "notices": sorted(normalized, key=lambda row: row["path"]),
        })
    # Reuse the same global Windows-safe path collision rules as the separately
    # tested native inventory prototype, including directory-prefix conflicts.
    if rows:
        canonical_rows(rows)
    return {"schema": SCHEMA, "components": sorted(output, key=lambda row: row["component_id"])}


def encode_manifest(value: Any) -> bytes:
    raw = (json.dumps(canonical_manifest(value), sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
    if len(raw) > MAX_LEDGER_BYTES:
        raise ValueError("Notice manifest exceeds bounds")
    return raw


def read_manifest(raw: bytes, trusted_sha256: str) -> dict[str, Any]:
    value = read_pinned_json(raw, trusted_sha256, label="Notice manifest")
    canonical = canonical_manifest(value)
    if raw != encode_manifest(canonical):
        raise ValueError("Notice manifest is not canonical")
    return canonical


def _reviewed_rows(manifest_raw: bytes, trusted_manifest_sha256: str,
                   expected_components: Any) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    manifest = read_manifest(manifest_raw, trusted_manifest_sha256)
    components = manifest["components"]
    observed_roster = [{"component_id": row["component_id"], "source": row["source"]}
                       for row in components]
    if observed_roster != canonical_components(expected_components):
        raise ValueError("Notice manifest component/source roster differs")
    blockers = [row["component_id"] for row in components if row["disposition"] != "reviewed"]
    if blockers:
        raise ValueError("Unresolved/unsupported notice dispositions: " + ", ".join(blockers))

    return components, canonical_rows([
        {field: notice[field] for field in ("path", "bytes", "sha256")}
        for component in components for notice in component["notices"]
    ])


def verify_notice_bundle(
    root: Path, manifest_raw: bytes, trusted_manifest_sha256: str,
    expected_components: Any,
) -> dict[str, Any]:
    """Require exact reviewed selection and actual bytes at attributed paths.

    The digest and component roster come from independent reviewed inputs,
    NOT from the untrusted notice bundle or its manifest itself.
    """
    components, expected_files = _reviewed_rows(
        manifest_raw, trusted_manifest_sha256, expected_components)
    # Shared strict capture rejects unrepresented empty directories, links and
    # unsafe paths in the same traversal; ordinary default streams only.
    if capture_tree(root) != expected_files:
        raise ValueError("Actual notice file tree differs from reviewed manifest")
    return {
        "technical_bundle_match": True,
        "manifest_sha256": trusted_manifest_sha256,
        "components": len(components),
        "notice_files": len(expected_files),
        "distinct_content_identities": len({(row["sha256"], row["bytes"]) for row in expected_files}),
        "legal_clearance": "not_assessed",
    }


def verify_notice_payload_rows(
    manifest_raw: bytes, trusted_manifest_sha256: str, expected_components: Any,
    ledger_raw: bytes, trusted_ledger_sha256: str, reviewed_prefix: str,
) -> dict[str, Any]:
    """Require exact manifest bytes at the chosen prefix in the reviewed ledger.

    The caller independently reviews the prefix, component/source roster and
    raw digests, and still verifies the actual whole tree. This binds presence
    of the notice rows to that ledger, not source legality/SBOM completeness.
    """
    _, notices = _reviewed_rows(manifest_raw, trusted_manifest_sha256, expected_components)
    prefix = relative_path(reviewed_prefix)
    expected = canonical_rows([{**row, "path": prefix + "/" + row["path"]} for row in notices])
    actual_rows = read_ledger(ledger_raw, trusted_ledger_sha256)
    key = collision_key(prefix)
    actual = [row for row in actual_rows
              if collision_key(row["path"]) == key or collision_key(row["path"]).startswith(key + "/")]
    if actual != expected:
        raise ValueError("Reviewed payload notice paths/bytes differ from manifest")
    return {"notice_payload_rows_match": True, "notice_files": len(expected),
            "manifest_sha256": trusted_manifest_sha256,
            "ledger_sha256": trusted_ledger_sha256,
            "reviewed_prefix": prefix, "legal_clearance": "not_assessed"}
