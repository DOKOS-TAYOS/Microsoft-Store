import io
import tarfile

import pytest
from verify_openblas_source import git_hash, inspect

COMMIT = "a" * 40


def archive(path, prefix, files):
    with tarfile.open(path, "w:gz") as tar:
        for name, data in files.items():
            entry = tarfile.TarInfo(f"{prefix}-{COMMIT}/{name}")
            entry.mode = 0o644
            entry.size = len(data)
            tar.addfile(entry, io.BytesIO(data))


def test_tree_and_tamper(tmp_path):
    path = tmp_path / "source.tar.gz"
    data = b"source\n"
    tree = git_hash("tree", b"100644 LICENSE\0" + bytes.fromhex(git_hash("blob", data)))
    archive(path, "OpenBLAS", {"LICENSE": data})
    result = inspect(path, COMMIT, tree)
    assert result["git_tree"] == tree and result["files"] == 1
    archive(path, "OpenBLAS", {"LICENSE": b"changed"})
    with pytest.raises(ValueError):
        inspect(path, COMMIT, tree)


def test_wrapper_gitlink(tmp_path):
    path = tmp_path / "wrapper.tar.gz"
    data = b"source\n"
    blob = git_hash("blob", data)
    link = "b" * 40
    tree = git_hash(
        "tree",
        b"100644 LICENSE\0"
        + bytes.fromhex(blob)
        + b"160000 OpenBLAS\0"
        + bytes.fromhex(link),
    )
    archive(path, "openblas-libs", {"LICENSE": data})
    roster = {
        "commit": COMMIT,
        "tree": tree,
        "entries": [
            {"path": "LICENSE", "mode": "100644", "type": "blob", "sha": blob},
            {"path": "OpenBLAS", "mode": "160000", "type": "commit", "sha": link},
        ],
    }
    assert inspect(path, COMMIT, tree, roster)["git_tree"] == tree
    roster["entries"][1]["sha"] = "c" * 40
    with pytest.raises(ValueError):
        inspect(path, COMMIT, tree, roster)
