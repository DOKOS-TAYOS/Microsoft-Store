"""Regression: sparse worktree and CRLF do not change pinned notice bytes."""
from __future__ import annotations

from pathlib import Path
import subprocess
import tempfile
import unittest

from collect_tne_notices import git_text
from derive_tne import sha


class GitTextTests(unittest.TestCase):
    def test_committed_notice_even_if_checkout_is_missing_or_crlf(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            def git(*args):
                subprocess.run(["git", "-C", work, *args], check=True,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            git("init")
            git("config", "user.email", "test@example.invalid")
            git("config", "user.name", "Notice test")
            git("config", "core.autocrlf", "false")
            p = root / "release" / "LICENSE.txt"
            p.parent.mkdir()
            original = b"Exact notice\n"
            p.write_bytes(original)
            git("add", "release/LICENSE.txt")
            git("commit", "-m", "Exact source notice")
            for altered in (original, b"Exact notice\r\n", None):
                if altered is None:
                    p.unlink()
                else:
                    p.write_bytes(altered)
                self.assertEqual(git_text(root, "release/LICENSE.txt",
                                          sha(original), len(original)), original)
            with self.assertRaises(ValueError):
                git_text(root, "release/LICENSE.txt", "0" * 64, len(original))


if __name__ == "__main__":
    unittest.main()
