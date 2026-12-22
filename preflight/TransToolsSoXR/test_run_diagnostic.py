import copy
import unittest
from pathlib import Path
import tempfile
import run_diagnostic as d


class InputGuards(unittest.TestCase):
    def setUp(self):
        self.manifest = d.read(d.HERE / "inputs.json")

    def test_exact_roster(self):
        rows = d.validate_manifest(self.manifest, d.HERE)
        self.assertEqual(len(rows), 18)

    def test_invalid_identity_and_path(self):
        for key, value in [("filename", "../x.whl"), ("sha256", "0"), ("bytes", 60_000_001),
                           ("url", "https://example.com/packages/x.whl"), ("groups", ["wrong"]),
                           ("version", "1 --extra-index-url bad")]:
            with self.subTest(key=key):
                bad = copy.deepcopy(self.manifest)
                bad["inputs"][0][key] = value
                with self.assertRaises(ValueError):
                    d.validate_manifest(bad, d.HERE)

    def test_group_lock_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            for lock in ("bootstrap", "build", "test"):
                file = lock + ".lock.txt"
                (path / file).write_bytes((d.HERE / file).read_bytes())
            with (path / "build.lock.txt").open("a") as out:
                out.write("extra==1\n")
            with self.assertRaises(ValueError):
                d.validate_manifest(self.manifest, path)

    def test_redirect_denied(self):
        with self.assertRaises(ValueError):
            d.NoRedirect().redirect_request(None, None, 301, None, None, "https://example.com")

    def test_report_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "evidence.json"
            d.emit(path, {"original": 1})
            with self.assertRaises(FileExistsError):
                d.emit(path, {"original": 2})
            self.assertEqual(d.read(path), {"original": 1})


if __name__ == "__main__":
    unittest.main()
