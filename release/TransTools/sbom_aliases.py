"""Dormant TransTools verifier for a flat CycloneDX-like SBOM subset.

Groups exact byte identities, not semantic source attribution. Native scope must
come from the separate observed PE inventory. This is not a full SBOM generator,
CycloneDX schema validator, license determination or package recipe.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import PurePosixPath
import unicodedata
from typing import Any

from final_file_ledger import (
    MAX_FILES, canonical_rows, read_ledger, read_pinned_json, relative_path,
)

PATH_PROP = "tt.native.path"
MAX_COMPONENTS = 2 * MAX_FILES
MAX_EDGES = 100_000
TOP_KEYS = {"$schema", "bomFormat", "specVersion", "version", "serialNumber",
            "metadata", "components", "dependencies", "services"}
METADATA_KEYS = {"component", "timestamp", "properties"}
COMPONENT_KEYS = {"type", "name", "version", "bom-ref", "hashes", "properties",
                  "purl", "licenses", "description", "group", "scope",
                  "externalReferences", "components"}


def expected_native(rows: Any, native_paths: Any) -> dict[str, list[str]]:
    files = {row["path"]: row for row in canonical_rows(rows)}
    if type(native_paths) is not list or not 1 <= len(native_paths) <= MAX_FILES:
        raise ValueError("Supply an explicit native inventory path list")
    paths: set[str] = set()
    groups: dict[str, list[str]] = defaultdict(list)
    sizes: dict[str, int] = {}
    for value in native_paths:
        path = relative_path(value)
        if path not in files or path in paths:
            raise ValueError(f"Unknown or duplicate native path: {path!r}")
        paths.add(path)
        row = files[path]
        digest = row["sha256"]
        if digest in sizes and sizes[digest] != row["bytes"]:
            raise ValueError(f"Conflicting byte counts for identical digest: {digest}")
        sizes[digest] = row["bytes"]
        groups[digest].append(path)
    return {digest: sorted(paths) for digest, paths in sorted(groups.items())}


def native_components(rows: Any, native_paths: Any) -> list[dict[str, Any]]:
    """Produce one file component per unique PE digest, with every alias path."""
    return [
        {
            "type": "file",
            "name": PurePosixPath(paths[0]).name,
            "bom-ref": "urn:sha256:" + digest,
            "hashes": [{"alg": "SHA-256", "content": digest}],
            "properties": [{"name": PATH_PROP, "value": path} for path in paths],
        }
        for digest, paths in expected_native(rows, native_paths).items()
    ]


def reference(value: Any) -> str:
    if (type(value) is not str or not value or value != value.strip()
            or len(value) > 2048 or unicodedata.normalize("NFC", value) != value
            or any(unicodedata.category(char).startswith("C") for char in value)):
        raise ValueError("Invalid component reference")
    return value


def _reject_nested_refs(value: Any, *, depth: int = 0) -> None:
    """Only direct application/component bom-ref fields belong to this subset."""
    if depth > 64:
        raise ValueError("Unsupported SBOM nesting")
    if type(value) is dict:
        if "bom-ref" in value or any(type(k) is not str for k in value):
            raise ValueError("Unsupported nested SBOM reference")
        for item in value.values():
            _reject_nested_refs(item, depth=depth+1)
    elif type(value) is list:
        for item in value:
            _reject_nested_refs(item, depth=depth+1)
    elif type(value) not in (str, int, float, bool, type(None)):
        raise ValueError("Malformed SBOM value")


def _properties(value: Any) -> list[dict[str, str]]:
    if type(value) is not list or len(value) > MAX_FILES:
        raise ValueError("Malformed component properties")
    for prop in value:
        if (type(prop) is not dict or set(prop) != {"name", "value"}
                or type(prop["value"]) is not str):
            raise ValueError("Malformed SBOM property")
        reference(prop["name"])
    return value


def native_paths_from_inventory(
    inventory_raw: bytes, trusted_inventory_sha256: str, rows: Any,
) -> list[str]:
    """Bind the existing observed TT app-inventory shape to the full file ledger.

    The inventory and ledger must be independently reviewed observations of
    the same closed tree. This adapter does not discover PE files by suffix or
    prove that an untrusted inventory classified every file correctly.
    """
    inventory = read_pinned_json(inventory_raw, trusted_inventory_sha256,
                                 label="Native inventory")
    if (type(inventory) is not dict or set(inventory) != {
            "entry", "file_count", "pe_count", "pe_architectures", "portaudio", "files"
        } or inventory["entry"] != "TransTools.exe"):
        raise ValueError("Invalid observed TransTools app inventory schema")
    observed = inventory["files"]
    if (type(observed) is not list or type(inventory["file_count"]) is not int
            or not 1 <= len(observed) <= MAX_FILES
            or inventory["file_count"] != len(observed)):
        raise ValueError("Invalid observed inventory file count")
    projected = []
    native = {}
    for row in observed:
        if type(row) is not dict or set(row) not in (
            {"path", "bytes", "sha256"}, {"path", "bytes", "sha256", "machine"}
        ):
            raise ValueError("Invalid observed inventory row")
        projected.append({k: row[k] for k in ("path", "bytes", "sha256")})
        if "machine" in row:
            if row["machine"] != "x64":
                raise ValueError("Expected x64 observed PE")
            native[relative_path(row["path"])] = row
    if canonical_rows(projected) != canonical_rows(rows):
        raise ValueError("Observed inventory differs from the exact reviewed ledger")
    architectures = inventory["pe_architectures"]
    if (type(inventory["pe_count"]) is not int or len(native) != inventory["pe_count"]
            or type(architectures) is not dict or set(architectures) != {"x64"}
            or type(architectures["x64"]) is not int or architectures["x64"] != len(native)
            or "TransTools.exe" not in native):
        raise ValueError("Inconsistent observed native architecture/count/entry")
    portaudio = inventory["portaudio"]
    if (type(portaudio) is not dict or set(portaudio) != {"path", "bytes", "sha256", "machine"}
            or portaudio["path"] != "_internal/_sounddevice_data/portaudio-binaries/libportaudio64bit.dll"
            or type(portaudio["bytes"]) is not int or portaudio != native.get(portaudio["path"])):
        raise ValueError("Selected PortAudio row differs from observed native inventory")
    return sorted(native)


def validate_sbom(sbom: Any, rows: Any, native_paths: Any) -> None:
    """Check the flat subset in memory; use verify_sbom_artifacts for raw inputs."""
    if (type(sbom) is not dict or set(sbom) - TOP_KEYS
            or sbom.get("bomFormat") != "CycloneDX"
            or sbom.get("specVersion") not in ("1.5", "1.6")):
        raise ValueError("Expected a CycloneDX-like object")
    if "version" in sbom and (type(sbom["version"]) is not int or sbom["version"] < 1):
        raise ValueError("Invalid SBOM version")
    for optional in ("$schema", "serialNumber"):
        if optional in sbom:
            reference(sbom[optional])
    expected = expected_native(rows, native_paths)
    actual: dict[str, list[str]] = {}
    metadata = sbom.get("metadata")
    if (type(metadata) is not dict or set(metadata) - METADATA_KEYS
            or type(metadata.get("component")) is not dict):
        raise ValueError("Missing application component")
    if any(p["name"] == PATH_PROP for p in _properties(metadata.get("properties", []))):
        raise ValueError("Native paths belong only to native file components")
    _reject_nested_refs({k: v for k, v in metadata.items() if k != "component"})
    components = sbom.get("components")
    if (type(components) is not list or not 1 <= len(components) <= MAX_COMPONENTS
            or sbom.get("services", []) != []):
        raise ValueError("Only flat component SBOM objects are supported")
    refs: set[str] = set()
    for index, component in enumerate([metadata["component"], *components]):
        if (type(component) is not dict or set(component) - COMPONENT_KEYS
                or component.get("components", []) != []):
            raise ValueError("Nested or malformed component")
        _reject_nested_refs({k: v for k, v in component.items() if k != "bom-ref"})
        reference(component.get("type"))
        reference(component.get("name"))
        if index == 0 and component["type"] != "application":
            raise ValueError("Expected application metadata component")
        ref = reference(component.get("bom-ref"))
        if ref in refs:
            raise ValueError(f"Duplicate component reference: {ref!r}")
        refs.add(ref)
        properties = _properties(component.get("properties", []))
        paths = [relative_path(prop.get("value")) for prop in properties
                 if prop.get("name") == PATH_PROP]
        if not paths:
            if ref.casefold().startswith("urn:sha256:") or component["type"] == "file":
                raise ValueError(f"Native file reference lacks path coverage: {ref}")
            continue
        if index == 0 or component.get("type") != "file" or len(set(paths)) != len(paths):
            raise ValueError(f"Invalid native file component or duplicate alias: {ref}")
        hashes = component.get("hashes")
        if type(hashes) is not list or any(type(item) is not dict or set(item) != {"alg","content"}
                                           for item in hashes):
            raise ValueError("Malformed component hashes")
        sha256s = [item.get("content") for item in hashes if item.get("alg") == "SHA-256"]
        if len(sha256s) != 1 or type(sha256s[0]) is not str:
            raise ValueError("Require one SHA-256 for each native component")
        digest = sha256s[0]
        if digest not in expected or ref != "urn:sha256:" + digest or digest in actual:
            raise ValueError(f"Invalid or duplicate native digest identity: {ref}")
        actual[digest] = sorted(paths)
    if actual != expected:
        raise ValueError("SBOM native path/digest coverage differs from ledger")

    # Do not infer the dependency graph; validate only supplied flat edges.
    dependencies = sbom.get("dependencies", [])
    if type(dependencies) is not list or len(dependencies) > MAX_COMPONENTS + 1:
        raise ValueError("Malformed dependencies list")
    seen: set[str] = set()
    edge_count = 0
    for edge in dependencies:
        if type(edge) is not dict or set(edge) != {"ref", "dependsOn"}:
            raise ValueError("Malformed dependency edge")
        ref = reference(edge["ref"])
        if ref not in refs or ref in seen or type(edge["dependsOn"]) is not list:
            raise ValueError(f"Unknown or duplicate dependency source: {ref}")
        seen.add(ref)
        edge_count += len(edge["dependsOn"])
        if edge_count > MAX_EDGES:
            raise ValueError("Too many dependency edges")
        targets = [reference(target) for target in edge["dependsOn"]]
        if len(set(targets)) != len(targets) or not set(targets) <= refs or ref in targets:
            raise ValueError(f"Unknown or duplicate dependency target: {ref}")


def verify_sbom_artifacts(
    sbom_raw: bytes, trusted_sbom_sha256: str,
    ledger_raw: bytes, trusted_ledger_sha256: str,
    inventory_raw: bytes, trusted_inventory_sha256: str,
) -> dict[str, Any]:
    """Cross-bind three separate reviewed byte identities; no inferred approvals."""
    rows = read_ledger(ledger_raw, trusted_ledger_sha256)
    paths = native_paths_from_inventory(inventory_raw, trusted_inventory_sha256, rows)
    sbom = read_pinned_json(sbom_raw, trusted_sbom_sha256, label="SBOM")
    validate_sbom(sbom, rows, paths)
    return {"native_alias_coverage_match": True, "native_paths": len(paths),
            "distinct_native_digests": len(expected_native(rows, paths)),
            "sbom_sha256": trusted_sbom_sha256, "ledger_sha256": trusted_ledger_sha256,
            "inventory_sha256": trusted_inventory_sha256,
            "full_schema_validation": "not_assessed",
            "dependency_completeness": "not_assessed",
            "legal_clearance": "not_assessed"}
