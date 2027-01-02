"""Portable synthetic tests; no pip install, Windows build or network calls."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from verify_install_report import verify_report


class ReportTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.wheelhouse = self.root / "wheel house"
        self.wheelhouse.mkdir()
        self.path = self.root / "report.json"
        self.wheel = {"name": "pyinstaller", "version": "6.22.3",
                      "filename": "pyinstaller-6.22.3-py3-none-win_amd64.whl",
                      "sha256": "a" * 64}
        self.inventory = {"wheels": [self.wheel]}
        self.installed = [("PyInstaller", "6.22.3"), ("pip", "26.0")]
        self.report = {
            "version": "1", "pip_version": "26.0",
            "environment": {
                "implementation_name": "cpython", "platform_python_implementation": "CPython",
                "os_name": "nt", "sys_platform": "win32", "python_full_version": "3.14.11",
                "platform_machine": "AMD64", "python_version": "3.14",
            },
            "install": [{
                "metadata": {"name": "PyInstaller", "version": "6.22.3"},
                "download_info": {
                    "url": (self.wheelhouse / self.wheel["filename"]).as_uri(),
                    "archive_info": {"hashes": {"sha256": self.wheel["sha256"]}},
                },
                "is_yanked": False,
            }],
        }

    def check(self, report=None, installed=None, digest=None):
        data = json.dumps(self.report if report is None else report).encode()
        self.path.write_bytes(data)
        return verify_report(self.path, digest or hashlib.sha256(data).hexdigest(),
                             self.wheelhouse, self.inventory, "3.14.11",
                             self.installed if installed is None else installed)

    def test_exact_match_sanitized(self):
        result = self.check()
        self.assertEqual(result["wheels"], [self.wheel])
        self.assertEqual(result["report_sha256"], hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.assertNotIn(str(self.root), json.dumps(result))
        self.assertNotIn("file:", json.dumps(result))

    def test_reviewed_digest_required(self):
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.check(digest="0" * 64)

    def test_wrong_report_schema_or_environment(self):
        for key, value in (("version", "2"), ("pip_version", "99"), ("environment", {})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.check(self.report | {key: value})

    def test_missing_duplicate_or_extra_entries(self):
        entry = self.report["install"][0]
        extra = copy.deepcopy(entry)
        extra["metadata"]["name"] = "other"
        for entries in ([], [entry, entry], [entry, extra]):
            with self.subTest(entries=len(entries)), self.assertRaises(ValueError):
                self.check(self.report | {"install": entries})

    def test_wrong_local_file_remote_file_or_query(self):
        for url in ((self.root / self.wheel["filename"]).as_uri(),
                    "https://example.invalid/" + self.wheel["filename"],
                    "file://remote.invalid/" + self.wheel["filename"],
                    self.report["install"][0]["download_info"]["url"] + "?x=y"):
            report = copy.deepcopy(self.report)
            report["install"][0]["download_info"]["url"] = url
            with self.subTest(url=url), self.assertRaises(ValueError):
                self.check(report)

    def test_wrong_version_hash_or_yanked(self):
        for field in ("version", "hash", "yanked", "legacy"):
            report = copy.deepcopy(self.report)
            entry = report["install"][0]
            if field == "version":
                entry["metadata"]["version"] = "6.22.2"
            elif field == "hash":
                entry["download_info"]["archive_info"]["hashes"]["sha256"] = "b" * 64
            elif field == "legacy":
                entry["download_info"]["archive_info"]["hash"] = "sha256=" + "b" * 64
            else:
                entry["is_yanked"] = True
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.check(report)

    def test_wrong_installed_roster(self):
        for installed in (self.installed + [("other", "1")], self.installed[:1],
                          self.installed + [("pyinstaller", "6.22.3")],
                          [("PyInstaller", "6.22.2"), ("pip", "26.0")]):
            with self.subTest(installed=installed), self.assertRaises(ValueError):
                self.check(installed=installed)

    def test_duplicate_json_keys(self):
        data = b'{"version":"1","version":"1"}'
        self.path.write_bytes(data)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            verify_report(self.path, hashlib.sha256(data).hexdigest(), self.wheelhouse,
                          self.inventory, "3.14.11", self.installed)


if __name__ == "__main__":
    unittest.main()
