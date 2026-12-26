import hashlib
from pathlib import Path

import pytest
from materialize_integrated_source import git, materialize


def fixture(tmp_path: Path) -> tuple[dict, Path, Path]:
    source = tmp_path / "source"
    source.mkdir()
    git(source, "init", "--quiet", "--template=")
    git(source, "config", "user.name", "Fixture")
    git(source, "config", "user.email", "fixture@example.invalid")
    git(source, "config", "core.autocrlf", "false")
    (source / "file.txt").write_bytes(b"old\n")
    git(source, "add", "file.txt")
    git(source, "commit", "--quiet", "-m", "fixture")
    before = git(source, "rev-parse", "HEAD:file.txt")
    (source / "file.txt").write_bytes(b"new\n")
    after = git(source, "hash-object", "file.txt")
    patch = tmp_path / "source.patch"
    patch.write_text(git(source, "diff", "--full-index") + "\n", encoding="utf-8")
    git(source, "restore", "file.txt")
    spec = {
        "status": "DRAFT_NOT_AUTHORIZED",
        "repository": source.as_uri(),
        "commit": git(source, "rev-parse", "HEAD"),
        "patch_sha256": hashlib.sha256(patch.read_bytes()).hexdigest(),
        "expected_preimages": {"file.txt": before},
        "expected_blobs": {"file.txt": after},
    }
    return spec, patch, source


def test_materialize_preserves_original(tmp_path: Path) -> None:
    spec, patch, source = fixture(tmp_path)
    dest = tmp_path / "new"
    materialize(spec, patch, dest)
    assert (dest / "file.txt").read_bytes() == b"new\n"
    assert (source / "file.txt").read_bytes() == b"old\n"
    assert not git(source, "status", "--porcelain")
    with pytest.raises(FileExistsError):
        materialize(spec, patch, dest)


def test_refuse_tampered_patch(tmp_path: Path) -> None:
    spec, patch, _ = fixture(tmp_path)
    patch.write_bytes(patch.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="Patch hash"):
        materialize(spec, patch, tmp_path / "new")
    assert not (tmp_path / "new").exists()


@pytest.mark.parametrize("key", ["expected_preimages", "expected_blobs"])
def test_refuse_wrong_blob(tmp_path: Path, key: str) -> None:
    spec, patch, _ = fixture(tmp_path)
    spec[key]["file.txt"] = "0" * 40
    with pytest.raises(ValueError, match="image mismatch"):
        materialize(spec, patch, tmp_path / "new")
