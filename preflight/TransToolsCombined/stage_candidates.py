"""Stage both reviewed native candidates into disposable normalized onedir copies.

This is a current-host diagnostic only. The original copies, production locks,
upstream source, and package recipe are not modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
import stat
import sys
from typing import Any

HUB = Path(__file__).resolve().parents[2]
PROJECTION_BLOB = "026f69f4e94b1208d4d0b84091c96c607fab54eb"
REQUIRED_BLOB = "dc9eac1d2397d2c34cb3e4dd5f0718b3116e1e5e"
# Exact shared non-entry path and PE identity digests, independently derived
# from both normalized inventories in r163 artifact 17441144432.
R163_NONENTRY_PATHS = "3ac7f0b764a8144c4416bf14799481e52e010becfc464ecc4719767d4dc3d536"
R163_NONENTRY_PE = "04840cf7feeb945f65585762ff3d4127eb73c004cf977f30e77e87dde51a4f07"
# Basename/member pairs, not address-dependent map bytes, from r164 artifact
# 17462971241. The complete runtime inclusion roster was attributed in r165.
R164_MAP_INCLUDED = "3eea95adfb7f29a1d7f6bb8390244356ad78dfb198c7513ebb5171d9e0e9850c"
R164_MAP_REFERENCED = "ae20e6cbef9cbbb3df2638a1cddb0fcc80d391f6890aac991f9e2a7fefb5aa7e"
MODULE_PATHS = {
    "libsndfile": "_internal/_soundfile_data/libsndfile_x64.dll",
    "openblas_lp64": "_internal/scipy.libs/libscipy_openblas-197ee2fc9b4d071f7e048078cac74115.dll",
    "openblas_ilp64": "_internal/numpy.libs/libscipy_openblas64_-4e39871015dc1470c682dc512497ee22.dll",
    "portaudio": "_internal/_sounddevice_data/portaudio-binaries/libportaudio64bit.dll",
}
REPLACEMENTS = {
    "libsndfile": MODULE_PATHS["libsndfile"],
    "lp64": MODULE_PATHS["openblas_lp64"],
}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_digest(value: Any) -> str:
    return sha(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii"))


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verified_json(path: Path, blob: str) -> Any:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    actual = hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()
    require(actual == blob, f"Unreviewed reference bytes: {path.name}")
    return json.loads(data)


def identity(row: dict) -> dict:
    return {key: row[key] for key in ("bytes", "sha256", "machine")}


def indexed(inventory: dict) -> dict[str, dict]:
    files = inventory["files"]
    result = {row["path"]: row for row in files}
    require(len(result) == len(files) == inventory["file_count"], "Duplicate/missing inventory path")
    require(len({p.casefold() for p in result}) == len(result), "Case-colliding inventory paths")
    return result


def root_provider_rows(inventory: dict, root_names: set[str]) -> dict[str, dict]:
    """Resolve Windows DLL names without losing the exact inventory path spelling."""
    rows = indexed(inventory)  # rejects case-collisions before constructing the lookup
    folded = {path.casefold(): row for path, row in rows.items()}
    providers = {}
    for name in sorted(root_names):
        require(name == name.casefold() and "/" not in name and "\\" not in name,
                "Invalid canonical root provider name")
        row = folded.get(f"_internal/{name}")
        require(row is not None and row.get("machine") == "x64",
                f"Missing or non-x64 root provider: {name}")
        providers[name] = row
    return providers


def import_pairs(rows: list[dict], *, graph: bool) -> set[tuple[str, str]]:
    key = "name" if graph else "dll"
    return {(r[key].lower(), s) for r in rows if not graph or r["type"] == "normal" for s in r["symbols"]}


def map_digest(rows: list[dict]) -> str:
    return canonical_digest(sorted([r["basename"].lower(), m] for r in rows for m in r["members"]))


def validate_maps(sf_map: dict, lp64_map: dict) -> None:
    require(sf_map["codec_archive_name_found"] is False and sf_map["object_entries"] == 110,
            "Unreviewed libsndfile linkage-map count or codec archive")
    require(lp64_map["quadmath_member_mentions"] == 0 and lp64_map["included_libgfortran"],
            "Unexpected LP64 runtime archive references")
    require(lp64_map["included_pair_count"] == 9731 and
            map_digest(lp64_map["inclusion_table"]) == R164_MAP_INCLUDED, "LP64 inclusion roster drift")
    require(lp64_map["all_reference_pair_count"] == 9821 and
            map_digest(lp64_map["all_map_archive_references"]) == R164_MAP_REFERENCED, "LP64 map reference roster drift")


def validate_reports(projection: dict, sf: dict, lp64: dict, required: dict) -> dict[str, dict]:
    """Bind fresh reports to the prior reviewed surface, not prior output digests."""
    require(sf["pass"] and not sf["missing_sf_exports"] and not sf["unexpected_candidate_imports"],
            "Fresh libsndfile native audit failed")
    require(lp64["passed"] and lp64["named_export_sets_exact"], "Fresh LP64 ABI audit failed")
    require(sf["baseline_sf_exports"] == 41 and len(sf["candidate"]["named_exports"]) == 41,
            "Unexpected libsndfile export surface")
    require(lp64["r163_consumer_count"] == 15 and lp64["r163_required_names"] == 1644,
            "Unexpected LP64 retained consumer scope")
    names = required["required_exports"]
    require(len(names) == len(set(names)) == 1644 and required["consumer_count"] == 15,
            "Unexpected exact required export manifest")
    candidates = {}
    for key, report, size_field, import_field in (
        ("libsndfile", sf, "size", "imports"),
        ("lp64", lp64, "bytes", "normal_imports"),
    ):
        spec = projection["target_paths"][key]
        require(spec["path"] == REPLACEMENTS[key], "Unexpected projection path")
        original, candidate = report["baseline"], report["candidate"]
        require(original["sha256"] == spec["baseline"]["sha256"] and
                original[size_field] == spec["baseline"]["bytes"] and original["machine"] == "x64",
                f"{key}: original identity differs")
        require(candidate["machine"] == "x64" and candidate["sha256"] != original["sha256"] and
                candidate[size_field] > 0, f"{key}: invalid candidate identity")
        require(not original["delay_imports"] and not candidate["delay_imports"], f"{key}: delay import drift")
        require(import_pairs(candidate[import_field], graph=False) ==
                import_pairs(spec["candidate_normal_imports"], graph=False),
                f"{key}: unreviewed candidate import pair set")
        require(len(candidate["named_exports"]) == spec["named_exports_count"], f"{key}: export count drift")
        if key == "libsndfile":
            require(sorted(candidate["named_exports"]) == spec["named_exports"], "libsndfile export names drift")
        else:
            require(canonical_digest(candidate["named_exports"]) ==
                    spec["named_export_name_ordinal_forwarder_digest"], "LP64 named export/ordinal/forwarder drift")
            require(candidate["unnamed_export_ordinals"] == original["unnamed_export_ordinals"],
                    "LP64 unnamed ordinal drift")
            require(all(name in candidate["named_exports"] and candidate["named_exports"][name]["forwarder"] is None
                        for name in names), "LP64 required export missing or forwarded")
        candidates[key] = {"bytes": candidate[size_field], "sha256": candidate["sha256"], "machine": "x64"}
    return candidates


def validate_baseline(before: dict, label: str, projection: dict) -> None:
    all_rows = indexed(before)
    tree = projection["trees"][label]
    entry = tree["entry"]
    require(before["entry"] == entry and before["file_count"] == 2507 and before["pe_count"] == 282
            and before["pe_architectures"] == {"x64": 282}, f"{label}: normalized counts drift")
    require(all_rows[entry].get("machine") == "x64", f"{label}: wrong entry architecture")
    nonentry = [r for p, r in all_rows.items() if p != entry]
    require(canonical_digest(sorted(r["path"] for r in nonentry)) == R163_NONENTRY_PATHS,
            f"{label}: normalized non-entry path roster differs from r163")
    pe_rows = sorted((r for r in nonentry if r.get("machine") == "x64"), key=lambda r: r["path"])
    require(len(pe_rows) == 281 and canonical_digest(pe_rows) == R163_NONENTRY_PE,
            f"{label}: normalized non-entry PE identities differ from r163")
    for key, path in REPLACEMENTS.items():
        require(identity(all_rows[path]) == projection["target_paths"][key]["baseline"],
                f"{label}: original {key} identity differs")
    for key, prior_key in (("openblas_ilp64", "unchanged_ilp64"), ("portaudio", "unchanged_portaudio")):
        require(all_rows[MODULE_PATHS[key]] == tree[prior_key], f"{label}: unchanged {key} identity differs")


def validate_delta(before: dict, after: dict, candidates: dict[str, dict]) -> list[dict]:
    a, b = indexed(before), indexed(after)
    require(before["entry"] == after["entry"] and before["file_count"] == after["file_count"]
            and before["pe_count"] == after["pe_count"] and before["pe_architectures"] == after["pe_architectures"],
            "Candidate inventory counts or entry changed")
    require(a.keys() == b.keys(), "Candidate path roster changed")
    changed = {path for path in a if a[path] != b[path]}
    require(changed == set(REPLACEMENTS.values()), "Candidate changed unexpected or missing paths")
    for key, path in REPLACEMENTS.items():
        require(identity(b[path]) == candidates[key], f"{key}: staged identity differs from fresh report")
    return [{"before": a[p], "after": b[p]} for p in sorted(changed)]


def validate_graph(before: list[dict], after: list[dict], label: str, projection: dict,
                   required: dict) -> dict:
    a, b = ({r["path"]: r for r in rows} for rows in (before, after))
    require(len(a) == len(before) == 282 and len(b) == len(after) == 282 and a.keys() == b.keys(),
            f"{label}: PE graph roster drift")
    for path in a:
        if path not in REPLACEMENTS.values():
            require(a[path] == b[path], f"{label}: unchanged PE graph differs: {path}")
    for key, path in REPLACEMENTS.items():
        declared = import_pairs(projection["target_paths"][key]["candidate_normal_imports"], graph=False)
        require(import_pairs(b[path]["imports"], graph=True) == declared
                and all(i["type"] == "normal" for i in b[path]["imports"]),
                f"{label}: {key} staged PE descriptors differ")
    base_pairs = set().union(*(import_pairs(r["imports"], graph=True) for r in before))
    new_pairs = set().union(*(import_pairs(r["imports"], graph=True) for r in after))
    tree = projection["trees"][label]
    require(len(base_pairs) == tree["normal_import_unique_pairs_before"] and
            len(new_pairs) == tree["normal_import_unique_pairs_projected"] and
            not (new_pairs - base_pairs) and sorted(map(list, base_pairs - new_pairs)) == tree["removed_unique_pairs"],
            f"{label}: global normal-import union drift from r166 projection")
    lp_name = PurePosixPath(REPLACEMENTS["lp64"]).name
    consumers = []
    syms: set[str] = set()
    for r in after:
        for i in r["imports"]:
            require(i["name"] != PurePosixPath(REPLACEMENTS["libsndfile"]).name,
                    f"{label}: unexpected static libsndfile consumer")
            if i["name"] != lp_name:
                continue
            names = set(i["symbols"])
            syms.update(names)
            consumers.append({"path": r["path"], "sha256": r["sha256"], "kind": i["type"],
                              "provider": i["name"], "symbol_count": len(names),
                              "symbols_sha256": sha(("\n".join(sorted(names)) + "\n").encode("ascii"))})
    require(sorted(consumers, key=lambda x: x["path"]) == sorted(required["consumers"], key=lambda x: x["path"])
            and syms == set(required["required_exports"]), f"{label}: exact LP64 consumer closure drift")
    return {"before": len(base_pairs), "after": len(new_pairs), "added": [],
            "removed": sorted(map(list, base_pairs - new_pairs)), "lp64_consumers": len(consumers),
            "lp64_required_names": len(syms)}


def safe_input_file(path: Path, before_root: Path, after_root: Path) -> None:
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not path.is_symlink() and
            not getattr(info, "st_file_attributes", 0) & 0x400, "Candidate must be a regular file")
    require(not path.resolve().is_relative_to(before_root) and not path.resolve().is_relative_to(after_root),
            "Candidate source must be outside frozen trees")


def module_manifest(inventory: dict) -> dict:
    rows = indexed(inventory)
    return {"modules": {key: {k: rows[p][k] for k in ("path", "bytes", "sha256")}
                        for key, p in MODULE_PATHS.items()}}


def stage_one(root: Path, dest: Path, label: str, evidence: Path, projection: dict, required: dict,
              candidates: dict[str, dict], candidate_data: dict[str, bytes], *,
              stage_crt: Any, inspect_freeze: Any, ref_module: Any, system: Any, pefile: Any) -> tuple[dict, dict]:
    entry = projection["trees"][label]["entry"]
    old_inv = read_json(evidence / f"{label}-ucrt-after-inventory.json")
    old_graph = read_json(evidence / f"{label}-ucrt-after-graph.json")
    # Re-enumerate actual input bytes; don't trust a stale inventory or graph.
    check_path = evidence / f"{label}-combined-before-recheck.json"
    inspect_freeze.inventory(root, entry, check_path)
    before = read_json(check_path)
    require(before == old_inv, f"{label}: normalized stage changed before combined copy")
    validate_baseline(before, label, projection)
    before_graph = stage_crt.graph(root, before, pefile)
    require(before_graph == old_graph, f"{label}: preceding normalized graph changed")
    require(not dest.exists() and not dest.is_relative_to(root) and not root.is_relative_to(dest),
            "Unsafe combined staging path")
    shutil.copytree(root, dest)
    for key, rel in REPLACEMENTS.items():
        path = dest / rel
        require(sha(path.read_bytes()) == projection["target_paths"][key]["baseline"]["sha256"],
                f"{label}: copy target changed before replacement")
        require(sha(candidate_data[key]) == candidates[key]["sha256"], "Candidate bytes changed before staging")
        path.write_bytes(candidate_data[key])
    output = evidence / f"{label}-combined-inventory.json"
    inspect_freeze.inventory(dest, entry, output)
    after = read_json(output)
    delta = validate_delta(before, after, candidates)
    after_graph = stage_crt.graph(dest, after, pefile)
    stage_crt.write_json(evidence / f"{label}-combined-graph.json", after_graph)
    union = validate_graph(before_graph, after_graph, label, projection, required)

    # Recheck the existing full targeted CRT/API gate and all direct dependencies
    # of the two new DLLs on this actual current host.
    providers = {}
    for name, row in root_provider_rows(after, stage_crt.ROOT_NAMES).items():
        providers[name] = ref_module.parse_pe((dest / row["path"]).read_bytes(), pefile)
    checks = stage_crt.target_requirements(after_graph, ref_module, providers, system)
    require(sum(len(r["checks"]) for r in checks["required"].values()) ==
            projection["trees"][label]["projected_crt_api_provider_pairs"], "CRT/API provider count drift")
    candidate_checks = {}
    for key, path in REPLACEMENTS.items():
        row = next(r for r in after_graph if r["path"] == path)
        candidate_checks[key] = [ref_module.resolve_symbol(name, symbol, providers, system)
                                 for name, symbol in sorted(import_pairs(row["imports"], graph=True))]
    final_check = evidence / f"{label}-combined-final-recheck.json"
    inspect_freeze.inventory(root, entry, final_check)
    require(read_json(final_check) == before, f"{label}: normalized baseline was altered")
    stage_crt.write_json(evidence / f"{label}-combined-stage-result.json", {
        "scope": "Two exact temporary candidate replacements; current host only, not installed or production acceptance.",
        "original_unchanged": True, "before_files": before["file_count"], "after_files": after["file_count"],
        "before_pe": before["pe_count"], "after_pe": after["pe_count"], "changed": delta,
        "normal_import_union": union, "target_checks": checks, "candidate_direct_import_checks": candidate_checks,
    })
    return module_manifest(before), module_manifest(after)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("normalized_root", "combined_root", "libsndfile", "lp64", "native_report", "abi_report", "evidence"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    before = args.normalized_root.resolve()
    after = args.combined_root.resolve()
    evidence = args.evidence.resolve()
    require(before.is_dir() and evidence.is_dir() and not after.exists() and
            not after.is_relative_to(before) and not before.is_relative_to(after) and
            not evidence.is_relative_to(before) and not evidence.is_relative_to(after),
            "Unsafe normalized/combined/evidence directories")
    for path in (args.libsndfile, args.lp64):
        safe_input_file(path, before, after)
    projection = verified_json(HUB / "docs/evidence/tt-r166-combined-static-projection.json", PROJECTION_BLOB)
    required = verified_json(HUB / "preflight/TransToolsOpenBLAS/lp64-required-exports.json", REQUIRED_BLOB)
    native = read_json(args.native_report)
    abi = read_json(args.abi_report)
    candidates = validate_reports(projection, native, abi, required)
    validate_maps(read_json(args.native_report.parent / "link-map-review.json"),
                  read_json(args.abi_report.parent / "map-review.json"))
    for directory in ("TransToolsFrozen", "TransToolsCRT", "TransToolsAudio", "TransToolsOpenBLAS"):
        sys.path.insert(0, str(HUB / "preflight" / directory))
    import inspect_freeze
    import native_audit
    import pefile
    import review as openblas_review
    import review_reference as ref_module
    import stage_crt

    require(native_audit.pe_report(args.libsndfile) == native["candidate"], "Fresh libsndfile bytes do not match report")
    require(openblas_review.pe_report(args.lp64) == abi["candidate"], "Fresh LP64 bytes do not match report")
    # The libsndfile audit reports names only; additionally reject any forwarded exports.
    with pefile.PE(data=args.libsndfile.read_bytes(), fast_load=True) as pe:
        pe.parse_data_directories(directories=[0])
        require(all(not e.forwarder for e in pe.DIRECTORY_ENTRY_EXPORT.symbols if e.name is not None),
                "libsndfile forwarded export")
    data = {"libsndfile": args.libsndfile.read_bytes(), "lp64": args.lp64.read_bytes()}
    after.mkdir()
    system = ref_module.SystemResolver()
    try:
        manifests = [stage_one(before / name, after / name, label, evidence, projection, required, candidates, data,
                               stage_crt=stage_crt, inspect_freeze=inspect_freeze, ref_module=ref_module,
                               system=system, pefile=pefile)
                     for name, label in (("TransTools", "app"), ("TransToolsProbe", "probe"))]
    finally:
        system.close()
    require(manifests[0] == manifests[1], "App and probe native identities differ")
    stage_crt.write_json(evidence / "combined-expected-baseline.json", manifests[0][0])
    stage_crt.write_json(evidence / "combined-expected-candidate.json", manifests[0][1])


if __name__ == "__main__":
    main()
