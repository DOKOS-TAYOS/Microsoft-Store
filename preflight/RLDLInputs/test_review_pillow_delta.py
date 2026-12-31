"""Synthetic and exact reference checks; never build/execute an app or wheel."""

from __future__ import annotations

import copy
import json
from pathlib import Path
from zipfile import ZipFile

import pytest
import review_pillow_delta as gate
from packaging.version import Version


def advisory(last_event: dict) -> dict:
    return {
        "id": gate.GHSA,
        "aliases": [gate.CVE],
        "modified": "fixture",
        "database_specific": {"github_reviewed": True},
        "affected": [
            {
                "package": {"ecosystem": "PyPI", "name": "pillow"},
                "ranges": [
                    {"type": "ECOSYSTEM", "events": [{"introduced": "0"}, last_event]}
                ],
            }
        ],
    }


def test_current_advisory_last_affected_does_not_authorize_update() -> None:
    with pytest.raises(ValueError, match="fixed boundary"):
        gate.require_fixed(advisory({"last_affected": "13.0.0"}), Version("13.1.0"))


def test_explicit_fixed_boundary() -> None:
    fixed = advisory({"fixed": "13.1.0"})
    assert gate.require_fixed(fixed, Version("13.1.0")) == "13.1.0"
    with pytest.raises(ValueError, match="below"):
        gate.require_fixed(fixed, Version("13.0.0"))
    fixed["affected"][0]["versions"] = ["13.1.0"]
    with pytest.raises(ValueError, match="explicit affected"):
        gate.require_fixed(fixed, Version("13.1.0"))


def test_changed_and_withdrawn_advisory_refused() -> None:
    data = advisory({"fixed": "13.1.0"})
    data["affected"][0]["ranges"].append({"type": "GIT", "events": []})
    with pytest.raises(ValueError, match="ranges"):
        gate.require_fixed(data, Version("13.1.0"))
    data["withdrawn"] = "fixture"
    with pytest.raises(ValueError, match="withdrawn"):
        gate.require_fixed(data, Version("13.1.0"))


def exact_old_record() -> dict:
    records = json.loads((gate.ROOT / "rl-evidence/wheel-inventory.json").read_bytes())[
        "wheels"
    ]
    return next(row for row in records if row["name"] == "pillow")


def test_both_exact_reference_graphs_can_report_one_delta() -> None:
    baseline = exact_old_record()
    candidate = copy.deepcopy(baseline)
    # Hypothetical replacement metadata, not a released wheel or approval.
    candidate["version"] = "13.1.0"
    candidate["filename"] = "pillow-13.1.0-cp314-cp314-win_amd64.whl"
    candidate["sha256"] = "a" * 64
    records = gate.reviewed_groups(baseline, candidate)
    assert records["rl"]["unchanged_wheels"] == 18
    assert records["dl"]["unchanged_wheels"] == 13
    assert (
        records["rl"]["proposed_pillow_requirement"]
        == f"pillow==13.1.0 --hash=sha256:{'a' * 64}"
    )
    candidate["requires_dist"] = ["unreviewed-new-dependency"]
    with pytest.raises(ValueError, match="absent/incompatible"):
        gate.reviewed_groups(baseline, candidate)
    baseline["sha256"] = "b" * 64
    with pytest.raises(ValueError, match="baseline differs"):
        gate.reviewed_groups(baseline, candidate)


def fixture_archive(path: Path, version: str, notice: bytes) -> None:
    # A synthetic ZIP named like a wheel, not a distribution artifact.
    with ZipFile(path, "w") as archive:
        archive.writestr(
            f"pillow-{version}.dist-info/METADATA",
            f"Name: Pillow\nVersion: {version}\n",
        )
        archive.writestr(f"pillow-{version}.dist-info/licenses/LICENSE", notice)
        pe = bytearray(80)
        pe[:2] = b"MZ"
        pe[60:64] = (64).to_bytes(4, "little")
        pe[64:70] = b"PE\0\0\x64\x86"
        archive.writestr(
            "PIL/_imaging.cp314-win_amd64.pyd", bytes(pe) + version.encode()
        )


def test_notice_delta_normalizes_dist_info_version(tmp_path: Path) -> None:
    old = tmp_path / "pillow-13.0.0-cp314-cp314-win_amd64.whl"
    new = tmp_path / "pillow-13.1.0-cp314-cp314-win_amd64.whl"
    fixture_archive(old, "13.0.0", b"old notice")
    fixture_archive(new, "13.1.0", b"new notice")
    old_record, new_record = gate.wheel_record(old), gate.wheel_record(new)
    field = "notice_member_candidates"
    delta = gate.member_delta(
        gate.wheel_members(old, old_record, field),
        gate.wheel_members(new, new_record, field),
    )
    assert set(delta["changed"]) == {"DIST-INFO/licenses/LICENSE"}
    assert delta["added"] == delta["removed"] == {}


def test_review_rejects_wrong_tag_before_network(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old = tmp_path / "pillow-13.0.0-cp314-cp314-win_amd64.whl"
    new = tmp_path / "pillow-13.1.0-cp314-cp314t-win_amd64.whl"
    fixture_archive(old, "13.0.0", b"notice")
    fixture_archive(new, "13.1.0", b"notice")
    monkeypatch.setattr(
        gate, "fetch_advisory", lambda: pytest.fail("must not contact network")
    )
    with pytest.raises(ValueError, match="conventional"):
        gate.review(old, new)
    with pytest.raises(ValueError, match="conventional"):
        gate.review(old, old)


def test_review_only_reports_delta_with_mocked_official_metadata(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    old = tmp_path / "pillow-13.0.0-cp314-cp314-win_amd64.whl"
    new = tmp_path / "pillow-13.1.0-cp314-cp314-win_amd64.whl"
    fixture_archive(old, "13.0.0", b"notice")
    fixture_archive(new, "13.1.0", b"notice")
    monkeypatch.setattr(gate, "fetch_advisory", lambda: advisory({"fixed": "13.1.0"}))
    monkeypatch.setattr(
        gate, "pypi_record", lambda record: {"fixture_sha": record["sha256"]}
    )
    monkeypatch.setattr(gate, "reviewed_groups", lambda old, new: {"fixture": True})
    report = gate.review(old, new)
    assert report["status"] == "DELTA_REVIEW_REQUIRED_NOT_APPROVED_FOR_BUILD"
    assert report["notice_delta"]["unchanged"] == ["DIST-INFO/licenses/LICENSE"]
    assert set(report["native_delta"]["changed"]) == {
        "PIL/_imaging.cp314-win_amd64.pyd"
    }
    assert set(tmp_path.iterdir()) == {old, new}
