"""Disposable local Git fixtures; production ILP64 archives are not prepared."""
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import prepare_shared_ilp64_sources as shared


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args]).decode().strip()


def fixture(root, content, link=None):
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "user.email", "fixture@example.invalid")
    git(root, "config", "user.name", "Fixture")
    (root / "source.txt").write_bytes(content)
    git(root, "add", ".")
    if link:
        git(root, "update-index", "--add", "--cacheinfo", "160000," + link + ",OpenBLAS")
    git(root, "commit", "-qm", "Fixture")
    return git(root, "rev-parse", "HEAD"), git(root, "rev-parse", "HEAD^{tree}"), 1, len(content)


class SharedSourceTest(unittest.TestCase):
    def test_create_and_reuse_without_duplicate_archives(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, recipe = shared.PINS
            roots = {source: root / "source", recipe: root / "recipe"}
            pins = {source: fixture(roots[source], b"source\n")}
            pins[recipe] = fixture(roots[recipe], b"recipe\n", pins[source][0])
            first, second = root / "first", root / "second"
            module_path = root / "hub/preflight/CP314Runtime/prepare_shared_ilp64_sources.py"
            with patch.object(shared, "PINS", pins), patch.object(shared, "__file__", str(module_path)):
                made = shared.prepare(roots, first)
                existing = {k: first / (k + ".tar") for k in pins}
                verified = shared.prepare(roots, second, existing)
                self.assertEqual(made["archives"], verified["archives"])
                self.assertEqual(verified["mode"], "verified-existing")
                self.assertEqual([p.name for p in second.iterdir()], ["shared-ilp64-source-receipt.json"])
                self.assertEqual(made["archives"][1]["gitlinks"], [
                    {"path": "OpenBLAS", "commit": pins[source][0]}
                ])
                with self.assertRaises(ValueError):
                    shared.prepare(roots, root / "incomplete", {source: existing[source]})
                with self.assertRaises(ValueError):
                    shared.prepare(roots, first)
                swapped = {source: existing[recipe], recipe: existing[source]}
                with self.assertRaises(ValueError):
                    shared.prepare(roots, root / "swapped", swapped)
                self.assertFalse((root / "swapped" / "shared-ilp64-source-receipt.json").exists())
            pins[source] = (*pins[source][:3], 999)
            with (patch.object(shared, "PINS", pins),
                  patch.object(shared, "__file__", str(module_path)),
                  self.assertRaisesRegex(ValueError, "blob size")):
                shared.prepare(roots, root / "wrong-size")


if __name__ == "__main__":
    unittest.main()
