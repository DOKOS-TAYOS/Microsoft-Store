import copy

import pytest

import cp314_pack_only as gate
import review_retained_stage_materials as evidence


def test_binding_checks_actual_raw_and_stage():
    entry = "a" * 64
    raw = {"RegressionLab.exe": {"sha256": entry, "bytes": 1}}
    final = raw | {"AppxManifest.xml": {"sha256": "b" * 64, "bytes": 1}}
    raw_hash, stage_hash = gate.fingerprint(raw), gate.fingerprint(final)
    report = {
        "app": "rl",
        "raw_sha256": raw_hash,
        "entry_sha256": entry,
        "stage_review": {
            "app": "rl",
            "provider_route": "app-local",
            "raw_sha256": raw_hash,
            "stage_sha256": stage_hash,
            "raw": raw,
            "stage": final,
            "final_exclusions": {"assessment": "NOT_FOUND"},
        },
    }
    assert (
        evidence.report_binding(report, "rl", raw, final, entry, raw_hash, stage_hash)
        == report["stage_review"]
    )
    with pytest.raises(ValueError, match="physical raw"):
        evidence.report_binding(report, "rl", {}, final, entry, raw_hash, stage_hash)
    tampered = copy.deepcopy(report)
    tampered["stage_review"]["final_exclusions"]["assessment"] = "MATCH"
    with pytest.raises(ValueError, match="exclusion"):
        evidence.report_binding(tampered, "rl", raw, final, entry, raw_hash, stage_hash)


def test_native_exact_edit_and_unattributed():
    path = "_internal/numpy/test.pyd"
    review = {
        "app": "rl",
        "official_app_local_crt": {"msvcp140.dll": "m"},
        "app_local_stage_delta": {"consumer_postimages": {path: "new"}},
        "raw": {path: {"sha256": "old"}},
    }
    assert (
        evidence.classify(path, "new", review, {"old": [{"wheel": "numpy.whl"}]}, {})[
            "kind"
        ]
        == "reviewed_consumer_edit"
    )
    with pytest.raises(ValueError, match="No wheel origin"):
        evidence.classify(path, "new", review, {}, {})
    assert (
        evidence.classify("_internal/unknown.dll", "?", review, {}, {})["kind"]
        == "unattributed"
    )
    assert (
        evidence.classify("_internal/msvcp140.dll", "m", review, {}, {})["kind"]
        == "reviewed_redistributable"
    )
