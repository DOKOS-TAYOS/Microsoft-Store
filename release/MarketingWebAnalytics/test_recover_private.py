"""Focused recovery tests; only synthetic files, no build or runtime."""
from __future__ import annotations

import hashlib
import os
import tempfile
import unittest
from pathlib import Path

import recover_private as recovery

VERIFIER = recovery.load_exact(
    "test_recovery_ledger", recovery.HUB / "release/TransTools/final_file_ledger.py",
    recovery.CORRECTED_LEDGER_SHA,
)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.candidate = self.work / "candidate"
        self.candidate.mkdir()
        self.exe = self.candidate / "MarketingWebAnalytics.exe"
        self.exe.write_bytes(b"synthetic executable bytes, not runnable")
        self.rows = VERIFIER.capture_tree(self.candidate)
        self.raw = VERIFIER.encode_ledger(self.rows)
        self.sha = hashlib.sha256(self.raw).hexdigest()

    def verify(self, rows=None, raw=None, sha=None):
        return recovery.verify_candidate(
            VERIFIER, self.candidate, {"frozen": self.rows if rows is None else rows},
            self.raw if raw is None else raw, self.sha if sha is None else sha,
        )

    def test_exact_capture_and_exclusive_write(self):
        rows, raw = self.verify()
        recovery.write_retention(self.work, VERIFIER, rows, raw)
        self.assertEqual((self.work / "retained-file-ledger.json").read_bytes(), self.raw)
        original = (self.work / "retention-status.json").read_bytes()
        with self.assertRaises(ValueError):
            recovery.write_retention(self.work, VERIFIER, rows, raw)
        self.assertEqual((self.work / "retention-status.json").read_bytes(), original)

    def test_changed_candidate(self):
        self.exe.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            self.verify()
        self.assertFalse((self.work / "retention-status.json").exists())

    def test_extra_file(self):
        (self.candidate / "extra").write_bytes(b"extra")
        with self.assertRaises(ValueError):
            self.verify()

    def test_report_mismatch(self):
        rows = [dict(self.rows[0], sha256="0" * 64)]
        with self.assertRaises(ValueError):
            self.verify(rows=rows)

    def test_wrong_provisional_pin(self):
        with self.assertRaises(ValueError):
            self.verify(sha="0" * 64)

    def test_symlink_rejected(self):
        try:
            (self.candidate / "link").symlink_to(self.exe)
        except (OSError, NotImplementedError):
            self.skipTest("Symlink creation unavailable")
        with self.assertRaises(ValueError):
            self.verify()

    def test_hardlink_rejected(self):
        try:
            os.link(self.exe, self.candidate / "link")
        except (OSError, NotImplementedError):
            self.skipTest("Hard link creation unavailable")
        with self.assertRaises(ValueError):
            self.verify()


if __name__ == "__main__":
    unittest.main()
