"""Synthetic tests; not production resolution or Windows acceptance."""
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from record_wheelhouse import record


class RecordWheelhouseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.wheels = self.root / "wheels"
        self.wheels.mkdir()
        self.requirements = self.root / "requirements.txt"
        self.requirements.write_text("Example_Pkg>=1\n", encoding="utf-8")

    def wheel(self, filename="Example_Pkg-1.0-py3-none-any.whl", name="Example_Pkg", member=None):
        with ZipFile(self.wheels / filename, "w") as archive:
            archive.writestr("Example_Pkg-1.0.dist-info/METADATA",
                             f"Metadata-Version: 2.4\nName: {name}\nVersion: 1.0\nLicense-Expression: MIT\nRequires-Dist: numpy>=1\n")
            archive.writestr("Example_Pkg-1.0.dist-info/licenses/LICENSE", "synthetic")
            archive.writestr("example/native.dll", b"not a DLL")
            if member:
                archive.writestr(member, "unexpected")

    def test_inventory_and_hash_lock(self):
        self.wheel()
        lock, data = record(self.wheels, self.requirements)
        item = data["wheels"][0]
        self.assertIn(f'example-pkg==1.0 --hash=sha256:{item["sha256"]}', lock)
        self.assertEqual(item["native_member_candidates"], ["example/native.dll"])
        self.assertEqual(item["license_expression"], "MIT")
        self.assertEqual(len(item["notice_member_candidates"]), 1)
        self.assertEqual(len(data["requirements_sha256"]), 64)

    def test_compound_resource_notice_names(self) -> None:
        self.wheel()
        members = [
            "example/fonts/family-copying-gpl.txt",
            "example/fonts/family-copying.txt",
            "example/fonts/family-license.txt",
        ]
        with ZipFile(self.wheels / "Example_Pkg-1.0-py3-none-any.whl", "a") as archive:
            for member in members:
                archive.writestr(member, "synthetic notice")
            archive.writestr("example/fonts/family-prelicense.txt", "not a candidate")
            archive.writestr("example/fonts/family-license-resources/", "")
        _, data = record(self.wheels, self.requirements)
        self.assertEqual(
            data["wheels"][0]["notice_member_candidates"],
            sorted(["Example_Pkg-1.0.dist-info/licenses/LICENSE", *members]),
        )

    def test_refuse_duplicate_distribution(self):
        self.wheel()
        self.wheel(filename="different-1.0-py3-none-any.whl", name="example-pkg")
        with self.assertRaisesRegex(ValueError, "one wheel"):
            record(self.wheels, self.requirements)

    def test_refuse_path_traversal(self):
        self.wheel(member="../outside")
        with self.assertRaisesRegex(ValueError, "Unsafe wheel member"):
            record(self.wheels, self.requirements)

    def test_refuse_sdist(self):
        (self.wheels / "example.tar.gz").touch()
        with self.assertRaisesRegex(ValueError, "only regular"):
            record(self.wheels, self.requirements)


if __name__ == "__main__":
    unittest.main()
