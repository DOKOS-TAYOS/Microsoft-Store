"""One current-host System32 probe of a pinned historical import roster.

There is deliberately no application path, actual-tree or candidate policy
input. This cannot validate the final release, minimum Windows, packaged
providers, transitive/dynamic loads, activation contexts or installation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import types
import zipfile

SCHEMA = "tt-r173-historical-provider-roster-v1"
REPORT_SCHEMA = "tt-r173-historical-provider-probe-v1"
SOURCE = {
    "run_id": 50906830201,
    "artifact_id": 17486751344,
    "artifact_bytes": 3086399,
    "artifact_sha256": "6b354a19c8f55aa88825aa4728d0cc1cd5e54805b8f9a1c249e41ffdffad5cf9",
    "inventory_sha256": "25f09b1b7db833359eba46f42b59a16dff67dd591599463763d3b67669e10ce1",
    "graph_sha256": "50ce9e339afeb479e0813735715825a1cf47bffe5492d7c1d68a80f7075d6006",
    "ledger_sha256": "959ab693c8345cb403e0d9462952143a860c40c3140eb4d1e0b428310a3bf024",
    "observed_files": 2507,
    "observed_x64_pe_paths": 282,
}
HOST_VERSION = [10, 0, 26100]
# Pinned exact source bytes from integrated r170 (commit fb97aee...).
# Insertion order is the dependency order for direct source execution.
MODULE_PINS = {
    "final_file_ledger": "a84a211593614e810656b8a42c775b544444737a01762e79d92dc041f64258f0",
    "sbom_aliases": "db565aa9bf1fdf18d0c3f1dec6ffc6f0354c61967784c96ba32634486166523c",
    "manifest_contract": "4d08bda7ae5029876c4f48c5866da0f8bf2e379a61141e7bd2c14795b0cd0f60",
    "notice_bundle": "2fc8e2058db7c94e88afd0eb88c536535d78a94878690cce47fda69efaaf6188",
    "source_materials": "95af88a84e2b923e7b1010ef156afafc3608e1bb305b8d0887ae5f4e491008f9",
    "package_postflight": "09d3ba300a505ff73f81531891552b3ab1ef2eb99ca249c2445649018bcd26e1",
    "review_candidate": "de952b4f148815846b62541f667d4d1cb131856537f0d349aa4a2b5e395a017e",
    "system_provider_gate": "f9fce59a43b022714040cdc43ff4c3080fe2d1286a5c113c315bfa5bedd8609b",
}
ROSTER_SHA256 = "34e98940feab11c0be1c993f3ef9a8439e9a6b8a332a76e291acc174e58e8b4e"


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def encode(value) -> bytes:
    return (json.dumps(value, sort_keys=True, ensure_ascii=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def release_sources(release_dir: Path) -> dict:
    """Check all pinned transitive release-module bytes before executing any."""
    root = Path(release_dir).resolve(strict=True)
    require(root.is_dir(), "Trusted release module directory is missing")
    result = {}
    for name, digest in MODULE_PINS.items():
        path = root / (name + ".py")
        require(path.is_file() and path.resolve(strict=True) == path and not path.is_symlink(),
                "Release module path is not a direct expected file")
        require(path.stat().st_size <= 1024 * 1024, "Release module exceeds size limit")
        raw = path.read_bytes()
        require(sha(raw) == digest, f"Trusted release module identity differs: {name}")
        result[name] = (path, raw)
    return result


def load_release_modules(release_dir: Path) -> dict:
    """Use only the exact pinned source, not a sys.path search or .pyc cache."""
    sources = release_sources(release_dir)
    require(not set(sources).intersection(sys.modules),
            "Use a fresh process; release-module name already loaded")
    modules = {}
    try:
        for name, (path, raw) in sources.items():
            module = types.ModuleType(name)
            module.__file__ = str(path)
            sys.modules[name] = module
            modules[name] = module
            exec(compile(raw, str(path), "exec"), module.__dict__)
    except BaseException:
        for name in modules:
            del sys.modules[name]
        raise
    return modules


def pairs(rows: list) -> list:
    return [[r["dll"], r["symbol"]] for r in rows]


def derive_roster(artifact: Path, modules: dict) -> dict:
    """Offline derivation from the exact retained r168 text-only ZIP."""
    artifact = Path(artifact)
    require(artifact.stat().st_size == SOURCE["artifact_bytes"], "Artifact size differs")
    artifact_raw = artifact.read_bytes()
    require(sha(artifact_raw) == SOURCE["artifact_sha256"], "Historical artifact SHA differs")
    # Read the same hash-checked bytes; nothing is extracted.
    import io
    with zipfile.ZipFile(io.BytesIO(artifact_raw)) as z:
        names = z.namelist()
        require(len(names) == len(set(names)) == 71 and z.testzip() is None,
                "Historical text archive closure differs")
        inv_raw = z.read("combined-evidence/app-combined-inventory.json")
        graph_raw = z.read("combined-evidence/app-combined-graph.json")
    ledger = modules["final_file_ledger"]
    provider = modules["system_provider_gate"]
    inventory = ledger.read_pinned_json(inv_raw, SOURCE["inventory_sha256"], label="r168 inventory")
    ledger_raw = ledger.encode_ledger([
        {k: row[k] for k in ("path", "bytes", "sha256")} for row in inventory["files"]
    ])
    require(sha(ledger_raw) == SOURCE["ledger_sha256"], "Historical projected ledger identity differs")
    require(inventory["file_count"] == SOURCE["observed_files"] and
            inventory["pe_count"] == SOURCE["observed_x64_pe_paths"], "Historical inventory count differs")
    req = provider.derive_requirements(ledger_raw, SOURCE["ledger_sha256"],
                                       inv_raw, SOURCE["inventory_sha256"],
                                       graph_raw, SOURCE["graph_sha256"])
    external = req["external_pairs"]
    require(len(external) == 1293 and
            {r["dll"] for r in external} == provider.SYSTEM_NAMES | {"comctl32.dll", "tbb12.dll"},
            "Historical external pair scope differs")
    common = [r for r in external if r["dll"] == "comctl32.dll"]
    tbb = [r for r in external if r["dll"] == "tbb12.dll"]
    require(len(tbb) == 21 and all(r["normal_consumers"] == [provider.TBB_CONSUMER]
                                 and not r["delay_consumers"] for r in tbb),
            "Historical optional TBB consumer scope differs")
    packed = pairs(req["packaged_basename_pairs"])
    roster = {
        "schema": SCHEMA,
        "historical_graph_only": True,
        "source": SOURCE,
        "host_build": HOST_VERSION,
        "system32_pairs": pairs([r for r in external if r["dll"] in provider.SYSTEM_NAMES]),
        "activation_context_pending": pairs(common),
        "optional_feature_pending": pairs(tbb),
        "packaged_basename_pairs": {"count": len(packed), "compact_pairs_sha256": sha(encode(packed))},
    }
    validate_roster(roster, provider)
    return roster


def validate_roster(roster: dict, provider) -> None:
    require(type(roster) is dict and set(roster) == {
        "schema", "historical_graph_only", "source", "host_build", "system32_pairs",
        "activation_context_pending", "optional_feature_pending", "packaged_basename_pairs"},
        "Unexpected historical roster schema")
    require(roster["schema"] == SCHEMA and roster["historical_graph_only"] is True
            and roster["source"] == SOURCE and roster["host_build"] == HOST_VERSION,
            "Historical roster scope or identity differs")
    groups = (("system32_pairs", 1267, provider.SYSTEM_NAMES),
              ("activation_context_pending", 5, {"comctl32.dll"}),
              ("optional_feature_pending", 21, {"tbb12.dll"}))
    for key, length, names in groups:
        rows = roster[key]
        require(type(rows) is list and len(rows) == length, "Historical roster count differs")
        for pair in rows:
            require(type(pair) is list and len(pair) == 2, "Invalid historical pair")
            dll, symbol = pair
            require(provider.dll_name(dll) in names, "Unreviewed historical DLL name")
            provider.symbol_name(symbol)
            if key == "system32_pairs":
                require(not symbol.startswith("#"), "System32 ordinal outside this probe")
        require(rows == sorted(rows) and len({tuple(r) for r in rows}) == length
                and {r[0] for r in rows} == names, "Historical pair order/roster differs")
    require([r[1] for r in roster["activation_context_pending"]] ==
            ["#380", "#410", "#412", "#413", "InitCommonControlsEx"], "Common Controls scope differs")
    tbb_symbols = [r[1] for r in roster["optional_feature_pending"]]
    require(sha(("\n".join(sorted(tbb_symbols)) + "\n").encode("ascii")) == provider.TBB_SYMBOLS_SHA,
            "Optional TBB symbol roster differs")
    packed = roster["packaged_basename_pairs"]
    require(type(packed) is dict and set(packed) == {"count", "compact_pairs_sha256"}
            and packed["count"] == 3573 and provider.SHA256.fullmatch(packed["compact_pairs_sha256"]) is not None,
            "Packaged baseline pair observation differs")


def read_roster(raw: bytes, modules: dict) -> dict:
    require(type(raw) is bytes and len(raw) <= 256 * 1024 and sha(raw) == ROSTER_SHA256,
            "Pinned historical roster bytes differ")
    roster = modules["final_file_ledger"].read_pinned_json(raw, ROSTER_SHA256, label="Historical roster")
    require(encode(roster) == raw, "Historical roster is not canonical")
    validate_roster(roster, modules["system_provider_gate"])
    return roster


def failure_detail(exc: ValueError | OSError) -> dict:
    result = {"exception": type(exc).__name__}
    if isinstance(exc, OSError):
        # Do not expose host paths from OSError filenames.
        for key in ("winerror", "errno"):
            number = getattr(exc, key, None)
            if type(number) is int:
                result[key] = number
    else:
        message = str(exc)
        if len(message) <= 512 and message.isprintable() and "/" not in message and "\\" not in message:
            result["reason"] = message
    return result


def evaluate_historical(roster: dict, provider, resolver) -> dict:
    """Call only the 1267 direct System32 pairs; no claim about supplied resolver."""
    validate_roster(roster, provider)
    resolved, failed = [], []
    for dll, symbol in roster["system32_pairs"]:
        record = {"dll": dll, "symbol": symbol}
        try:
            result = resolver(dll, symbol)
            require(type(result) is dict and set(result) == {"loaded_module", "export_owner"},
                    "Resolver result schema differs")
            module = provider.dll_name(result["loaded_module"])
            owner = provider.dll_name(result["export_owner"])
            resolved.append(dict(record, loaded_module=module, export_owner=owner))
        except (ValueError, OSError) as exc:
            failed.append(dict(record, error=failure_detail(exc)))
    require(len(resolved) + len(failed) == 1267, "Direct result count differs")
    return {
        "system32_pairs_checked": len(resolved) + len(failed),
        "system32_pairs_resolved": len(resolved),
        "system32_pairs_failed": len(failed),
        "resolved": resolved,
        "failures": failed,
        "all_direct_system32_pairs_resolved": not failed,
        "activation_context_pending": roster["activation_context_pending"],
        "optional_feature_pending": roster["optional_feature_pending"],
        "packaged_basename_pairs_not_probed": roster["packaged_basename_pairs"],
        "external_scope_complete": False,
        "actual_frozen_tree_verified": False,
        "final_candidate_validated": False,
        "packaged_providers_validated": False,
        "minimum_windows_validated": False,
        "dynamic_or_transitive_loads_validated": False,
        "installed_acceptance": False,
    }


def require_host(host: list[int]) -> None:
    require(host == HOST_VERSION, "Current host is not native Windows build 10.0.26100")


def run_windows_historical(*, raw: bytes, modules: dict) -> dict:
    """No app/PE path input; current Windows host direct calls only."""
    roster = read_roster(raw, modules)
    provider = modules["system_provider_gate"]
    require(os.name == "nt" and sys.flags.isolated == 1, "Use a fresh Windows Python -I process")
    host, revision = provider.windows_host_version()
    require_host(host)
    # System32Resolver further checks native AMD64 (not ARM64/WOW emulation),
    # uses the restricted System32-only loader, and verifies module/export owner.
    resolver = provider.System32Resolver({p[0] for p in roster["system32_pairs"]})
    try:
        result = evaluate_historical(roster, provider, resolver)
    finally:
        resolver.close()
    python_os = sys.getwindowsversion()
    return dict(result, schema=REPORT_SCHEMA,
                scope="Historical r168 graph-current host direct System32 resolution only; no app or packaged DLL load",
                source=SOURCE, roster_sha256=ROSTER_SHA256, release_module_sha256=MODULE_PINS,
                host_version=host, host_servicing_revision=revision, native_amd64_verified=True,
                python_version=list(sys.version_info[:3]), python_isolated=True,
                python_reported_os_version=[python_os.major, python_os.minor, python_os.build],
                python_platform_version=list(python_os.platform_version))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roster", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args(argv)
    require(os.name == "nt" and sys.flags.isolated == 1, "Use a fresh Windows Python -I process")
    require(not args.report.exists() and not args.report.is_symlink(), "Report must be a new file")
    require(args.roster.stat().st_size <= 256 * 1024, "Historical roster exceeds bounds")
    raw = args.roster.read_bytes()
    require(sha(raw) == ROSTER_SHA256, "Pinned historical roster bytes differ")
    # Explicit trusted path relative to the installed script location, never CWD.
    release_dir = Path(__file__).resolve().parents[2] / "release" / "TransTools"
    modules = load_release_modules(release_dir)
    result = run_windows_historical(raw=raw, modules=modules)
    with args.report.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, sort_keys=True, indent=2, allow_nan=False)
        out.write("\n")
    print(f"Historical r168 direct System32: {result['system32_pairs_resolved']}/1267; "
          "Common Controls 5 and TBB 21 remain pending; no minimum/final-candidate claim.")
    return 0 if result["all_direct_system32_pairs_resolved"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
