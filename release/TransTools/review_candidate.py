"""Read-only composition of reviewed TT payload evidence gates.

No build, copy, signing, install, upload or legal determination. Inputs and
trusted digests must come from an independent review of the same candidate.
"""
from __future__ import annotations

import json
from pathlib import Path
import struct
from typing import Any

from final_file_ledger import (
    SHA256, ledger_digest, read_ledger, read_pinned_json,
    relative_path, safe_stat,
)
from manifest_contract import verify_inputs
from notice_bundle import canonical_components, verify_notice_bundle, verify_notice_payload_rows
from package_postflight import staged_ledger, verify_unsigned
from sbom_aliases import native_paths_from_inventory, validate_sbom
from source_materials import (verify_source_materials, verify_private_payload_separation,
                              verify_no_private_material_in_payload)

SCHEMA = "tt-candidate-review-v1"
EVIDENCE = frozenset({"freeze_ledger", "native_inventory", "manifest_contract", "notice_manifest",
                      "notice_components", "source_manifest", "sbom"})
PORTAUDIO = "_internal/_sounddevice_data/portaudio-binaries/libportaudio64bit.dll"
PORTAUDIO_SHA = "ec080194f01e4095c7fb43dbd7ed05af922c5b34295056a9ff56782741d65481"
NATIVE_SUFFIXES = {".exe", ".dll", ".pyd", ".ocx", ".sys", ".cpl"}


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def encode_plan(value: Any) -> bytes:
    require(type(value) is dict and set(value) == {"schema", "evidence_sha256", "notice_root"}
            and value["schema"] == SCHEMA, "Invalid candidate review plan")
    digests = value["evidence_sha256"]
    require(type(digests) is dict and set(digests) == EVIDENCE
            and all(type(v) is str and SHA256.fullmatch(v) for v in digests.values()),
            "Reviewed plan must pin all seven evidence identities")
    root = relative_path(value["notice_root"])
    require(root not in {"TransTools.exe"} and "/" not in root,
            "Notice bundle must use its independently reviewed single root directory")
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                       allow_nan=False) + "\n").encode("utf-8")


def read_plan(raw: bytes, trusted_sha256: str) -> dict:
    value = read_pinned_json(raw, trusted_sha256, label="Candidate review plan")
    require(encode_plan(value) == raw, "Candidate review plan is not canonical")
    return value


def pe_machine(path: Path, size: int) -> str | None:
    """Classify PE header only, including files with nonstandard suffixes."""
    safe_stat(path, directory=False)
    with path.open("rb") as f:
        first = f.read(64)
        if first[:2] != b"MZ":
            require(path.suffix.casefold() not in NATIVE_SUFFIXES,
                    f"Expected PE header: {path.name}")
            return None
        require(len(first) == 64, f"Truncated MZ header: {path.name}")
        offset = struct.unpack_from("<I", first, 60)[0]
        require(64 <= offset <= size - 26, f"Invalid PE offset: {path.name}")
        f.seek(offset)
        head = f.read(26)
        require(len(head) == 26 and head[:4] == b"PE\0\0", f"Invalid PE signature: {path.name}")
        machine = struct.unpack_from("<H", head, 4)[0]
        optsize = struct.unpack_from("<H", head, 20)[0]
        flags = struct.unpack_from("<H", head, 22)[0]
        require(machine == 0x8664 and optsize >= 2 and offset + 24 + optsize <= size
                and flags & 2 != 0 and struct.unpack_from("<H", head, 24)[0] == 0x20B,
                f"Expected executable x64 PE32+ header: {path.name}")
        return "x64"


def verify_native_inventory(frozen: Path, rows: list[dict], inventory_raw: bytes,
                            trusted_inventory_sha256: str) -> list[str]:
    """Reconcile complete pinned inventory and re-read actual native headers."""
    native = native_paths_from_inventory(inventory_raw, trusted_inventory_sha256, rows)
    observed = []
    for r in rows:
        rel = r["path"]
        require(Path(rel).name.casefold() != "transtoolsprobe.exe", "Console probe is not release payload")
        if pe_machine(frozen.joinpath(*rel.split("/")), r["bytes"]):
            observed.append(rel)
    require(observed == native, "Actual PE classification differs from reviewed inventory")
    inventory = read_pinned_json(inventory_raw, trusted_inventory_sha256, label="Native inventory")
    audio = inventory["portaudio"]
    variants = [r["path"] for r in rows if Path(r["path"]).name.casefold().startswith("libportaudio")]
    require(variants == [PORTAUDIO] and audio["sha256"] == PORTAUDIO_SHA and audio["bytes"] == 307712,
            "Expected exact selected non-ASIO PortAudio only")
    return native


def verify_candidate(*, plan_raw: bytes, trusted_plan_sha256: str, evidence: dict[str, bytes],
                     frozen: Path, assets: Path, private_sources: Path) -> dict:
    plan = read_plan(plan_raw, trusted_plan_sha256)
    pins = plan["evidence_sha256"]
    require(type(evidence) is dict and set(evidence) == EVIDENCE, "Missing or unexpected review evidence")
    parsed = {k: read_pinned_json(evidence[k], pins[k], label=k) for k in sorted(EVIDENCE)}
    frozen, assets, private_sources = map(Path, (frozen, assets, private_sources))
    verify_private_payload_separation(private_sources, frozen)
    verify_private_payload_separation(private_sources, assets)
    verify_private_payload_separation(assets, frozen)
    rows = read_ledger(evidence["freeze_ledger"], pins["freeze_ledger"])
    manifest_result = verify_inputs(evidence["manifest_contract"], pins["manifest_contract"],
                                    frozen=frozen, frozen_ledger_raw=evidence["freeze_ledger"],
                                    frozen_ledger_sha256=pins["freeze_ledger"], assets_directory=assets)
    native = verify_native_inventory(frozen, rows, evidence["native_inventory"], pins["native_inventory"])
    validate_sbom(parsed["sbom"], rows, native)
    roster = canonical_components(parsed["notice_components"])
    verify_notice_payload_rows(evidence["notice_manifest"], pins["notice_manifest"], roster,
                               evidence["freeze_ledger"], pins["freeze_ledger"], plan["notice_root"])
    notice_result = verify_notice_bundle(frozen / plan["notice_root"], evidence["notice_manifest"],
                                         pins["notice_manifest"], roster)
    source_result = verify_source_materials(private_sources, evidence["source_manifest"],
                                           pins["source_manifest"], pins["freeze_ledger"])
    verify_no_private_material_in_payload(parsed["source_manifest"], rows)
    private_ids = {(r["bytes"], r["sha256"]) for r in parsed["source_manifest"]["materials"]}
    staged = staged_ledger(evidence["freeze_ledger"], pins["freeze_ledger"],
                           evidence["manifest_contract"], pins["manifest_contract"])
    require(not any((r["bytes"], r["sha256"]) in private_ids
                    for r in read_ledger(staged, ledger_digest(staged))),
            "Private material bytes appear in reviewed staged payload")
    return {"scope": "Read-only reviewed input composition; no release authorization",
            "technical_input_match": True, "review_plan_sha256": trusted_plan_sha256,
            "freeze_ledger_sha256": pins["freeze_ledger"], "staged_ledger_sha256": ledger_digest(staged),
            "manifest_sha256": manifest_result["manifest_sha256"], "native_paths": len(native),
            "frozen_files": len(rows), "native_alias_coverage_verified": True,
            "notice_result": notice_result, "source_result": source_result,
            "sdk_validated": False, "minimum_windows_validated": False, "installed": False,
            "legal_clearance": "not_assessed", "production_build_authorized": False,
            "distribution_authorized": False}


def verify_candidate_and_unsigned_package(*, plan_raw: bytes, trusted_plan_sha256: str,
                                          evidence: dict[str, bytes], frozen: Path,
                                          assets: Path, private_sources: Path,
                                          package: Path, package_size: int, package_sha256: str,
                                          staged_raw: bytes, trusted_staged_sha256: str) -> dict:
    """Reverify the same reviewed inputs before inspecting an exact unsigned package.

    Staged and package pins must be reviewed independently, not computed from
    whatever file happens to be available. Still not full SDK/MSIX validation.
    """
    review = verify_candidate(plan_raw=plan_raw, trusted_plan_sha256=trusted_plan_sha256,
                              evidence=evidence, frozen=frozen, assets=assets,
                              private_sources=private_sources)
    require(review["staged_ledger_sha256"] == trusted_staged_sha256,
            "Reviewed staged ledger is not the exact candidate composition")
    pins = read_plan(plan_raw, trusted_plan_sha256)["evidence_sha256"]
    package_result = verify_unsigned(package, package_size, package_sha256,
                                     staged_raw, trusted_staged_sha256,
                                     frozen_raw=evidence["freeze_ledger"],
                                     frozen_sha=pins["freeze_ledger"],
                                     contract_raw=evidence["manifest_contract"],
                                     contract_sha=pins["manifest_contract"])
    return {"candidate_review": review, "unsigned_package_review": package_result}
