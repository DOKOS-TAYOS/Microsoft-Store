from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import verify_payload as gate


class PayloadTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.entry = self.root / "TensorNetworkEditor.exe"
        self.entry.write_bytes(b"synthetic executable")
        self.sha = hashlib.sha256(self.entry.read_bytes()).hexdigest()
        self.base = self.root / gate.BASE_LIBRARY
        self.base.parent.mkdir()
        with ZipFile(self.base, "w") as archive:
            archive.writestr("encodings/__init__.pyc", b"synthetic")
        self.reader = patch.object(
            gate, "archive_names", return_value=(["PYZ.pyz"], ["PIL.Image"])
        )
        self.mock_reader = self.reader.start()
        self.addCleanup(self.reader.stop)

    def verify(self) -> dict:
        return gate.verify(self.root, "tne", self.sha)

    def test_absence_binds_all_four_name_lists(self) -> None:
        result = self.verify()
        self.assertEqual(result["assessment"], "not_found")
        self.assertEqual(
            result["counts"], {"loose": 2, "carchive": 1, "pyz": 1, "base_library": 1}
        )
        self.assertEqual(len(result["inventory_sha256"]), 64)

    def test_regression_and_differential_exact_entry_binding(self) -> None:
        for app, filename in (
            ("rl", "RegressionLab.exe"),
            ("dl", "DifferentialLab.exe"),
        ):
            with self.subTest(app=app):
                replacement = self.root / filename
                self.entry.rename(replacement)
                try:
                    result = gate.verify(self.root, app, self.sha)
                    self.assertEqual(result["app"], app)
                    self.assertEqual(result["assessment"], "not_found")
                    self.assertEqual(result["entry_sha256"], self.sha)
                    with self.assertRaises(ValueError):
                        gate.verify(self.root, "tne", self.sha)
                finally:
                    replacement.rename(self.entry)

    def test_native_extension_detected(self) -> None:
        target = self.root / "_internal/PIL/_imagingmath.cp314-win_amd64.pyd"
        target.parent.mkdir()
        target.write_bytes(b"synthetic")
        self.assertEqual(
            self.verify()["matches"]["loose"],
            [target.relative_to(self.root).as_posix()],
        )

    def test_carchive_module_detected(self) -> None:
        self.mock_reader.return_value = (["PIL\\ImageMath.pyc"], ["PIL.Image"])
        self.assertEqual(self.verify()["assessment"], "implementation_name_found")

    def test_pyz_module_detected_case_insensitively(self) -> None:
        self.mock_reader.return_value = (["PYZ.pyz"], ["pil.IMAGEMATH"])
        self.assertEqual(self.verify()["matches"]["pyz"], ["pil.IMAGEMATH"])

    def test_base_zip_module_detected(self) -> None:
        with ZipFile(self.base, "a") as archive:
            archive.writestr("PIL/ImageMath.pyc", b"synthetic")
        self.assertEqual(
            self.verify()["matches"]["base_library"], ["PIL/ImageMath.pyc"]
        )

    def test_wrong_entry_digest_rejected(self) -> None:
        with self.assertRaises(ValueError):
            gate.verify(self.root, "tne", "0" * 64)

    def test_additional_archive_rejected(self) -> None:
        (self.root / "unknown.whl").touch()
        with self.assertRaises(ValueError):
            self.verify()

    def test_unreadable_archive_is_not_absence(self) -> None:
        self.mock_reader.side_effect = ValueError("bad archive")
        with self.assertRaises(ValueError):
            self.verify()

    def test_second_executable_rejected(self) -> None:
        (self.root / "another.exe").touch()
        with self.assertRaises(ValueError):
            self.verify()

    def test_payload_change_rejected(self) -> None:
        def change(_: Path) -> tuple[list[str], list[str]]:
            self.entry.write_bytes(b"changed")
            return ["PYZ.pyz"], ["PIL.Image"]

        self.mock_reader.side_effect = change
        with self.assertRaises(ValueError):
            self.verify()


if __name__ == "__main__":
    unittest.main()
