"""Synthetic archive fixtures, no real runtime needed."""

import tempfile
import unittest
import zipfile
from pathlib import Path

from inspect_tcltk_runtime import inspect, marker_versions


class TclTkInspectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "DLLs").mkdir()

    def archive(
        self, component, name, *, version="9.0.5", unsafe=False, newline="\n", suffix=""
    ):
        path = self.root / "DLLs" / name
        path.write_bytes(b"MZ" + b"\0" * 2048)  # synthetic PE prefix
        script = "init.tcl" if component == "tcl" else "tk.tcl"
        with zipfile.ZipFile(path, "a", compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr(
                f"{component}_library/{script}",
                f"package require -exact {component} {version}{newline}{suffix}",
            )
            z.writestr(f"{component}_library/license.terms", "fixture only")
            if unsafe:
                z.writestr("../outside", "reject")
        return path

    def test_embedded_dll(self):
        self.archive("tcl", "tcl90.dll")
        self.archive("tk", "tcl9tk90.dll")
        result = inspect(self.root)
        self.assertEqual(result["issues"], [])
        self.assertEqual(len(result["evidence"]), 4)
        self.assertTrue(all(x["zip"] for x in result["containers"]))

    def test_companion_archives(self):
        self.archive("tcl", "libtcl9.0.5.zip")
        self.archive("tk", "libtk9.0.5.zip")
        self.assertEqual(inspect(self.root)["issues"], [])

    def test_loose_directories(self):
        for comp, marker in (("tcl", "init.tcl"), ("tk", "tk.tcl")):
            directory = self.root / "tcl" / f"{comp}9.0"
            directory.mkdir(parents=True)
            (directory / marker).write_text(f"package require -exact {comp} 9.0.5\n")
        self.assertEqual(inspect(self.root)["issues"], [])

    def test_wrong_version(self):
        self.archive("tcl", "tcl90.dll", version="9.0.4")
        self.archive("tk", "tcl9tk90.dll")
        self.assertEqual(len(inspect(self.root)["issues"]), 1)

    def test_identical_embedded_and_companion_crlf(self):
        for comp, dll in (("tcl", "tcl90.dll"), ("tk", "tcl9tk90.dll")):
            self.archive(comp, dll, newline="\r\n")
            self.archive(comp, f"lib{comp}9.0.5.zip", newline="\r\n")
        result = inspect(self.root)
        self.assertEqual(result["issues"], [])
        self.assertEqual(len(result["evidence"]), 8)

    def test_divergent_marker_rejected_even_same_version(self):
        self.archive("tcl", "tcl90.dll")
        self.archive("tcl", "libtcl9.0.5.zip", suffix="# different bytes\n")
        self.archive("tk", "tcl9tk90.dll")
        self.assertEqual(len(inspect(self.root)["issues"]), 1)

    def test_conflicting_versions_rejected(self):
        self.archive("tcl", "tcl90.dll")
        self.archive("tcl", "libtcl9.0.5.zip", version="9.0.4")
        self.archive("tk", "tcl9tk90.dll")
        self.assertEqual(len(inspect(self.root)["issues"]), 1)

    def test_unsafe_archive_rejected(self):
        self.archive("tcl", "tcl90.dll", unsafe=True)
        self.archive("tk", "tcl9tk90.dll")
        self.assertTrue(inspect(self.root)["issues"])
        self.assertFalse((self.root / "outside").exists())

    def test_exact_upstream_marker_form(self):
        self.assertEqual(
            marker_versions(b"package require -exact tk  9.0.5\n", "tk"), ["9.0.5"]
        )
        self.assertEqual(
            marker_versions(b"# package require -exact tk 9.0.5\n", "tk"), []
        )


if __name__ == "__main__":
    unittest.main()
