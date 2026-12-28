"""Synthetic verification of the package-free notice stager."""

from pathlib import Path
from zipfile import ZipFile

import pytest
from stage_wheel_notice_preview import inspect_wheel, safe_path, sha256


def sample(
    tmp_path: Path, *, unknown: bool = False, declared: str = "LICENSE"
) -> tuple:
    wheel = tmp_path / "example-1-py3-none-any.whl"
    prefix = "example-1.dist-info/"
    notice = prefix + "licenses/LICENSE"
    source = "example/licenses/__init__.py"
    content = b"example licence text\n"
    code = b"pass\n"
    with ZipFile(wheel, "w") as archive:
        archive.writestr(
            prefix + "METADATA",
            f"Name: example\nVersion: 1\nLicense-File: {declared}\n",
        )
        archive.writestr(notice, content)
        archive.writestr(source, code)
        if unknown:
            archive.writestr("example/COPYRIGHT.txt", "additional text")
    digest = sha256(wheel.read_bytes())
    rec = {
        "bytes": wheel.stat().st_size,
        "sha256": digest,
        "name": "example",
        "version": "1",
        "filename": wheel.name,
        "notice_member_candidates": [notice, source],
        "license_file_fields": [declared],
    }
    evidence = {
        "wheel_sha256": digest,
        "version": "1",
        "notices": [
            {"member": notice, "bytes": len(content), "sha256": sha256(content)},
            {"member": source, "bytes": len(code), "sha256": sha256(code)},
        ],
    }
    return wheel, rec, evidence


def test_separate_source_candidate(tmp_path: Path) -> None:
    report, material = inspect_wheel(*sample(tmp_path))
    assert len(report["declared"]) == len(report["staged"]) == 1
    assert len(report["not_staged_source_candidates"]) == 1
    assert material[0][1] == b"example licence text\n"


def test_reject_unknown_notice(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="new notice-like member"):
        inspect_wheel(*sample(tmp_path, unknown=True))


def test_reject_unresolved_declared_notice(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="unresolved or ambiguous"):
        inspect_wheel(*sample(tmp_path, declared="UNAVAILABLE"))


def test_reject_bad_wheel_and_notice_hash(tmp_path: Path) -> None:
    wheel, rec, evidence = sample(tmp_path)
    evidence["notices"][0]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="notice hash mismatch"):
        inspect_wheel(wheel, rec, evidence)
    rec["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="unexpected wheel bytes"):
        inspect_wheel(wheel, rec, evidence)


@pytest.mark.parametrize("name", ["../outside", "/absolute", "C:/bad", "a\\b", "foo."])
def test_reject_unsafe_paths(tmp_path: Path, name: str) -> None:
    with pytest.raises(ValueError, match="unsafe path"):
        safe_path(tmp_path, name)
