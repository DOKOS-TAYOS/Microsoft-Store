"""Package-free regression tests for the static-review checker."""

import hashlib
from pathlib import Path
from zipfile import ZipFile

import pytest
from inspect_candidate_static import git_blob, source_review, wheel_review


def test_source_manifest_and_matches(tmp_path: Path) -> None:
    src = tmp_path / "src"
    src.mkdir()
    code = b"import sqlite3\nimportlib.import_module(name)\n"
    (src / "example.py").write_bytes(code)
    manifest = [{"path": "src/example.py", "sha": git_blob(code)}]
    review = source_review(tmp_path, manifest)
    assert review["files"] == 1
    assert review["matches"][0]["tokens"] == ["sqlite3"]
    assert review["dynamic_import_calls"][0]["line"] == 2
    (src / "example.py").write_bytes(b"pass\n")
    with pytest.raises(ValueError, match="Unexpected source blob"):
        source_review(tmp_path, manifest)


def test_source_manifest_missing_file(tmp_path: Path) -> None:
    (tmp_path / "src").mkdir()
    with pytest.raises(ValueError, match="Source path inventory differs"):
        source_review(tmp_path, [{"path": "src/missing.py", "sha": "0" * 40}])


def test_wheel_hash_and_static_text(tmp_path: Path) -> None:
    wheel = tmp_path / "example.whl"
    with ZipFile(wheel, "w") as archive:
        archive.writestr("example/__init__.py", "import lzma\n")
    sha = hashlib.sha256(wheel.read_bytes()).hexdigest()
    review = wheel_review(wheel, sha)
    assert review["text_reference_members"] == {"example/__init__.py": ["lzma"]}
    assert review["pe_count"] == 0
    with pytest.raises(ValueError, match="Wheel digest mismatch"):
        wheel_review(wheel, "0" * 64)
