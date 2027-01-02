"""Portable tests for the opt-in maintained-source identity gate."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from inspect_freeze import verify_source_tree


class SourceTreeTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Synthetic test")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "core.autocrlf", "true")
        (self.root / "src").mkdir()
        (self.root / "src" / "entry.py").write_bytes(b"pass\n")
        (self.root / ".gitignore").write_bytes(b"*.tmp\n")
        self.git("add", ".")
        self.git("commit", "-qm", "Synthetic source")
        self.commit = self.git("rev-parse", "HEAD").decode().strip()
        self.tree = self.git("rev-parse", "HEAD^{tree}").decode().strip()

    def git(self, *args: str) -> bytes:
        return subprocess.check_output(["git", "-C", str(self.root), *args], stderr=subprocess.DEVNULL)

    def test_exact_source(self) -> None:
        self.assertEqual(verify_source_tree(self.root, self.commit, self.tree), 2)

    def test_crlf_bytes_hidden_from_status_are_not_exact(self) -> None:
        entry = self.root / "src" / "entry.py"
        entry.unlink()
        self.git("checkout-index", "--force", "--", "src/entry.py")
        self.assertEqual(entry.read_bytes(), b"pass\r\n")
        # A status-only guard is insufficient even if an index flag hides
        # the working-tree difference from Git's ordinary status check.
        self.git("update-index", "--assume-unchanged", "--", "src/entry.py")
        self.assertEqual(self.git("status", "--porcelain"), b"")
        with self.assertRaisesRegex(ValueError, "Source bytes differ from Git blob"):
            verify_source_tree(self.root, self.commit, self.tree)
        self.assertEqual(entry.read_bytes(), b"pass\r\n")

    def test_extra_ignored_file_rejected(self) -> None:
        (self.root / "src" / "unreviewed.tmp").write_bytes(b"extra")
        with self.assertRaisesRegex(ValueError, "no changed or extra files"):
            verify_source_tree(self.root, self.commit, self.tree)

    def test_wrong_commit_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unexpected source commit or tree"):
            verify_source_tree(self.root, "0" * 40, self.tree)


if __name__ == "__main__":
    unittest.main()
