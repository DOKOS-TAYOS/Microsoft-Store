"""Derive the reviewed SoXR private baseline-only recipe without running it.

The original reference probe and candidate checks remain; the historical
marker experiment is not repeated. The result is not a release authorization.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

BASE_GIT_PATH = "preflight/TransToolsSoXR/run_diagnostic.py"
BASE_SHA256 = "712e066700d30f4df626abfc7e93120b0c41f9f480c29b8eaaa3f9bf6974e901"
PROBE_GIT_PATH = "preflight/TransToolsSoXR/soxr_diagnostic.py"
PROBE_SHA256 = "fb3cb0ab5b899ed618161fbcd0694b884ec70638df52f17e28cc6fb31e118db2"


def derive_retained_recipe(original: bytes) -> bytes:
    """Derive exact LF bytes from the known Git blob, never arbitrary Python."""
    if type(original) is not bytes or hashlib.sha256(original).hexdigest() != BASE_SHA256:
        raise ValueError("Unreviewed SoXR runner bytes")
    changes = (
        (b'"""One isolated Windows SoXR source diagnostic, never a product build."""',
         b'"""Private retained SoXR baseline build; no product selection or distribution."""', 1),
        (b"import re\n", b"import re\nimport runpy\n", 1),
        (b"    root = args.root.resolve()\n",
         b'    require(digest(HERE / "soxr_diagnostic.py") == "' + PROBE_SHA256.encode("ascii") +
         b'", "unreviewed SoXR probe")\n    root = args.root.resolve()\n', 1),
        (b'for role in ("baseline", "marker"):', b'for role in ("baseline",):', 2),
        (b'    cli("soxr_source.py", ["compare-sources", "--baseline", root / "baseline", "--marker", root / "marker",\n'
         b'                          "--report", evidence / "source-comparison.json"], cwd, env)\n', b"", 1),
        (b'    require(read(evidence / "baseline-tools.json") == read(evidence / "marker-tools.json"), "build tools differ")\n', b"", 1),
        (b'for role in ("reference", "baseline", "marker"):', b'for role in ("reference", "baseline"):', 1),
        (b'        regression_commands.append((py, ["regression", "--role", role, *common, "--tests-root",\n'
         b'                                          root / "baseline/tests", "--report", evidence / (role + "-regression.json")]))\n',
         b'        if role == "baseline":\n'
         b'            regression_commands.append((py, ["regression", "--role", role, *common, "--tests-root",\n'
         b'                                              root / "baseline/tests", "--report", evidence / (role + "-regression.json")]))\n', 1),
        (b'    cli("soxr_diagnostic.py", ["compare", "--reference", evidence / "reference-probe.json", "--baseline", evidence / "baseline-probe.json",\n'
         b'                             "--marker", evidence / "marker-probe.json", "--report", evidence / "comparison.json"], cwd, env)\n',
         b'    compare = runpy.run_path(str(REPO / "release/TransTools/retained_soxr_recipe.py"))["compare_retained_reports"]\n'
         b'    comparison = compare(HERE / "soxr_diagnostic.py", evidence / "reference-probe.json", evidence / "baseline-probe.json")\n'
         b'    emit(evidence / "comparison.json", comparison)\n'
         b'    require(comparison["exact_equivalence"], "retained baseline differs from reference")\n', 1),
        (b'"scope": "isolated SoXR diagnostic; no freeze, product selection or distribution"',
         b'"scope": "private retained SoXR baseline; no freeze, product selection or distribution"', 1),
    )
    derived = original
    for old, new, count in changes:
        if derived.count(old) != count:
            raise ValueError("Unexpected SoXR runner structure")
        derived = derived.replace(old, new)
    return derived


def compare_retained_reports(
    probe_path: Path, reference_path: Path, baseline_path: Path,
) -> dict[str, object]:
    """Reuse the pinned report guards and compare the two observed runtimes."""
    probe_bytes = probe_path.read_bytes()
    if hashlib.sha256(probe_bytes).hexdigest() != PROBE_SHA256:
        raise ValueError("Unreviewed SoXR diagnostic probe bytes")
    # Execute only the verified helper bytes, as a module, without its CLI.
    namespace: dict[str, Any] = {"__name__": "_retained_soxr_probe", "__file__": str(probe_path)}
    exec(compile(probe_bytes, str(probe_path), "exec"), namespace)
    read = namespace["read_json"]
    validate = namespace["validate_report"]
    difference = namespace["difference"]
    reference, baseline = read(reference_path), read(baseline_path)
    refs, bases = validate(reference, "reference"), validate(baseline, "baseline")
    runtime_same = all(reference[key] == baseline[key] for key in ("python", "numpy", "soxr", "crt", "libsoxr"))
    rows = []
    for idx, case in enumerate(namespace["CASES"]):
        r, b = reference["cases"][idx], baseline["cases"][idx]
        keys = ("engine", "chunk_frames", "chunk_delays", "oneshot_repeat_exact",
                "clear_repeat_exact", "oneshot_stream_exact", "num_clips")
        rows.append({
            "case_id": case["id"],
            "oneshot": difference(refs[idx][0], bases[idx][0], case),
            "stream": difference(refs[idx][1], bases[idx][1], case),
            "behavior_exact": all(r[key] == b[key] for key in keys),
        })
    outputs_same = all(row["oneshot"]["exact"] and row["stream"]["exact"] and row["behavior_exact"] for row in rows)
    return {
        "schema": "tt-private-soxr-reference-baseline-v1",
        "runtime_identity_equal": runtime_same,
        "outputs_and_behavior_exact": outputs_same,
        "exact_equivalence": runtime_same and outputs_same,
        "comparison_uses_tolerance": False,
        "production_replacement_authorized": False,
        "identities": {role: {key: report[key] for key in ("extension", "crt", "libsoxr")}
                       for role, report in (("reference", reference), ("baseline", baseline))},
        "cases": rows,
    }
