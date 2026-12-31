import io
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from restore_runtime_notice_references import restore, sha


class RestoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.notice = b"test license reference\n"
        self.member = "source/LICENSE"
        self.dest = self.root / "output"

    def fixture(self, zipped=True):
        stream = io.BytesIO()
        if zipped:
            with zipfile.ZipFile(stream, "w") as archive:
                archive.writestr(self.member, self.notice)
        else:
            with tarfile.open(fileobj=stream, mode="w:gz") as archive:
                entry = tarfile.TarInfo(self.member)
                entry.size = len(self.notice)
                archive.addfile(entry, io.BytesIO(self.notice))
        data = stream.getvalue()
        provenance = [
            {
                "component": "example",
                "version": "1",
                "status": "archive hash verified",
                "bytes": len(data),
                "sha256": sha(data),
                "url": "https://example.invalid/a",
                "notice_candidates": [self.member],
            }
        ]
        manifest = {
            "files": [
                {
                    "component": "example",
                    "version": "1",
                    "archive_sha256": sha(data),
                    "archive_member": self.member,
                    "reference_path": "example-1/LICENSE",
                    "bytes": len(self.notice),
                    "sha256": sha(self.notice),
                }
            ]
        }
        return provenance, manifest, data

    def test_zip_and_tar(self):
        for zipped in (True, False):
            p, m, d = self.fixture(zipped)
            output = self.root / str(zipped)
            self.assertEqual(restore(p, m, output, lambda *_, data=d: data), 1)
            self.assertEqual((output / "example-1/LICENSE").read_bytes(), self.notice)

    def test_corrupt_archive_fails_without_output(self):
        p, m, d = self.fixture()
        with self.assertRaises(ValueError):
            restore(p, m, self.dest, lambda *_: d + b"x")
        self.assertFalse(self.dest.exists())

    def test_corrupt_notice_fails_without_output(self):
        p, m, d = self.fixture()
        m["files"][0]["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            restore(p, m, self.dest, lambda *_: d)
        self.assertFalse(self.dest.exists())

    def test_path_escape_rejected(self):
        p, m, d = self.fixture()
        m["files"][0]["reference_path"] = "../outside"
        with self.assertRaises(ValueError):
            restore(p, m, self.dest, lambda *_: d)
        self.assertFalse((self.root / "outside").exists())

    def test_no_overwrite(self):
        p, m, d = self.fixture()
        self.dest.mkdir()
        with self.assertRaises(FileExistsError):
            restore(p, m, self.dest, lambda *_: d)


if __name__ == "__main__":
    unittest.main()
