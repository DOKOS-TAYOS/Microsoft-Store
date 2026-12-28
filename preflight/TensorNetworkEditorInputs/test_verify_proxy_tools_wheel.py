"""Synthetic passive tests; never download, build, install or execute proxy-tools."""

from __future__ import annotations

import base64
import csv
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import verify_proxy_tools_wheel as gate


def git_blob(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


class ProxyToolsWheelTests(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.sdist = self.root / "source.tar.gz"
        self.sdist.write_bytes(b"synthetic reviewed source")
        self.module = self.root / "__init__.py"
        self.module.write_bytes(b"# reviewed synthetic module\n")
        self.notice = self.root / "LICENSE.txt"
        self.notice.write_bytes(b"synthetic source notice\n")
        constants = patch.multiple(
            gate,
            SDIST_SHA256=gate.sha256(self.sdist),
            MODULE_BLOB=git_blob(self.module.read_bytes()),
            NOTICE_BLOB=git_blob(self.notice.read_bytes()),
        )
        constants.start()
        self.addCleanup(constants.stop)
        self.wheel = self.root / "proxy_tools-0.1.0-py3-none-any.whl"
        self.report = self.root / "pip-report.json"

    def wheel_and_report(
        self, *, extra: dict[str, bytes] | None = None, bad_record: bool = False
    ) -> str:
        files = {
            gate.MODULE: self.module.read_bytes(),
            gate.DIST_INFO + "METADATA": b"Name: proxy-tools\nVersion: 0.1.0\n",
            gate.DIST_INFO + "WHEEL": b"Root-Is-Purelib: true\nTag: py3-none-any\n",
        }
        files.update(extra or {})
        stream = io.StringIO()
        writer = csv.writer(stream, lineterminator="\n")
        for name, data in files.items():
            digest = (
                base64.urlsafe_b64encode(hashlib.sha256(data).digest())
                .decode()
                .rstrip("=")
            )
            writer.writerow([name, "sha256=" + digest, str(len(data))])
        record = gate.DIST_INFO + "RECORD"
        writer.writerow([record, "", ""])
        files[record] = b"bad" if bad_record else stream.getvalue().encode()
        with ZipFile(self.wheel, "w") as archive:
            for name, data in files.items():
                archive.writestr(name, data)
        digest = gate.sha256(self.wheel)
        self.report.write_text(
            json.dumps(
                {
                    "install": [
                        {
                            "metadata": {"name": "proxy_tools", "version": "0.1.0"},
                            "download_info": {
                                "archive_info": {"hashes": {"sha256": digest}}
                            },
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        return digest

    def verify(self, digest: str) -> dict[str, object]:
        return gate.verify(
            self.sdist,
            self.wheel,
            digest,
            self.report,
            self.module,
            self.notice,
        )

    def test_exact_identity_binding(self) -> None:
        digest = self.wheel_and_report()
        result = self.verify(digest)
        self.assertEqual(result["source_sdist_sha256"], gate.SDIST_SHA256)
        self.assertEqual(result["derived_wheel_sha256"], digest)
        self.assertNotEqual(result["source_sdist_sha256"], digest)
        self.assertNotIn(str(self.root), json.dumps(result))

    def test_reject_wrong_source_or_locked_wheel(self) -> None:
        digest = self.wheel_and_report()
        with self.assertRaisesRegex(ValueError, "hash lock"):
            self.verify("0" * 64)
        self.sdist.write_bytes(b"unreviewed")
        with self.assertRaisesRegex(ValueError, "source archive"):
            self.verify(digest)

    def test_reject_wheel_module_delta_and_unexpected_payload(self) -> None:
        digest = self.wheel_and_report(extra={gate.MODULE: b"unreviewed code"})
        with self.assertRaisesRegex(ValueError, "Wheel module"):
            self.verify(digest)
        digest = self.wheel_and_report(extra={"proxy_tools/other.py": b"unexpected"})
        with self.assertRaisesRegex(ValueError, "Unexpected wheel payload"):
            self.verify(digest)

    def test_reject_unsafe_and_case_ambiguous_names(self) -> None:
        for name in (
            "../outside.py",
            "proxy_tools/../outside.py",
            "Proxy_Tools/__init__.py",
        ):
            with self.subTest(name=name):
                digest = self.wheel_and_report(extra={name: b"bad"})
                with self.assertRaisesRegex(ValueError, "unsafe wheel member"):
                    self.verify(digest)

    def test_reject_unexpected_wheel_metadata(self) -> None:
        digest = self.wheel_and_report(
            extra={gate.DIST_INFO + "METADATA": b"Name: proxy-tools\nVersion: 0.1.1\n"}
        )
        with self.assertRaisesRegex(ValueError, "name/version"):
            self.verify(digest)
        digest = self.wheel_and_report(
            extra={
                gate.DIST_INFO
                + "WHEEL": b"Root-Is-Purelib: true\nTag: cp314-cp314-win_amd64\n"
            }
        )
        with self.assertRaisesRegex(ValueError, "pure-Python"):
            self.verify(digest)

    def test_reject_bad_record(self) -> None:
        digest = self.wheel_and_report(bad_record=True)
        with self.assertRaisesRegex(ValueError, "RECORD"):
            self.verify(digest)

    def test_reject_install_report_with_sdist_digest_or_duplicate(self) -> None:
        digest = self.wheel_and_report()
        data = json.loads(self.report.read_text(encoding="utf-8"))
        item = data["install"][0]
        item["download_info"]["archive_info"]["hashes"]["sha256"] = gate.SDIST_SHA256
        self.report.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Install report"):
            self.verify(digest)
        data["install"].append(item)
        self.report.write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "exactly one"):
            self.verify(digest)

    def test_reject_installed_module_or_notice_delta(self) -> None:
        digest = self.wheel_and_report()
        original = self.module.read_bytes()
        self.module.write_bytes(b"changed installed code")
        with self.assertRaisesRegex(ValueError, "Installed module"):
            self.verify(digest)
        self.module.write_bytes(original)
        self.notice.write_bytes(b"changed source notice")
        with self.assertRaisesRegex(ValueError, "Source license notice"):
            self.verify(digest)


if __name__ == "__main__":
    unittest.main()
