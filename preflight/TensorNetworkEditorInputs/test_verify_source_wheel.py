"""Synthetic wheel/source checks; no build, install or application import."""

from __future__ import annotations

import base64
import csv
import hashlib
import io
import subprocess
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

import verify_source_wheel as gate

DIST = "tensor_network_editor-1.1.1.dist-info/"
VERSION = b'__version__: str = "1.1.1"\n'
PROJECT = b"""[project]
name = "tensor-network-editor"
license = "MIT"
license-files = ["LICENSE", "THIRD_PARTY_LICENSES"]
requires-python = ">=3.11"
dependencies = ["matplotlib>=3.8"]
[project.optional-dependencies]
desktop = ["pywebview>=6.2.1,<7"]
[project.scripts]
tensor-network-editor = "tensor_network_editor.cli:main"
"""
META = b"""Metadata-Version: 2.4
Name: tensor-network-editor
Version: 1.1.1
License-Expression: MIT
License-File: LICENSE
License-File: THIRD_PARTY_LICENSES
Requires-Python: >=3.11
Requires-Dist: matplotlib>=3.8
Provides-Extra: desktop
Requires-Dist: pywebview<7,>=6.2.1; extra == "desktop"

"""


class SourceWheelTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.repo = self.root / "source"
        self.repo.mkdir()
        subprocess.run(["git", "init", "-q", str(self.repo)], check=True)
        self.source = {
            gate.PREFIX + "_version.py": VERSION,
            gate.PREFIX + "cli.py": b"def main(): pass\n",
            gate.PREFIX + "app/static/index.html": b"<html></html>\n",
            "LICENSE": b"Synthetic MIT notice\n",
            "THIRD_PARTY_LICENSES": b"Synthetic third-party notice\n",
        }
        for name, data in {**self.source, "pyproject.toml": PROJECT}.items():
            target = self.repo / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        # Do not let a Windows global core.autocrlf alter the fixture.
        gate.git(self.repo, "config", "core.autocrlf", "false")
        gate.git(self.repo, "add", ".")
        self.tree = gate.git(self.repo, "write-tree").decode().strip()
        self.members = {
            name.removeprefix("src/")
            if name.startswith(gate.PREFIX)
            else DIST + "licenses/" + name: raw
            for name, raw in self.source.items()
        }
        self.members.update(
            {
                DIST + "METADATA": META,
                DIST
                + "WHEEL": b"Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
                DIST
                + "entry_points.txt": b"[console_scripts]\ntensor-network-editor = tensor_network_editor.cli:main\n",
                DIST + "top_level.txt": b"tensor_network_editor\n",
            }
        )
        self.wheel = self.root / "tensor_network_editor-1.1.1-py3-none-any.whl"

    def write_wheel(self, *, bad_record: bool = False) -> str:
        record = io.StringIO(newline="")
        writer = csv.writer(record)
        for name, raw in self.members.items():
            digest = (
                base64.urlsafe_b64encode(hashlib.sha256(raw).digest())
                .decode()
                .rstrip("=")
            )
            writer.writerow([name, "sha256=" + digest, str(len(raw))])
        writer.writerow([DIST + "RECORD", "", ""])
        with ZipFile(self.wheel, "w") as archive:
            for name, raw in self.members.items():
                archive.writestr(name, raw)
            archive.writestr(
                DIST + "RECORD", b"broken" if bad_record else record.getvalue().encode()
            )
        return hashlib.sha256(self.wheel.read_bytes()).hexdigest()

    def verify(self, *, bad_record: bool = False) -> dict:
        return gate.verify(
            self.repo, self.tree, self.wheel, self.write_wheel(bad_record=bad_record)
        )

    def test_exact_package_and_notices(self) -> None:
        result = self.verify()
        self.assertEqual(result["package_members"], 3)
        self.assertEqual(result["matched_source_members"], 5)
        self.assertEqual(result["generated_metadata_members"], 5)

    def test_stale_source_even_with_valid_record(self) -> None:
        self.members["tensor_network_editor/cli.py"] = b"def main(): return 42\n"
        with self.assertRaisesRegex(ValueError, "Wheel bytes differ"):
            self.verify()

    def test_missing_asset(self) -> None:
        del self.members["tensor_network_editor/app/static/index.html"]
        with self.assertRaisesRegex(ValueError, "Missing or extra"):
            self.verify()

    def test_extra_file(self) -> None:
        self.members["tensor_network_editor/extra.py"] = b"# unexpected\n"
        with self.assertRaisesRegex(ValueError, "Unexpected, ambiguous"):
            self.verify()

    def test_dependency_metadata_changed(self) -> None:
        self.members[DIST + "METADATA"] = META.replace(
            b"matplotlib>=3.8", b"matplotlib>=3.0"
        )
        with self.assertRaisesRegex(ValueError, "metadata differs"):
            self.verify()

    def test_notice_changed(self) -> None:
        self.members[DIST + "licenses/LICENSE"] = b"Other notice\n"
        with self.assertRaisesRegex(ValueError, "Wheel bytes differ"):
            self.verify()

    def test_record_changed(self) -> None:
        with self.assertRaisesRegex(ValueError, "RECORD"):
            self.verify(bad_record=True)

    def test_wrong_expected_digest(self) -> None:
        self.write_wheel()
        with self.assertRaisesRegex(ValueError, "reviewed SHA-256"):
            gate.verify(self.repo, self.tree, self.wheel, "0" * 64)


if __name__ == "__main__":
    unittest.main()
