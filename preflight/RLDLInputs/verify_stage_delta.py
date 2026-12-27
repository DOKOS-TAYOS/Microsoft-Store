"""Independently verify app-local candidate changes against reviewed postimages.

Uses inventory records only, never edits or runs a payload. Runtime provider
hashes, notice contents, manifest and packaging are checked by the pack gate.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REFERENCE_SHA = "99fccd4e48b6df50275a7dfedb08095f3e6ee939b4b2cd824ab6674a7e0af5b9"
ASSETS = {
    "AppxManifest.xml",
    "Assets/StoreLogo.png",
    "Assets/Square150x150Logo.png",
    "Assets/Square44x44Logo.png",
}
MODIFICATION_NOTICE = "licenses/THIRD_PARTY_BINARY_MODIFICATIONS.txt"


def reference() -> dict:
    data = (ROOT / "crt-consumer-postimage-reference.json").read_bytes()
    if hashlib.sha256(data).hexdigest() != REFERENCE_SHA:
        raise ValueError("CRT postimage reference changed")
    return json.loads(data)


def review_delta(original: dict, final: dict, app: str) -> dict:
    """Allow only exact consumer changes, provider/system files, and additions."""
    if app not in ("rl", "dl"):
        raise ValueError("Unknown application")
    ref = reference()
    rows = [r for r in ref["records"] if app == "rl" or r["wheel"].startswith("numpy-")]
    if len(rows) != (3 if app == "rl" else 2):
        raise ValueError("Unexpected CRT consumer reference roster")
    expected = {}
    for row in rows:
        member = row["member"]
        candidates = [p for p in original if p == member or p.endswith("/" + member)]
        if len(candidates) != 1:
            raise ValueError(f"Missing/duplicate exact CRT consumer: {member}")
        p = candidates[0]
        if original[p] != {"bytes": row["bytes"], "sha256": row["preimage_sha256"]}:
            raise ValueError(f"Unexpected CRT consumer preimage: {p}")
        if final.get(p) != {
            "bytes": row["bytes"],
            "sha256": row["expected_postimage_sha256"],
        }:
            raise ValueError(f"Unexpected CRT consumer postimage: {p}")
        expected[p] = row["expected_postimage_sha256"]

    # The existing runtime gate separately enforces provider hashes. Limit
    # allowed removals to this exact selected provider set and alias name.
    provider = json.loads((ROOT / "windows-redist-reference.json").read_bytes())[
        "provider"
    ]["files"]
    alias = ref["alias"]
    alias_ref = json.loads((ROOT / "crt-alias-requirements.json").read_bytes())
    if alias != alias_ref["alias"]:
        raise ValueError("CRT alias references disagree")
    alias_hashes = {
        row["sha256"]
        for row in alias_ref["providers"]
        if app == "rl" or row["wheel"].startswith("numpy-")
    }

    # Import the canonical reviewed system-removal allowlist; no loader calls.
    sys.path.insert(0, str(ROOT.parents[1] / "scripts"))
    try:
        from system_runtime import SYSTEM_NAMES
    finally:
        sys.path.pop(0)
    removed_aliases = []
    remaining_changes = []
    for path in sorted(original.keys() | final.keys()):
        old, new = original.get(path), final.get(path)
        if old == new or path in expected:
            continue
        name = Path(path).name.casefold()
        if path.startswith("licenses/") and old is None:
            # Required notices and preservation of old bytes checked by
            # verify_release_notices. No new executable under notice directories.
            if Path(path).suffix.casefold() in {
                ".exe",
                ".dll",
                ".pyd",
                ".pyz",
                ".msix",
                ".py",
                ".pyc",
                ".pyo",
                ".zip",
                ".whl",
                ".egg",
            }:
                raise ValueError(f"Unexpected executable notice addition: {path}")
            continue
        if path in ASSETS and old is None:
            continue
        if name == alias and old is not None and new is None:
            if old["sha256"] not in alias_hashes:
                raise ValueError(f"Unexpected original alias bytes: {path}")
            removed_aliases.append(path)
            continue
        if name in provider and (
            new is None
            or (path == f"_internal/{name}" and new["sha256"] == provider[name])
        ):
            continue
        if name in SYSTEM_NAMES and path == f"_internal/{name}" and new is None:
            continue
        remaining_changes.append(path)
    if remaining_changes:
        raise ValueError(f"Unexpected app-local stage change: {remaining_changes}")
    if not removed_aliases or len(removed_aliases) > (2 if app == "rl" else 1):
        raise ValueError("Unexpected original CRT alias roster")
    if MODIFICATION_NOTICE in original or MODIFICATION_NOTICE not in final:
        raise ValueError("Missing new binary modification notice")
    return {
        "scope": "exact consumer postimages and confined stage delta; not ABI/rights clearance",
        "consumer_postimages": expected,
        "removed_aliases": removed_aliases,
    }
