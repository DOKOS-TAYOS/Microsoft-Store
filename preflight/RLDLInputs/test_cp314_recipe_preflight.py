"""Synthetic no-build tests for the CP314 reference helper."""

from __future__ import annotations

import json
from pathlib import Path
from zipfile import ZipFile

import cp314_recipe_preflight as review
import pytest


def core_fixture(tmp_path: Path, text: bytes, notice: bytes) -> dict:
    dll = tmp_path / "fake.dll"
    with ZipFile(dll, "w") as archive:
        archive.writestr("tcl_library/init.tcl", text)
        archive.writestr("tcl_library/license.terms", notice)
    return {
        "container": "fake.dll",
        "sha256": review.sha(dll.read_bytes()),
        "marker": "tcl_library/init.tcl",
        "marker_sha": review.sha(text),
        "notice": "tcl_library/license.terms",
        "notice_sha": review.sha(notice),
    }


def test_crlf_marker(tmp_path):
    spec = core_fixture(
        tmp_path,
        b"# test fixture\r\npackage require -exact tcl  9.0.5\r\n",
        b"test license",
    )
    assert review.read_core(tmp_path, "Tcl", spec) == b"test license"


def test_reject_wrong_marker(tmp_path):
    spec = core_fixture(
        tmp_path, b"package require -exact tcl 9.0.4\r\n", b"test license"
    )
    with pytest.raises(ValueError, match="patchlevel"):
        review.read_core(tmp_path, "Tcl", spec)


def test_reject_changed_bytes(tmp_path):
    spec = core_fixture(
        tmp_path, b"package require -exact tcl 9.0.5\n", b"test license"
    )
    (tmp_path / "fake.dll").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Unreviewed bytes"):
        review.read_core(tmp_path, "Tcl", spec)


def test_reference_selection_and_stage(tmp_path, monkeypatch):
    base = tmp_path / "base"
    base.mkdir()
    (base / "LICENSE.txt").write_bytes(b"test license")
    references = tmp_path / "ref"
    references.mkdir()
    (references / "notice").write_bytes(b"test reference")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "files": [
                    {
                        "reference_path": "notice",
                        "bytes": 14,
                        "sha256": review.sha(b"test reference"),
                    }
                ]
            }
        )
    )
    monkeypatch.setattr(review, "LICENSE_SHA", review.sha(b"test license"))
    monkeypatch.setattr(review, "MANIFEST_SHA", review.sha(manifest.read_bytes()))
    monkeypatch.setattr(review, "REFERENCE_FILES", {"Test/LICENSE": "notice"})
    monkeypatch.setattr(review, "CORE", {})
    output = tmp_path / "output"
    review.stage_material(base, references, manifest, output)
    assert (output / "Python/LICENSE.txt").read_bytes() == b"test license"
    assert (output / "Test/LICENSE").read_bytes() == b"test reference"
    assert (
        json.loads((output / "PREVIEW_ONLY.json").read_text())["status"]
        == "NOT_APPROVED_FOR_BUILD"
    )
    with pytest.raises(FileExistsError):
        review.stage_material(base, references, manifest, output)
    manifest.write_text("{}")
    with pytest.raises(ValueError, match="Unreviewed bytes"):
        review.stage_material(base, references, manifest, tmp_path / "must-not-exist")
    assert not (tmp_path / "must-not-exist").exists()


def test_wheel_lock_tamper_and_extra(tmp_path, monkeypatch):
    root, wheels = tmp_path / "inputs", tmp_path / "whls"
    pins = {}
    for group in ("rl", "tools"):
        evidence = root / f"{group}-evidence"
        evidence.mkdir(parents=True)
        directory = wheels / group
        directory.mkdir(parents=True)
        wheel = directory / "fixture.whl"
        wheel.write_bytes(b"fixture")
        inventory = evidence / "wheel-inventory.json"
        inventory.write_text(
            json.dumps(
                {
                    "wheels": [
                        {
                            "filename": wheel.name,
                            "sha256": review.sha(b"fixture"),
                            "bytes": 7,
                        }
                    ]
                }
            )
        )
        lock = evidence / "requirements.lock.txt"
        lock.write_text("fixture==1")
        pins[group] = review.sha(inventory.read_bytes()), review.sha(lock.read_bytes())
    monkeypatch.setattr(review, "WHEEL_FILES", pins)
    assert review.wheel_inputs(root, wheels, "rl") == {"rl": 1, "tools": 1}
    (wheels / "rl" / "extra.whl").touch()
    with pytest.raises(ValueError, match="Missing or extra"):
        review.wheel_inputs(root, wheels, "rl")
    (wheels / "rl" / "extra.whl").unlink()
    (root / "rl-evidence" / "requirements.lock.txt").write_text("changed")
    with pytest.raises(ValueError, match="Unreviewed bytes"):
        review.wheel_inputs(root, wheels, "rl")
