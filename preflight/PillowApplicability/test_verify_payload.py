from __future__ import annotations

import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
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
        self.assertNotIn("app_components", result)
        self.assertEqual(
            result["counts"], {"loose": 2, "carchive": 1, "pyz": 1, "base_library": 1}
        )
        self.assertEqual(len(result["inventory_sha256"]), 64)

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

    def test_tne_metadata_alone_is_not_rendering_code(self) -> None:
        target = self.root / "_internal/matplotlib-3.11.2.dist-info/METADATA"
        target.parent.mkdir()
        target.write_bytes(b"synthetic")
        self.mock_reader.return_value = (["PYZ.pyz"], ["tensor_network_editor"])
        result = gate.verify(self.root, "tne", self.sha, require_app_components=True)
        self.assertEqual(result["assessment"], "not_found")
        presence = result["app_components"]
        self.assertEqual(presence["assessment"], "required_names_missing")
        self.assertIn("module:matplotlib.pyplot", presence["missing"])
        self.assertIn("module:PIL.Image", presence["missing"])

    def test_tne_positive_components_and_pillow_are_separate(self) -> None:
        for name in gate.TNE_FILES:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"synthetic")
        # A collected loose source module is valid, a dist-info record is not.
        loose = self.root / "_internal/PIL/PngImagePlugin.py"
        loose.parent.mkdir(parents=True, exist_ok=True)
        loose.write_bytes(b"synthetic")
        inner = [name for name in gate.TNE_MODULES if name != "PIL.PngImagePlugin"]
        self.mock_reader.return_value = (["PYZ.pyz"], inner)
        result = gate.verify(self.root, "tne", self.sha, require_app_components=True)
        self.assertEqual(result["app_components"]["assessment"], "required_names_present")
        self.assertEqual(
            result["app_components"]["matches"]["module:PIL.PngImagePlugin"],
            ["loose:_internal/PIL/PngImagePlugin.py"],
        )
        self.mock_reader.return_value = (["PYZ.pyz"], inner + ["PIL.ImageMath"])
        result = gate.verify(self.root, "tne", self.sha, require_app_components=True)
        self.assertEqual(result["app_components"]["assessment"], "required_names_present")
        self.assertEqual(result["assessment"], "implementation_name_found")

    def test_tne_wrong_native_variant_is_not_the_reviewed_name(self) -> None:
        required = "_internal/matplotlib/backends/_backend_agg.cp314-win_amd64.pyd"
        groups = {
            "loose": [name for name in gate.TNE_FILES if name != required] + [
                "_internal/matplotlib/backends/_backend_agg.cp312-win_amd64.pyd",
            ],
            "carchive": ["PYZ.pyz"],
            "pyz": list(gate.TNE_MODULES),
            "base_library": [],
        }
        result = gate.app_component_presence("tne", groups)
        self.assertEqual(result["missing"], ["file:" + required])

    def test_tt_store_hook_and_resources_required_in_correct_locations(self) -> None:
        entry = self.root / "TransTools.exe"
        self.entry.rename(entry)
        for name in gate.TT_FILES:
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"synthetic")
        self.mock_reader.return_value = (
            ["PYZ.pyz", "store_main", "store_portaudio_hook"],
            list(gate.TT_MODULES),
        )
        result = gate.verify(self.root, "tt", self.sha, require_app_components=True)
        self.assertEqual(result["app_components"]["assessment"], "required_names_present")
        self.mock_reader.return_value = (
            ["PYZ.pyz", "store_main"],
            list(gate.TT_MODULES) + ["store_portaudio_hook"],
        )
        (self.root / "_internal/locales/es.json").unlink()
        result = gate.verify(self.root, "tt", self.sha, require_app_components=True)
        self.assertEqual(
            result["app_components"]["missing"],
            ["carchive:store_portaudio_hook", "file:_internal/locales/es.json"],
        )
        self.assertEqual(result["assessment"], "not_found")

    def test_cli_optional_presence_failure_is_nonzero(self) -> None:
        args = [
            "verify_payload", "--root", str(self.root), "--app", "tne",
            "--entry-sha256", self.sha,
        ]
        with patch("sys.argv", args), redirect_stdout(io.StringIO()) as out:
            self.assertEqual(gate.main(), 0)
        self.assertNotIn("app_components", json.loads(out.getvalue()))
        with (
            patch("sys.argv", args + ["--require-app-components"]),
            redirect_stdout(io.StringIO()) as out,
        ):
            self.assertEqual(gate.main(), 1)
        self.assertEqual(json.loads(out.getvalue())["assessment"], "not_found")


if __name__ == "__main__":
    unittest.main()
