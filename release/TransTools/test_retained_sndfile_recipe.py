"""Check the exact Git-input derivation without launching PowerShell or a build."""
from __future__ import annotations

import hashlib
import subprocess
import unittest
from pathlib import Path

from retained_sndfile_recipe import BASE_GIT_PATH, BASE_SHA256, derive_retained_recipe


class RetainedSndfileRecipeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        root = Path(__file__).resolve().parents[2]
        cls.original = subprocess.run(
            ["git", "show", f"HEAD:{BASE_GIT_PATH}"], cwd=root,
            check=True, stdout=subprocess.PIPE,
        ).stdout

    def test_exact_input_and_retained_output(self) -> None:
        self.assertEqual(hashlib.sha256(self.original).hexdigest(), BASE_SHA256)
        derived = derive_retained_recipe(self.original)
        self.assertEqual(
            hashlib.sha256(derived).hexdigest(),
            "5cb05cf0e902b219e24ee8b03bdb6888ab9c5163ddeb1ce93406e1bfa98ba485",
        )
        self.assertNotIn(b"Remove-Item $archive\n", derived)
        self.assertEqual(derived.count(b"Retained libsndfile source archive changed."), 2)
        self.assertEqual(derived.count(b"'source-archive-retained.json'"), 1)
        self.assertIn(b"source_archive_sha256", derived)
        self.assertIn(b"git -C $Source archive --format=tar --output=$archive HEAD", derived)
        self.assertIn(b"& $ctest --test-dir $static", derived)
        self.assertEqual(derived, derive_retained_recipe(self.original))

    def test_changed_input_refused(self) -> None:
        for changed in (
            b"",
            self.original + b"# change\n",
            self.original.replace(b"\n", b"\r\n"),
            self.original.replace(b"Remove-Item $archive", b"Write-Output $archive"),
            derive_retained_recipe(self.original),
        ):
            with self.subTest(length=len(changed)), self.assertRaises(ValueError):
                derive_retained_recipe(changed)

    def test_mutable_input_refused(self) -> None:
        with self.assertRaises(ValueError):
            derive_retained_recipe(bytearray(self.original))  # type: ignore[arg-type]


if __name__ == "__main__":
    unittest.main()
