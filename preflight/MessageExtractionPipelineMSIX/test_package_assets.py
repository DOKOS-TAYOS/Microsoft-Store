"""Portable synthetic artwork transformations; no third-party art or listing."""

from __future__ import annotations

import hashlib
from pathlib import Path
import tempfile
import unittest

import package_assets as art
import package_stage as package
from test_package_stage import png


class ArtworkTests(unittest.TestCase):
    def setUp(self) -> None:
        temp_root = Path(tempfile.gettempdir()).resolve()
        base = package.HUB.parent if temp_root == package.HUB or package.HUB in temp_root.parents else temp_root
        temp = tempfile.TemporaryDirectory(dir=base)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.master = self.root / "master.png"
        self.output = self.root / "artwork"
        self.master.write_bytes(png(600))
        self.sha = hashlib.sha256(self.master.read_bytes()).hexdigest()

    def test_derives_nine_package_logos_and_separate_listing_icon(self) -> None:
        report = art.derive(self.master, self.sha, self.output, confirmed=True)
        self.assertEqual(len(report["assets"]), 9)
        rows = package.check_assets(report["assets"], self.output / "Assets")
        self.assertEqual(len(rows), 9)
        self.assertEqual(package._png_dimensions((self.output / "Listing/AppTile300.png").read_bytes()), (300, 300))
        self.assertEqual(report["master_sha256"], self.sha)
        with self.assertRaisesRegex(ValueError, "new directory"):
            art.derive(self.master, self.sha, self.output, confirmed=True)

    def test_derivation_does_not_copy_source_text_metadata(self) -> None:
        from PIL import Image, PngImagePlugin

        text = PngImagePlugin.PngInfo()
        text.add_text("Test", "synthetic private metadata")
        Image.new("RGBA", (600, 600), (0, 64, 128, 255)).save(self.master, pnginfo=text)
        art.derive(self.master, hashlib.sha256(self.master.read_bytes()).hexdigest(),
                   self.output, confirmed=True)
        with Image.open(self.output / "Listing/AppTile300.png") as image:
            self.assertNotIn("Test", image.info)

    def test_requires_explicit_approval_and_exact_master(self) -> None:
        with self.assertRaisesRegex(ValueError, "approved original"):
            art.derive(self.master, self.sha, self.output, confirmed=False)
        with self.assertRaisesRegex(ValueError, "bytes differ"):
            art.derive(self.master, "0" * 64, self.output, confirmed=True)
        self.assertFalse(self.output.exists())

    def test_refuses_small_master_even_if_hash_matches(self) -> None:
        self.master.write_bytes(png(150))
        with self.assertRaisesRegex(ValueError, "square 600"):
            art.derive(self.master, hashlib.sha256(self.master.read_bytes()).hexdigest(), self.output,
                       confirmed=True)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
