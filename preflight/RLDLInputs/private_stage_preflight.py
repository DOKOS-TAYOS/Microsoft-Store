"""Private RL/DL stage readiness check; no freezer, pack, signing or upload.

Default: read-only. Actual staging needs explicit authorization and two new
directories. Any failure stops; preserve the copies for review, do not retry.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

import cp314_pack_only as gate
import stage_app_local_crt as native
from cp314_recipe_preflight import require_target
from private_candidate_preflight import add_notices, input_notices, require_metadata
from validate_integrated_recipe import check_source
from verify_release_notices import normalized, require, review_notices


def notice_key(path: str) -> str:
    pieces = path.split("/", 3)
    if len(pieces) == 4 and pieces[:2] == ["licenses", "dependencies"]:
        pieces[2] = normalized(pieces[2])
    return "/".join(pieces)


def preflight(app, source, raw, redist, runtime, wheels, expected_raw, entry):
    require_target()
    spec = check_source(app, source)
    require_metadata(app, source)
    gate.separate(raw, redist, runtime, wheels)
    before = gate.ledger(raw)
    gate.require_hash(gate.fingerprint(before), expected_raw, "raw")
    forbidden = gate.METADATA | {"AppxManifest.xml", "AppxSignature.p7x", "Assets"}
    if any(
        p.split("/")[0].casefold() in {m.casefold() for m in forbidden}
        or p.casefold().startswith("licenses/native/openblas/")
        for p in before
    ):
        raise ValueError("Require untouched or notice-only recovered raw onedir")
    gate.require_hash(before[f"{gate.APP[app][0]}.exe"]["sha256"], entry, "entry")
    exclusion = gate.require_exclusions(raw, app, entry, before)
    required = input_notices(app, runtime, wheels)
    by_key = {}
    for path, row in before.items():
        key = notice_key(path)
        if key in by_key:
            raise ValueError("Duplicate notice attribution")
        by_key[key] = row
    for path, data in required.items():
        row = by_key.get(notice_key(path))
        if row is not None and row != {"bytes": len(data), "sha256": gate.sha(data)}:
            raise ValueError(f"Conflicting existing notice: {path}")
    for path, digest in spec["project_notice_sha256"].items():
        require(before, f"licenses/{path}", digest)
    openblas = gate.openblas_notice_rows(before)
    gate.require_hash(
        gate.file_sha(gate.REFERENCE / "openblas-win-amd64-LICENSE.txt"),
        gate.NOTICE_SHA,
        "OpenBLAS notice",
    )
    gate.compiler_notice_bytes()
    canonical, inspect_pe, _, _, notice_path, _, _ = native.native_tools()
    if notice_path in before:
        raise ValueError("Unexpected prior binary modification notice")
    provider = native.check_provider(
        redist, inspect_pe, json.loads(native.REFERENCE.read_bytes())["provider"]
    )
    consumers = native.check_alias_input(
        before, app, canonical, json.loads(native.ALIAS_REFERENCE.read_bytes())
    )
    if gate.ledger(raw) != before:
        raise ValueError("Raw changed during preflight")
    result = {
        "scope": "private stage input readiness only; not staging or rights approval",
        "app": app,
        "version": spec["proposed_store_version"],
        "raw_sha256": expected_raw,
        "entry_sha256": entry,
        "exclusions": exclusion,
        "required_notice_count": len(required),
        "openblas": openblas,
        "provider": provider,
        "consumers": consumers,
    }
    return result, before, required


def execute(args):
    source = args.source.resolve()
    if args.stage:
        if os.environ.get("STORE_CP314_NATIVE_STAGE_AUTHORIZED") != "1":
            raise ValueError(
                "Separate explicit private native staging authorization required"
            )
        if args.initial is None or args.final is None:
            raise ValueError("Require two new independent stage directories")
        gate.separate(
            args.raw, args.redist, args.runtime, args.wheels, args.initial, args.final
        )
        gate.separate(source, args.initial, args.final)
        if args.initial.exists() or args.final.exists():
            raise ValueError("Require unused stage directories")
    elif args.initial is not None or args.final is not None:
        raise ValueError("Stage destinations require --stage")
    result, before, required = preflight(
        args.app,
        source,
        args.raw,
        args.redist,
        args.runtime,
        args.wheels,
        args.raw_sha256,
        args.entry_sha256,
    )
    if not args.stage:
        return result
    initial, final = args.initial.resolve(), args.final.resolve()
    version = result["version"]
    gate.stage_copy(args.raw, initial, args.raw_sha256)
    add_notices(initial, required)
    # This reviewed branch returns after assets and manifest; no freezer.
    subprocess.run(
        [
            sys.executable,
            str(source / "scripts/build_store.py"),
            "--stage-metadata",
            str(initial),
        ],
        cwd=source,
        env=dict(
            os.environ,
            STORE_CP314_CONSTRUCTION_AUTHORIZED="1",
            STORE_CP314_PACK_AUTHORIZED="0",
        ),
        check=True,
        # Keep the stage result stdout machine-readable JSON.
        stdout=sys.stderr,
    )
    initial_files = gate.ledger(initial)
    review_notices(before, initial_files, initial, args.app, version)
    gate.validate_manifest(
        (initial / "AppxManifest.xml").read_bytes(), args.app, version, "app-local"
    )
    initial_sha = gate.fingerprint(initial_files)
    adjustment = native.stage(
        initial, final, args.redist, args.app, version, initial_sha
    )
    report = gate.review(
        args.raw, final, args.app, version, "app-local", args.raw_sha256
    )
    report["final_exclusions"] = gate.require_exclusions(
        final, args.app, args.entry_sha256, report["stage"]
    )
    if gate.ledger(initial) != initial_files or gate.ledger(args.raw) != before:
        raise ValueError("Original or initial stage changed")
    result.update(
        {
            "scope": "private staged copy only; not pack, ABI or distribution clearance",
            "initial_sha256": initial_sha,
            "adjustment": adjustment,
            "stage_review": report,
        }
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", choices=gate.APP, required=True)
    for name in ("source", "raw", "redist", "runtime", "wheels"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--raw-sha256", required=True)
    parser.add_argument("--entry-sha256", required=True)
    parser.add_argument("--stage", action="store_true")
    parser.add_argument("--initial", type=Path)
    parser.add_argument("--final", type=Path)
    args = parser.parse_args()
    print(gate.json_bytes(execute(args)).decode(), end="")


if __name__ == "__main__":
    main()
