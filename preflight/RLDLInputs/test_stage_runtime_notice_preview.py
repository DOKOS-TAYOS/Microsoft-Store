import hashlib
import tempfile
import unittest
from pathlib import Path

from stage_runtime_notice_preview import EXPECTED, stage


class NoticePreviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ref = self.root / "ref"
        self.ref.mkdir()
        self.out = self.root / "out"
        selected, files = [], []
        for comp in sorted(EXPECTED):
            data = f"synthetic {comp} notice\n".encode()
            filename = comp + ".txt"
            (self.ref / filename).write_bytes(data)
            row = {
                "component": comp,
                "reference_path": filename,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
            selected.append(
                row | {"reference_version": "1", "destination": f"{comp}/LICENSE.txt"}
            )
            files.append(row | {"version": "1"})
        self.plan = {
            "python_reference": "3.14.11 conventional Windows x64",
            "scope": "test fixture",
            "confirmed_reference_candidates": selected,
            "additional_review": [],
        }
        self.manifest = {"files": files}

    def test_exact_baseline(self):
        self.assertEqual(stage(self.ref, self.out, self.plan, self.manifest), 5)
        self.assertTrue((self.out / "PREVIEW_ONLY.json").is_file())
        for row in self.plan["confirmed_reference_candidates"]:
            self.assertEqual(
                (self.out / row["destination"]).read_bytes(),
                (self.ref / row["reference_path"]).read_bytes(),
            )

    def test_modified_input_rejected(self):
        row = self.plan["confirmed_reference_candidates"][0]
        path = self.ref / row["reference_path"]
        data = path.read_bytes()
        path.write_bytes(b"X" + data[1:])
        with self.assertRaises(ValueError):
            stage(self.ref, self.out, self.plan, self.manifest)
        self.assertFalse(self.out.exists())

    def test_missing_component_rejected(self):
        self.plan["confirmed_reference_candidates"].pop()
        with self.assertRaises(ValueError):
            stage(self.ref, self.out, self.plan, self.manifest)

    def test_path_escape_rejected(self):
        self.plan["confirmed_reference_candidates"][0]["destination"] = "../outside"
        with self.assertRaises(ValueError):
            stage(self.ref, self.out, self.plan, self.manifest)
        self.assertFalse((self.root / "outside").exists())

    def test_overwrite_rejected(self):
        self.out.mkdir()
        with self.assertRaises(FileExistsError):
            stage(self.ref, self.out, self.plan, self.manifest)


if __name__ == "__main__":
    unittest.main()
