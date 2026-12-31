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
    "marketing-desktop-source-checks.yml",
    "tne-build-source-checks.yml",
    "tt-build-source-checks.yml",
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
    "tt-openblas-lp64-source-checks.yml",
    "tt-soxr-source-preflight.yml",
    "tt-wheel-inventory-preflight.yml",
)
MANUAL_ONLY = {"store-build.yml"}
LP64_NATIVE = "tt-openblas-lp64-preflight.yml"
LP64_SOURCE = "tt-openblas-lp64-source-checks.yml"
# Complete diagnostics use a separate authorized manual route. The source routes
# intentionally exercise portable helpers, not the native/packaging acceptance gates.
DIAGNOSTIC_JOBS = {
    "marketing-desktop-preflight.yml": "frozen-diagnostic",
    "tne-frozen-preflight.yml": "freeze",
    "tne-release-preparation.yml": "prepare",
    "tt-combined-native-preflight.yml": "combined-native-diagnostic",
    "tt-frozen-preflight.yml": "frozen-diagnostic",
    "tt-libsndfile-preflight.yml": "libsndfile-diagnostic",
    "tt-soxr-source-preflight.yml": "source-diagnostic",
}
SOURCE_PATHS = {
    "marketing-desktop-source-checks.yml": (
        "preflight/MarketingWebAnalyticsMSIX/**",
        "preflight/TransToolsMSIX/record_wheelhouse.py",
        ".github/workflows/marketing-desktop-preflight.yml",
        ".github/workflows/marketing-desktop-source-checks.yml",
    ),
    "tne-build-source-checks.yml": (
        "preflight/TensorNetworkEditorFrozen/**",
        "preflight/TensorNetworkEditor/launch_editor.py",
        "preflight/TensorNetworkEditor/smoke_source.py",
        "release/TensorNetworkEditor/**",
        ".github/workflows/tne-frozen-preflight.yml",
        ".github/workflows/tne-release-preparation.yml",
        ".github/workflows/tne-build-source-checks.yml",
    ),
    "tt-build-source-checks.yml": (
        "preflight/TransToolsCombined/**",
        "preflight/TransToolsFrozen/**",
        "preflight/TransToolsMSIX/freeze_source_pin.json",
        "preflight/TransToolsMSIX/runtime-windows-x64-py312.lock.txt",
        "preflight/TransToolsAudio/**",
        "preflight/TransToolsSoXR/**",
        "preflight/TransToolsMSIX/record_wheelhouse.py",
        "preflight/TransToolsMSIX/test_record_wheelhouse.py",
        "preflight/TransToolsCRT/**",
        "preflight/TransToolsOpenBLAS/**",
        ".github/workflows/tt-combined-native-preflight.yml",
        ".github/workflows/tt-frozen-preflight.yml",
        ".github/workflows/tt-libsndfile-preflight.yml",
        ".github/workflows/tt-soxr-source-preflight.yml",
        ".github/workflows/tt-build-source-checks.yml",
    ),
}
WHEEL_RUNTIME = "tt-wheel-inventory-preflight.yml"
WHEEL_PATHS = (
    "preflight/TransToolsMSIX/record_wheelhouse.py",
    "preflight/TransToolsMSIX/test_record_wheelhouse.py",
    "preflight/TransToolsMSIX/validate_runtime_inputs.py",
    "preflight/TransToolsMSIX/test_validate_runtime_inputs.py",
    "preflight/TransToolsMSIX/runtime_pin.json",
    ".github/workflows/tt-wheel-inventory-preflight.yml",
)
DIAGNOSTIC_GUARD = "${{ github.event_name == 'workflow_dispatch' && inputs.authorize_diagnostic == true }}"
WHEEL_GUARD = (
    "${{ github.event_name == 'workflow_dispatch' && inputs.authorize_runtime_resolution == true "
    "&& needs.wheel-inventory.outputs.ready == 'true' }}"
)
WORKFLOWS = Path(".github/workflows")
PRODUCT_ROOTS = ("apps/", "scripts/", "licenses/runtime/", "preflight/", "release/")
REF = re.compile(
    r"^([ \t]*(?:-[ \t]*)?uses:[ \t]+actions/(?:checkout|setup-python|upload-artifact))"
    r"@[^\s#]+(?:[ \t]+#.*)?[ \t]*$",
    re.MULTILINE,
)
SHA = re.compile(r"[0-9a-f]{40}")
FILENAME = re.compile(r"\.github/workflows/[a-zA-Z0-9_.-]+\.ya?ml")


def lp64_route_errors(name: str, source: str) -> list[str]:
    """Keep the explicit LP64 pair separate; never interpret a native skip as a pass."""
    match = re.search(r"^on:\s*\n((?: +[^\n]*\n|\n)*)", source, re.MULTILINE)
    trigger = match.group(1).rstrip() if match else ""
    jobs = source.partition("\njobs:\n")[2]
    job_names = re.findall(r"^  ([a-z0-9_-]+):[ \t]*$", jobs, re.MULTILINE)
    guards = re.findall(r"^    if: (.+)$", jobs, re.MULTILINE)
    errors = []
    if name == LP64_NATIVE:
        expected = """  workflow_dispatch:
    inputs:
      authorize_native_diagnostic:
        description: 'Authorize one native LP64 diagnostic build (no distribution)'
        required: true
        type: boolean
        default: false"""
        if trigger != expected:
            errors.append("LP64 native diagnostic must be manual-only with explicit false-default authorization")
        if job_names != ["lp64-diagnostic"] or guards != [
            "${{ github.event_name == 'workflow_dispatch' && inputs.authorize_native_diagnostic == true }}"
        ]:
            errors.append("LP64 native diagnostic must have one explicitly guarded job")
    elif name == LP64_SOURCE:
        expected = """  pull_request:
    branches: [main]
    paths:
      - 'preflight/TransToolsOpenBLAS/**'
      - '.github/workflows/tt-openblas-lp64-preflight.yml'
      - '.github/workflows/tt-openblas-lp64-source-checks.yml'
  workflow_dispatch:"""
        if trigger != expected:
            errors.append("LP64 source checks must cover only the product and its paired workflow changes")
        if job_names != ["lp64-source-checks"] or guards:
            errors.append("LP64 source checks require one unconditionally executed job")
    else:
        raise ValueError(f"Not an LP64 paired workflow: {name}")
    return errors


def paired_trigger(paths: tuple[str, ...], *, main_only: bool = True) -> str:
    branch = "    branches: [main]\n" if main_only else ""
    return (
        "  pull_request:\n" + branch + "    paths:\n"
        + "".join(f"      - '{path}'\n" for path in paths)
        + "  workflow_dispatch:"
    )


def diagnostic_route_errors(name: str, source: str) -> list[str]:
    """Fail closed for the reviewed simple routing syntax; actionlint checks complete YAML."""
    match = re.search(r"^on:\s*\n((?: +[^\n]*\n|\n)*)", source, re.MULTILINE)
    trigger = match.group(1).rstrip() if match else ""
    jobs = source.partition("\njobs:\n")[2]
    job_names = re.findall(r"^  ([a-z0-9_-]+):[ \t]*$", jobs, re.MULTILINE)
    guards = re.findall(r"^    if: (.+)$", jobs, re.MULTILINE)
    if name in DIAGNOSTIC_JOBS:
        expected = """  workflow_dispatch:
    inputs:
      authorize_diagnostic:
        description: 'Authorize one complete isolated diagnostic; no distribution'
        required: true
        type: boolean
        default: false"""
        if name == "marketing-desktop-preflight.yml":
            expected += """
      scope:
        description: 'Evidence-only scope; Google collection remains unverified with live credentials'
        type: choice
        options:
          - core
          - google
        default: google
        required: true"""
        if trigger != expected:
            return ["complete diagnostic must be manual-only with explicit false-default authorization"]
        if job_names != [DIAGNOSTIC_JOBS[name]] or guards != [DIAGNOSTIC_GUARD]:
            return ["complete diagnostic must have exactly one explicitly guarded job"]
    elif name in SOURCE_PATHS:
        expected = paired_trigger(SOURCE_PATHS[name], main_only=not name.startswith("marketing-"))
        if trigger != expected:
            return ["source checks must cover the reviewed product and paired workflow paths"]
        if job_names != ["source-checks"] or guards:
            return ["source checks require one unconditionally executed job"]
    elif name == WHEEL_RUNTIME:
        expected = paired_trigger(WHEEL_PATHS) + """
    inputs:
      authorize_runtime_resolution:
        description: 'Authorize exact source runtime resolution and isolated wheel installation'
        required: true
        type: boolean
        default: false"""
        if trigger != expected:
            return ["wheel source tests must remain automatic; runtime resolution must be explicit"]
        if job_names != ["wheel-inventory", "runtime"] or guards != [WHEEL_GUARD]:
            return ["wheel inventory must be unconditional and runtime resolution explicitly guarded"]
        runtime = jobs.partition("\n  runtime:\n")[2]
        if f"    if: {WHEEL_GUARD}\n" not in runtime or "    needs: wheel-inventory\n" not in runtime:
            return ["runtime job must depend on and be gated by the reviewed source pin"]
    else:
        raise ValueError(f"Not a paired diagnostic workflow: {name}")
    return []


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
            source = path.read_text(encoding="utf-8")
            errors = (
                lp64_route_errors(name, source) if name in (LP64_NATIVE, LP64_SOURCE)
                else diagnostic_route_errors(name, source)
                if name in DIAGNOSTIC_JOBS or name in SOURCE_PATHS or name == WHEEL_RUNTIME
                else trigger_errors(source, manual_only=name in MANUAL_ONLY)
            )
            failures.extend(f"{name}: {error}" for error in errors)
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
