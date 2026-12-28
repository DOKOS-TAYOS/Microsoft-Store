"""Materialize a reviewed Store source snapshot only; never build or install."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APPS = {"rl": "RegressionLab", "dl": "DifferentialLab"}


def git(directory: Path, *args: str) -> str:
    return subprocess.check_output(
        ["git", "-C", str(directory), *args], text=True, encoding="utf-8"
    ).rstrip("\n")


def materialize(spec: dict, patch: Path, destination: Path) -> None:
    """Fetch one exact source commit and apply only its verified Store patch."""
    commit = spec["commit"]
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("Require exact source commit")
    if spec["status"] != "DRAFT_NOT_AUTHORIZED":
        raise ValueError("Unexpected recipe status")
    if hashlib.sha256(patch.read_bytes()).hexdigest() != spec["patch_sha256"]:
        raise ValueError("Patch hash mismatch")
    before = spec["expected_preimages"]
    after = spec["expected_blobs"]
    if before.keys() != after.keys():
        raise ValueError("Inconsistent patch paths")
    destination.mkdir(parents=False, exist_ok=False)
    git(destination, "init", "--quiet", "--template=")
    git(destination, "config", "core.autocrlf", "false")
    git(destination, "config", "core.safecrlf", "false")
    git(
        destination,
        "fetch",
        "--quiet",
        "--depth=1",
        "--no-tags",
        "--no-recurse-submodules",
        spec["repository"],
        commit,
    )
    git(destination, "checkout", "--quiet", "--detach", "FETCH_HEAD")
    if git(destination, "rev-parse", "HEAD") != commit:
        raise ValueError("Source commit mismatch")
    if git(destination, "status", "--porcelain"):
        raise ValueError("Source checkout is not clean")
    entries = {}
    for entry in git(destination, "ls-tree", "-r", "-z", "HEAD").split("\0"):
        if entry:
            metadata, path = entry.split("\t", 1)
            entries[path] = metadata.split()[2]
    for path, sha in before.items():
        if entries.get(path) != sha:
            raise ValueError(f"Preimage mismatch: {path}")
    patch = patch.resolve()
    git(destination, "apply", "--index", "--check", str(patch))
    git(destination, "apply", "--index", str(patch))
    git(destination, "diff", "--cached", "--check")
    changed = set(
        git(destination, "diff", "--cached", "--name-only", "-z")
        .rstrip("\0")
        .split("\0")
    )
    if changed != set(after):
        raise ValueError("Unexpected modified paths")
    for path, sha in after.items():
        if git(destination, "rev-parse", f":{path}") != sha:
            raise ValueError(f"Postimage mismatch: {path}")
        if git(destination, "hash-object", "--no-filters", path) != sha:
            raise ValueError(f"Working file bytes differ: {path}")
    if git(destination, "diff", "--name-only"):
        raise ValueError("Unstaged changes after patch")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app", choices=APPS, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    app = APPS[args.app]
    directory = ROOT / "integrated" / app
    spec = json.loads((directory / "source.json").read_text(encoding="utf-8"))
    if spec["repository"] != f"https://github.com/DOKOS-TAYOS/{app}.git":
        raise ValueError("Unexpected canonical repository")
    materialize(spec, directory / "source.patch", args.destination.resolve())
    print(
        f"PASS: {app} source {spec['commit']}; proposed "
        f"{spec['proposed_store_version']}; no construction authorized"
    )


if __name__ == "__main__":
    main()
