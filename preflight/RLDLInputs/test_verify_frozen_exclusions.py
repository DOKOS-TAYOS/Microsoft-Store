"""Synthetic structure cases only; no executable is generated or run."""

from __future__ import annotations

from zipfile import ZipFile

import pytest

import verify_frozen_exclusions as scanner


def fixture(tmp_path, monkeypatch):
    (tmp_path / "_internal").mkdir()
    with ZipFile(tmp_path / scanner.BASE_LIBRARY, "w") as archive:
        archive.writestr("safe.pyc", b"fixture")
    exe = tmp_path / "RegressionLab.exe"
    exe.write_bytes(b"synthetic-not-an-executable")
    monkeypatch.setattr(scanner, "archive_names", lambda _: (["PYZ.pyz"], ["safe"]))
    monkeypatch.setattr(scanner, "sqlite_imports", lambda _: [])
    return scanner.digest(exe)


def test_absent(tmp_path, monkeypatch):
    sha = fixture(tmp_path, monkeypatch)
    assert scanner.verify(tmp_path, "rl", sha)["assessment"] == "NOT_FOUND"


def test_named_modules_and_dll_import(tmp_path, monkeypatch):
    sha = fixture(tmp_path, monkeypatch)
    monkeypatch.setattr(
        scanner, "archive_names", lambda _: (["PYZ.pyz"], ["PIL.ImageMath"])
    )
    monkeypatch.setattr(
        scanner,
        "sqlite_imports",
        lambda p: ["sqlite3.dll"] if p.suffix == ".exe" else [],
    )
    result = scanner.verify(tmp_path, "rl", sha)
    assert result["assessment"] == "REVIEW"
    assert result["matches"]["pyz"]["pillow"] == ["PIL.ImageMath"]
    assert result["matches"]["imports:RegressionLab.exe"]["sqlite"] == ["sqlite3.dll"]


def test_known_zip_embedded_names(tmp_path, monkeypatch):
    sha = fixture(tmp_path, monkeypatch)
    embedded = tmp_path / "_internal" / "tcl90.dll"
    with ZipFile(embedded, "w") as archive:
        archive.writestr("tcl_library/sqlite3/foo.tcl", b"fixture")
    monkeypatch.setattr(scanner, "ALLOWED_TCL", {"tcl90.dll": scanner.digest(embedded)})
    result = scanner.verify(tmp_path, "rl", sha)
    assert result["assessment"] == "REVIEW"
    assert result["matches"]["archive:_internal/tcl90.dll"]["sqlite"]


def test_unknown_archive_fails_closed(tmp_path, monkeypatch):
    sha = fixture(tmp_path, monkeypatch)
    extra = tmp_path / "extra.zip"
    with ZipFile(extra, "w") as archive:
        archive.writestr("safe", b"fixture")
    with pytest.raises(ValueError, match="Unreviewed additional archive"):
        scanner.verify(tmp_path, "rl", sha)


def test_exact_matplotlib_data_only(tmp_path, monkeypatch):
    sha = fixture(tmp_path, monkeypatch)
    relative = "_internal/matplotlib/mpl-data/sample_data/goog.npz"
    sample = tmp_path / relative
    sample.parent.mkdir(parents=True)
    with ZipFile(sample, "w") as archive:
        archive.writestr("price_data.npy", b"fixture")
    monkeypatch.setattr(
        scanner,
        "MATPLOTLIB_DATA",
        {relative: (scanner.digest(sample), ("price_data.npy",))},
    )
    result = scanner.verify(tmp_path, "rl", sha)
    assert result["assessment"] == "NOT_FOUND"
    with ZipFile(sample, "a") as archive:
        archive.writestr("PIL/ImageMath.py", b"fixture")
    with pytest.raises(ValueError, match="Changed Matplotlib sample data"):
        scanner.verify(tmp_path, "rl", sha)


def test_unknown_npz_fails_closed(tmp_path, monkeypatch):
    sha = fixture(tmp_path, monkeypatch)
    (tmp_path / "unknown.npz").write_bytes(b"not an archive")
    with pytest.raises(ValueError, match="Unreviewed additional archive"):
        scanner.verify(tmp_path, "rl", sha)
