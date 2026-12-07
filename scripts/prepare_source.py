"""Materialize a pinned public source and verify the Store adaptation."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APPS = ("RegressionLab", "DifferentialLab")


def git(directory: Path, *args: str) -> str:
    """Run Git with argument boundaries intact and fail on errors."""
    return subprocess.check_output(
        ["git", "-C", str(directory), *args], text=True
    ).rstrip("\r\n")


def prepare(app: str, destination: Path) -> None:
    """Create a fresh checkout; validate the patch against exact expected blobs."""
    if app not in APPS:
        raise ValueError(f"Unknown application: {app}")
    app_dir = ROOT / "apps" / app
    spec = json.loads((app_dir / "source.json").read_text(encoding="utf-8"))
    repository = f"https://github.com/DOKOS-TAYOS/{app}.git"
    commit = spec["commit"]
    if spec["repository"] != repository or not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("Invalid source repository or commit")
    destination = destination.resolve()
    destination.mkdir(parents=True, exist_ok=False)
    git(destination, "init")
    git(destination, "config", "core.autocrlf", "false")
    git(destination, "remote", "add", "origin", repository)
    git(destination, "fetch", "--depth=1", "origin", commit)
    git(destination, "checkout", "--detach", "FETCH_HEAD")
    if git(destination, "rev-parse", "HEAD") != commit:
        raise ValueError("Unexpected upstream source revision")

    patch = str(app_dir / "source.patch")
    git(destination, "apply", "--check", patch)
    git(destination, "apply", patch)
    expected = spec["expected_blobs"]
    for path, digest in expected.items():
        relative = Path(path)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"Invalid source path: {path}")
        if not re.fullmatch(r"[a-f0-9]{40}", digest):
            raise ValueError(f"Invalid expected blob: {path}")
        actual = git(destination, "hash-object", "--no-filters", "--", path)
        if actual != digest:
            raise ValueError(f"Source blob differs: {path}: {actual} != {digest}")
    actual_paths = set(git(destination, "status", "--porcelain", "--untracked-files=all").splitlines())
    changed = {line[3:] for line in actual_paths}
    if changed != set(expected):
        raise ValueError(f"Unexpected changed paths: {sorted(changed ^ set(expected))}")
    print(f"{app}: {commit}; {len(expected)} adapted files verified")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", choices=APPS)
    parser.add_argument("--destination", type=Path)
    args = parser.parse_args()
    prepare(args.app, args.destination or ROOT / ".work" / args.app)


if __name__ == "__main__":
    main()
