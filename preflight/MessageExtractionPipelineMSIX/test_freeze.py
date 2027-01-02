import copy
import subprocess
import tempfile
import unittest
from pathlib import Path

import freeze


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.output = self.root / "output"
        self.git("init", "-q")
        self.git("config", "user.name", "Synthetic test")
        self.git("config", "user.email", "test@example.invalid")
        for relative in (*freeze.RESOURCES, "requirements.txt", "constraints.txt", "scripts/desktop.py"):
            path = self.source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(relative.encode())
        (self.source / ".gitignore").write_text(".env\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "Synthetic source")
        self.pin = dict(freeze.PIN, commit=self.git("rev-parse", "HEAD"),
                        tree=self.git("rev-parse", "HEAD^{tree}"))

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.source), *args],
                                       encoding="utf-8").strip()

    def test_source_and_layout(self):
        hashes = freeze.verify_source(self.source, self.pin)
        self.assertEqual(set(hashes), set(freeze.RESOURCES))
        bundle = self.output / freeze.NAME
        bundle.mkdir(parents=True)
        (bundle / f"{freeze.NAME}.exe").touch()
        for relative in hashes:
            dest = "licenses/upstream/LICENSE" if relative == "LICENSE" else relative
            path = bundle / "_internal" / dest
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((self.source / relative).read_bytes())
        freeze.verify_layout(bundle, hashes)
        (bundle / "_internal/app/audio_worker.py").write_text("different")
        with self.assertRaisesRegex(ValueError, "resource bytes differ"):
            freeze.verify_layout(bundle, hashes)

    def test_reject_wrong_commit_or_tree(self):
        for key in ("commit", "tree"):
            pin = copy.copy(self.pin)
            pin[key] = "0" * 40
            with self.assertRaisesRegex(ValueError, "differs"):
                freeze.verify_source(self.source, pin)

    def test_refuse_ignored_secrets_and_modified_files(self):
        (self.source / ".env").touch()
        with self.assertRaisesRegex(ValueError, "pristine"):
            freeze.verify_source(self.source, self.pin)
        (self.source / ".env").unlink()
        (self.source / "config/mapping.json").write_text("changed")
        with self.assertRaisesRegex(ValueError, "pristine"):
            freeze.verify_source(self.source, self.pin)

    def test_refuse_extra_panel_resource(self):
        (self.source / "app/templates/new.html").touch()
        self.git("add", ".")
        self.git("commit", "-qm", "New resource")
        pin = dict(self.pin, commit=self.git("rev-parse", "HEAD"),
                   tree=self.git("rev-parse", "HEAD^{tree}"))
        with self.assertRaisesRegex(ValueError, "resources changed"):
            freeze.verify_source(self.source, pin)

    def test_command_is_onedir_and_worker_is_data(self):
        command = freeze.build_command(self.source, self.output)
        self.assertIn("--onedir", command)
        self.assertIn("--windowed", command)
        self.assertNotIn("--onefile", command)
        self.assertEqual(command[command.index("--collect-submodules") + 1], "tzdata")
        added = [command[i + 1] for i, x in enumerate(command) if x == "--add-data"]
        self.assertEqual(len(added), len(freeze.RESOURCES))
        self.assertIn(f"{self.source / 'app/audio_worker.py'}:app", added)
        self.assertEqual(command[-1], str(freeze.HERE / "launcher.py"))

    def test_refuse_output_overlap_and_existing(self):
        for output in (self.source, self.source / "out", self.root):
            with self.assertRaises(ValueError):
                freeze.validate_output(self.source, output)
        freeze.validate_output(self.source, self.output)
        self.output.mkdir()
        with self.assertRaises(ValueError):
            freeze.validate_output(self.source, self.output)

    def test_exact_installed_closure(self):
        lock = self.root / "wheel.lock"
        lock.write_text(f"pyinstaller==6.22.3 --hash=sha256:{'a' * 64}\n"
                        f"some-lib==1.0 --hash=sha256:{'b' * 64}\n")
        expected = [("PyInstaller", "6.22.3"), ("some_lib", "1.0"), ("pip", "26.0")]
        freeze.verify_installed(lock, expected)
        for actual in (expected + [("torch", "1.0")], expected[:-2],
                       [("PyInstaller", "6.22.2"), *expected[1:]], expected + expected[:1]):
            with self.assertRaises(ValueError):
                freeze.verify_installed(lock, actual)
        lock.write_text("pyinstaller==6.22.3\n")
        with self.assertRaisesRegex(ValueError, "Invalid"):
            freeze.lock_versions(lock)


if __name__ == "__main__":
    unittest.main()
