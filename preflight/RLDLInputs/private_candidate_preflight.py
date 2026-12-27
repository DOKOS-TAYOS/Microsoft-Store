"""Private pre-freeze notice/metadata gate and notice-only recovery.

Default is a dry-run; the separately authorized launch uses the existing
freeze-only builder once. Never invokes MakeAppx or the application. Recovery
creates a new copy with only notices added, preserving the original raw bytes.
"""

from __future__ import annotations

import argparse
import importlib.metadata as md
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

import tomllib
from cp314_pack_only import fingerprint, ledger, require_hash, separate, sha
from cp314_recipe_preflight import require_target
from validate_integrated_recipe import APPS, ROOT, check_source
from verify_release_notices import (
    RUNTIME_PREVIEW_SHA,
    WHEEL_GATE_SHA,
    WHEEL_PREVIEW_SHA,
    normalized,
    review_notices,
)


# Both JSON bytes and each declared text must match the reviewed fingerprints.
def read_exact(path: Path, expected: str, size: int | None = None) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing/nonregular notice: {path.name}")
    data = path.read_bytes()
    if sha(data) != expected or (size is not None and len(data) != size):
        raise ValueError(f"Unreviewed notice bytes: {path.name}")
    return data


def input_notices(app: str, runtime: Path, wheels: Path) -> dict[str, bytes]:
    # Reject unsafe/linked trees before opening any indexed member.
    ledger(runtime)
    ledger(wheels)
    runtime_index = read_exact(runtime / "PREVIEW_ONLY.json", RUNTIME_PREVIEW_SHA)
    read_exact(wheels / "PREVIEW_ONLY.json", WHEEL_PREVIEW_SHA)
    gate = json.loads(read_exact(ROOT / "wheel-notice-gate.json", WHEEL_GATE_SHA))
    result = {"licenses/runtime/REFERENCE_INDEX.json": runtime_index}
    for row in json.loads(runtime_index)["files"]:
        result[f"licenses/runtime/{row['path']}"] = read_exact(
            runtime / row["path"], row["sha256"], row["bytes"]
        )
    for group in (app, "tools"):
        for wheel in gate["groups"][group]:
            for n in wheel["notices"]:
                member = f"{wheel['name']}/{n['member']}"
                result[f"licenses/dependencies/{member}"] = read_exact(
                    wheels / group / member, n["sha256"], n["bytes"]
                )
    return result


def require_metadata(app: str, source: Path) -> None:
    project = tomllib.loads((source / "pyproject.toml").read_text(encoding="utf-8"))[
        "project"
    ]
    expected = {}
    for group in (app, "tools"):
        for line in (
            (ROOT / f"{group}-evidence/requirements.lock.txt").read_text().splitlines()
        ):
            if line and not line.startswith("#"):
                match = re.fullmatch(
                    r"([^=]+)==([^ ]+) --hash=sha256:[a-f0-9]{64}", line
                )
                if match is None:
                    raise ValueError("Unexpected lock syntax")
                name, version = match.groups()
                expected[normalized(name)] = version
    project_name = normalized(project["name"])
    expected[project_name] = project["version"]
    actual = {}
    for dist in md.distributions():
        name = normalized(dist.metadata["Name"])
        if name in actual:
            raise ValueError(f"Duplicate installed distribution: {name}")
        actual[name] = dist.version
    if actual != expected:
        differing = sorted(
            k
            for k in actual.keys() | expected.keys()
            if actual.get(k) != expected.get(k)
        )
        raise ValueError(
            f"Unexpected installed environment (including local metadata): {differing}"
        )
    dist = md.distribution(project["name"])
    direct = json.loads(dist.read_text("direct_url.json") or "{}")
    if direct.get("url") != source.as_uri() or direct.get("dir_info", {}).get(
        "editable"
    ):
        raise ValueError(
            "Local project metadata must come from the exact non-editable source checkout"
        )


def add_notices(destination: Path, required: dict[str, bytes]) -> None:
    # Preserve the builder's spelling/case for existing wheel attribution.
    def key(path: str) -> str:
        parts = path.split("/", 3)
        if len(parts) == 4 and parts[:2] == ["licenses", "dependencies"]:
            return "/".join([*parts[:2], normalized(parts[2]), parts[3]])
        return path

    existing = {}
    for path in ledger(destination):
        identity = key(path)
        if identity in existing:
            raise ValueError(f"Duplicate notice attribution: {path}")
        existing[identity] = path
    for path, data in required.items():
        prior = existing.get(key(path))
        if prior is not None:
            if (destination / prior).read_bytes() != data:
                raise ValueError(f"Conflicting existing notice: {prior}")
        else:
            target = destination / path
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as stream:
                stream.write(data)


def prepared_notices(
    app: str, source: Path, runtime: Path, wheels: Path, destination: Path
) -> dict:
    require_target()
    spec = check_source(app, source)
    require_metadata(app, source)
    expected = input_notices(app, runtime, wheels)
    module_spec = importlib.util.spec_from_file_location(
        "reviewed_store_builder", source / "scripts/build_store.py"
    )
    if module_spec is None or module_spec.loader is None:
        raise ValueError("Cannot load reviewed builder")
    module = importlib.util.module_from_spec(module_spec)
    with patch.object(sys, "dont_write_bytecode", True):
        module_spec.loader.exec_module(module)
    # Exercise the actual post-freeze copy function *before* consuming an attempt.
    with patch.dict(
        "os.environ",
        {
            "STORE_CP314_NOTICE_PREVIEW": str(runtime),
            "STORE_CP314_NOTICE_PREVIEW_SHA256": RUNTIME_PREVIEW_SHA,
            "STORE_CP314_CONSTRUCTION_AUTHORIZED": "0",
        },
    ):
        module.copy_notices(destination)
    add_notices(destination, expected)
    files = ledger(destination)
    review_notices({}, files, destination, app, spec["proposed_store_version"])
    return files


def copy_recovered(
    raw: Path, destination: Path, notices: Path, expected_raw: str
) -> dict:
    separate(raw, destination, notices)
    if destination.exists():
        raise FileExistsError("Choose a new private recovery directory")
    before = ledger(raw)
    require_hash(fingerprint(before), expected_raw, "raw")
    required = {p: (notices / p).read_bytes() for p in ledger(notices)}
    if any(not p.startswith("licenses/") for p in required):
        raise ValueError("Recovery may add notices only")
    shutil.copytree(raw, destination)
    if ledger(destination) != before:
        raise ValueError("Copy differs")
    add_notices(destination, required)
    after = ledger(destination)
    if ledger(raw) != before or any(after.get(p) != row for p, row in before.items()):
        raise ValueError("Original raw or retained bytes changed")
    added = sorted(after.keys() - before.keys())
    if any(not p.startswith("licenses/") for p in added):
        raise ValueError("Non-notice recovery change")
    return {
        "original_raw_sha256": expected_raw,
        "recovered_sha256": fingerprint(after),
        "added": added,
    }


def launch_once(source: Path, runtime: Path, record: Path) -> int:
    if os.environ.get("STORE_CP314_CONSTRUCTION_AUTHORIZED") != "1":
        raise ValueError("Separate explicit private freeze authorization required")
    if record.exists():
        raise FileExistsError("Attempt record already exists; do not retry")
    # Keep the attempt record away from the adapted source/build output.
    separate(source, record)
    with record.open("x", encoding="utf-8") as f:
        f.write("AUTHORIZED_FREEZE_STARTED\n")
    env = dict(
        os.environ,
        STORE_CP314_NOTICE_PREVIEW=str(runtime),
        STORE_CP314_NOTICE_PREVIEW_SHA256=RUNTIME_PREVIEW_SHA,
    )
    result = subprocess.run(
        [sys.executable, str(source / "scripts/build_store.py"), "--freeze-only"],
        cwd=source,
        env=env,
        check=False,
    )
    with record.open("a", encoding="utf-8") as f:
        f.write(f"RETURN_CODE={result.returncode}\n")
    return result.returncode


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--app", choices=APPS, required=True)
    p.add_argument("--source", type=Path, required=True)
    p.add_argument("--runtime-preview", type=Path, required=True)
    p.add_argument("--wheel-preview", type=Path, required=True)
    p.add_argument("--raw", type=Path)
    p.add_argument("--raw-sha256")
    p.add_argument("--entry-sha256")
    p.add_argument("--recover-to", type=Path)
    p.add_argument("--freeze-once", action="store_true")
    p.add_argument("--attempt-record", type=Path)
    args = p.parse_args()
    recovery = (args.raw, args.raw_sha256, args.entry_sha256, args.recover_to)
    if args.freeze_once != bool(args.attempt_record) or (
        args.freeze_once and any(recovery)
    ):
        p.error(
            "Freeze requires a new attempt record and cannot be combined with recovery"
        )
    if (
        args.freeze_once
        and os.environ.get("STORE_CP314_CONSTRUCTION_AUTHORIZED") != "1"
    ):
        p.error("Separate explicit private freeze authorization required")
    if any(recovery) and not all(recovery):
        p.error("Recovery requires all four raw/entry/recover arguments")
    if all(recovery) and args.app != "dl":
        p.error("Notice-only recovery is currently scoped to the existing DL partial")
    if all(recovery):
        spec = check_source(args.app, args.source.resolve())
        if spec["proposed_store_version"] != "1.1.0.0":
            p.error(
                "Historical DL recovery requires its original pinned 1.1.0.0 recipe"
            )
    # No write to the source, preview, or raw, and no executable generation.
    with tempfile.TemporaryDirectory(prefix="rl-dl-notice-dry-run-") as tmp:
        notices = Path(tmp)
        files = prepared_notices(
            args.app,
            args.source.resolve(),
            args.runtime_preview.resolve(),
            args.wheel_preview.resolve(),
            notices,
        )
        result = {
            "scope": "notice and metadata dry-run only; not construction or distribution approval",
            "notice_sha256": fingerprint(files),
        }
        if all(recovery):
            from verify_frozen_exclusions import verify

            raw = args.raw.resolve()
            before = ledger(raw)
            require_hash(fingerprint(before), args.raw_sha256, "raw")
            scan = verify(raw, args.app, args.entry_sha256)
            if scan["assessment"] != "NOT_FOUND":
                raise ValueError("Raw exclusion assessment requires review")
            recovered = args.recover_to.resolve()
            result.update(copy_recovered(raw, recovered, notices, args.raw_sha256))
            review_notices(before, ledger(recovered), recovered, args.app, "1.1.0.0")
            result["scope"] = (
                "notice-only recovered copy; incomplete candidate until native/functional/rights gates"
            )
            result["exclusion_report"] = verify(recovered, args.app, args.entry_sha256)
            if result["exclusion_report"]["assessment"] != "NOT_FOUND":
                raise ValueError("Recovered exclusion assessment requires review")
    print(json.dumps(result, indent=2), flush=True)
    if args.freeze_once:
        subprocess.run([sys.executable, "-m", "pip", "check"], check=True)
        raise SystemExit(
            launch_once(
                args.source.resolve(),
                args.runtime_preview.resolve(),
                args.attempt_record.resolve(),
            )
        )


if __name__ == "__main__":
    main()
