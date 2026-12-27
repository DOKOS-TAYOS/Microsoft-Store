"""Portable safety tests for the separate private TT font test copy."""
import tempfile
import unittest
from pathlib import Path

from derive_tne import row
from preview_tt_reportlab_font_exclusion import project, write_test_copy, safe_root


class FontProjectionTest(unittest.TestCase):
    def test_unreviewed_roster_rejected(self):
        with self.assertRaisesRegex(ValueError, "Not the reviewed"):
            project({"TransTools.exe": row("TransTools.exe", b"fixture")})

    def test_copy_only_selected_preserves_baseline(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[3]) as temp:
            root = Path(temp)
            src, dst = root / "native", root / "test"
            files = {"TransTools.exe": b"fixture", "_internal/reportlab/fonts/foo.afm": b"font"}
            rows = {name: row(name, b) for name, b in files.items()}
            for name, b in files.items():
                file = src / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(b)
            kept = {"TransTools.exe": rows["TransTools.exe"]}
            write_test_copy(src, dst, rows, kept)
            self.assertEqual((dst / "payload/TransTools.exe").read_bytes(), b"fixture")
            self.assertFalse((dst / "payload/_internal/reportlab/fonts").exists())
            self.assertEqual((src / "_internal/reportlab/fonts/foo.afm").read_bytes(), b"font")
            with self.assertRaisesRegex(ValueError, "fresh output"):
                write_test_copy(src, dst, rows, kept)

    def test_nested_destination_refused(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[3]) as temp:
            src = Path(temp) / "native"
            src.mkdir()
            with self.assertRaisesRegex(ValueError, "disjoint"):
                write_test_copy(src, src / "test", {}, {})
            self.assertFalse((src / "test").exists())

    def test_mutated_source_refused_before_writing(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[3]) as temp:
            src, dst = Path(temp) / "native", Path(temp) / "test"
            src.mkdir()
            (src / "x").write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError, "Tree file identity differs"):
                write_test_copy(src, dst, {"x": row("x", b"good")}, {})
            self.assertFalse(dst.exists())

    def test_linked_path_rejected(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[3]) as temp:
            root = Path(temp)
            real = root / "real"
            real.mkdir()
            alias = root / "alias"
            try:
                alias.symlink_to(real, target_is_directory=True)
            except OSError:
                self.skipTest("symlink creation unavailable")
            with self.assertRaisesRegex(ValueError, "Linked"):
                safe_root(alias / "new", existing=False)


if __name__ == "__main__":
    unittest.main()
