"""Small local Git fixtures; never rebuild or use actual source payloads."""
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from prepare_tt_exact_source_archives import sha, tree_rows
import prepare_tt_updated_source_archive as helper


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args]).decode().strip()


class UpdatedSourceArchiveTest(unittest.TestCase):
    def test_exact_application_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "repo"
            root.mkdir()
            git(root, "init", "-q")
            git(root, "config", "user.name", "Fixture")
            git(root, "config", "user.email", "fixture@example.invalid")
            (root / "example.txt").write_bytes(b"fixture\n")
            git(root, "add", ".")
            git(root, "commit", "-qm", "Fixture")
            commit, tree = git(root, "rev-parse", "HEAD"), git(root, "rev-parse", "HEAD^{tree}")
            rows, _ = tree_rows(root, commit, tree)
            roster = sha(b"".join(f"{oid}\t{name}\n".encode() for name, oid, _ in rows))
            out = Path(temp) / "out"
            fixture_hub = Path(temp) / "hub" / "preflight" / "CP314Runtime" / "helper.py"
            with (patch.object(helper, "__file__", str(fixture_hub)),
                  patch.object(helper, "SOURCE", commit), patch.object(helper, "SOURCE_TREE", tree),
                  patch.object(helper, "ROSTER_SHA", roster), patch.object(helper, "FILE_COUNT", 1),
                  patch.object(helper, "UNPACKED_BYTES", 8)):
                report = helper.prepare(root, out)
                self.assertEqual(report["file_count"], 1)
                self.assertEqual(report["commit"], commit)
                with tarfile.open(out / "transtools-source.tar") as archive:
                    self.assertEqual(archive.getnames(), ["example.txt"])
                    self.assertEqual(archive.extractfile("example.txt").read(), b"fixture\n")
                self.assertEqual(set(p.name for p in out.iterdir()), {"transtools-source.tar", "source-archive-receipt.json"})
                with self.assertRaisesRegex(ValueError, "fresh output"):
                    helper.prepare(root, out)
                with patch.object(helper, "ROSTER_SHA", "0" * 64), self.assertRaisesRegex(ValueError, "roster"):
                    helper.prepare(root, Path(temp) / "bad")
                self.assertFalse((Path(temp) / "bad").exists())


if __name__ == "__main__":
    unittest.main()
