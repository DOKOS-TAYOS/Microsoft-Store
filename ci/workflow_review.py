"""Validate the hub's cheap CI routing and summarize PR workflow changes.

This policy deliberately checks the repository's simple, documented trigger
syntax, not arbitrary YAML. actionlint validates the complete workflows.
"""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path


MANAGED = (
    "marketing-desktop-preflight.yml",
    "store-build.yml",
    "tne-frozen-preflight.yml",
    "tne-msix-recipe-preflight.yml",
    "tne-preflight.yml",
    "tne-release-preparation.yml",
    "tt-combined-native-preflight.yml",
    "tt-crt-reference-preflight.yml",
    "tt-frozen-preflight.yml",
    "tt-historical-activation-dynamic-preflight.yml",
    "tt-historical-system-provider-preflight.yml",
    "tt-libsndfile-preflight.yml",
    "tt-locked-wheel-audit.yml",
    "tt-openblas-lp64-preflight.yml",
    "tt-soxr-source-preflight.yml",
    "tt-wheel-inventory-preflight.yml",
)
MANUAL_ONLY = {"store-build.yml"}
WORKFLOWS = Path(".github/workflows")
PRODUCT_ROOTS = ("apps/", "scripts/", "licenses/runtime/", "preflight/", "release/")
REF = re.compile(
    r"^([ \t]*(?:-[ \t]*)?uses:[ \t]+actions/(?:checkout|setup-python|upload-artifact))"
    r"@[^\s#]+(?:[ \t]+#.*)?[ \t]*$",
    re.MULTILINE,
)
SHA = re.compile(r"[0-9a-f]{40}")
FILENAME = re.compile(r"\.github/workflows/[a-zA-Z0-9_.-]+\.ya?ml")


def trigger_errors(source: str, *, manual_only: bool = False) -> list[str]:
    """Require manual-only or explicit product-path routing as appropriate."""
    match = re.search(r"^on:\s*\n((?: +[^\n]*\n|\n)*)", source, re.MULTILINE)
    if match is None:
        return ["expected block-style on: trigger"]
    trigger = match.group(1)
    if manual_only:
        events = re.findall(r"^  ([a-z_]+):[^\n]*$", trigger, re.MULTILINE)
        if events != ["workflow_dispatch"]:
            return ["candidate construction must be manual dispatch only"]
        authorization = re.search(
            r"^      authorize_candidate:\s*\n((?: {8,}[^\n]*\n)+)",
            trigger,
            re.MULTILINE,
        )
        if authorization is None or not re.search(r"^        type: boolean\s*$", authorization.group(1), re.MULTILINE):
            return ["missing explicit boolean construction authorization"]
        if not re.search(r"^        required: true\s*$", authorization.group(1), re.MULTILINE):
            return ["construction authorization must be required"]
        if not re.search(r"^        default: false\s*$", authorization.group(1), re.MULTILINE):
            return ["construction authorization must default to false"]
        if not re.search(r"^    if: .*inputs\.authorize_candidate == true.*$", source, re.MULTILINE):
            return ["missing job-level construction authorization"]
        return []
    pr = re.search(r"^  pull_request:\s*\n((?: {4,}[^\n]*\n|\n)*)", trigger, re.MULTILINE)
    if pr is None:
        return ["missing pull_request trigger"]
    paths = re.search(r"^    paths:\s*\n((?: {6,}[^\n]*\n)+)", pr.group(1), re.MULTILINE)
    if paths is None:
        return ["missing explicit product paths"]
    values = re.findall(r"^      - ['\"]?([^'\"\n]+)['\"]?\s*$", paths.group(1), re.MULTILINE)
    if len(values) != len(paths.group(1).splitlines()) or not values:
        return ["expected a nonempty simple path list"]
    errors = []
    if any(not value.startswith(PRODUCT_ROOTS) for value in values):
        errors.append("PR paths must refer to product inputs, not workflows or broad globs")
    if not re.search(r"^  workflow_dispatch:\s*$", trigger, re.MULTILINE):
        errors.append("missing targeted manual dispatch")
    return errors


def classify(old: str | None, new: str | None) -> str:
    """Identify a narrow action-ref-only change; never classify it as safe by itself."""
    if old is None or new is None:
        return "Added or removed workflow; review scope and affected checks."
    if old == new:
        return "No text delta; inspect possible metadata changes separately."
    if REF.sub(r"\1@<ref>", old) == REF.sub(r"\1@<ref>", new):
        return "Action references only; review release notes and smoke coverage of exact refs."
    return "Other workflow change; review execution impact and obtain targeted validation if required."


def git(*args: str) -> bytes:
    return subprocess.check_output(["git", *args])


def file_at(commit: str, path: str) -> str | None:
    result = subprocess.run(["git", "show", f"{commit}:{path}"], capture_output=True, check=False)
    return result.stdout.decode("utf-8") if result.returncode == 0 else None


def summarize(base: str, head: str) -> str:
    if not SHA.fullmatch(base) or not SHA.fullmatch(head):
        raise ValueError("Expected full Git commit SHAs")
    ancestor = git("merge-base", base, head).decode().strip()
    changed = git("diff", "--name-only", "-z", ancestor, head, "--", str(WORKFLOWS))
    result = ["## Workflow change review", "", "No packaging is executed by this check.", ""]
    for path in changed.decode().split("\0"):
        if not path:
            continue
        if not FILENAME.fullmatch(path):
            result.append("- Nonstandard workflow filename changed; inspect it manually.")
            continue
        result.append(f"- `{Path(path).name}`: {classify(file_at(ancestor, path), file_at(head, path))}")
    result.extend(["", "A green lightweight check is not release acceptance. Follow the [maintenance review policy](https://github.com/DOKOS-TAYOS/Microsoft-Store/blob/main/docs/SECURITY_MAINTENANCE.md#ci-maintenance) before merging package-affecting execution changes.", ""])
    return "\n".join(result)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--base")
    parser.add_argument("--head")
    parser.add_argument("--summary", type=Path)
    args = parser.parse_args()
    if args.validate:
        failures = []
        for name in MANAGED:
            path = WORKFLOWS / name
            if not path.is_file():
                failures.append(f"{name}: missing managed workflow")
                continue
            failures.extend(f"{name}: {error}" for error in trigger_errors(path.read_text(encoding="utf-8"), manual_only=name in MANUAL_ONLY))
        if failures:
            print("\n".join(failures))
            return 1
        print(f"Validated {len(MANAGED)} managed workflow routes")
        return 0
    if not args.base or not args.head or not args.summary:
        parser.error("provide --validate or --base, --head and --summary")
    summary = summarize(args.base, args.head)
    with args.summary.open("a", encoding="utf-8") as handle:
        handle.write(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
