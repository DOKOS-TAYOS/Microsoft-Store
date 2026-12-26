"""Synthetic passive wheel closure tests, independent of host operating system."""

from __future__ import annotations

import base64
import csv
import hashlib
import io
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

import review_target_wheels as target


def make_wheel(
    root: Path,
    name: str,
    version: str = "1.0",
    *,
    deps: tuple[str, ...] = (),
    python: str = ">=3.11",
    tag: str = "py3-none-any",
    broken: bool = False,
) -> Path:
    dist = f"{name}-{version}.dist-info"
    filename = root / f"{name}-{version}-{tag}.whl"
    meta = f"Metadata-Version: 2.4\nName: {name}\nVersion: {version}\nRequires-Python: {python}\n"
    meta += "".join(f"Requires-Dist: {dep}\n" for dep in deps)
    contents = {
        f"{dist}/METADATA": meta.encode(),
        f"{name}/__init__.py": b"# fictional\n",
    }
    record_name = f"{dist}/RECORD"
    output = io.StringIO(newline="")
    writer = csv.writer(output)
    for member, data in contents.items():
        digest = hashlib.sha256(data).digest()
        if broken and member.endswith(".py"):
            digest = b"x" * 32
        writer.writerow(
            [
                member,
                "sha256=" + base64.urlsafe_b64encode(digest).decode().rstrip("="),
                len(data),
            ]
        )
    writer.writerow([record_name, "", ""])
    with ZipFile(filename, "w") as archive:
        for member, data in contents.items():
            archive.writestr(member, data)
        archive.writestr(record_name, output.getvalue().encode())
    return filename


class TargetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.wh = self.root / "wheels"
        self.wh.mkdir()
        self.requirements = self.root / "requirements.txt"
        self.constraints = self.root / "constraints.txt"
        self.lock = self.root / "requirements.lock.txt"
        self.requirements.write_text("demo==1.0\n")
        self.constraints.write_text("dep==1.0\n")
        make_wheel(
            self.wh,
            "demo",
            deps=(
                'dep>=1; sys_platform == "win32"',
                'linuxonly; sys_platform == "linux"',
                'optional; extra == "all"',
            ),
        )
        self.dep = make_wheel(self.wh, "dep", tag="cp314-cp314-win_amd64")
        make_wheel(self.wh, "pyinstaller", "6.22.3")

    def reviewed(self) -> dict:
        lock, _ = target.record(self.wh, self.requirements)
        self.lock.write_bytes(lock.encode())
        return self.run_review()

    def run_review(self) -> dict:
        return target.review(
            self.wh,
            self.requirements,
            self.constraints,
            self.lock,
            python="3.14.11",
            windows_release="11",
            windows_build="10.0.26200",
            freezer="6.22.3",
        )

    def test_explicit_target_markers_and_exact_records(self) -> None:
        proof = self.reviewed()
        self.assertEqual(proof["target"]["sys_platform"], "win32")
        self.assertEqual(
            [w["name"] for w in proof["wheels"]], ["demo", "dep", "pyinstaller"]
        )
        self.assertTrue(all(w["record_members_verified"] == 3 for w in proof["wheels"]))
        self.assertEqual(len(proof["dependency_edges"]), 1)

    def test_missing_target_dependency(self) -> None:
        self.dep.unlink()
        with self.assertRaisesRegex(ValueError, "Missing target dependency"):
            self.reviewed()

    def test_unused_wheel(self) -> None:
        make_wheel(self.wh, "linuxonly")
        with self.assertRaisesRegex(ValueError, "Unused target wheels"):
            self.reviewed()

    def test_constraints(self) -> None:
        self.constraints.write_text("dep==2.0\n")
        with self.assertRaisesRegex(ValueError, "does not meet constraint"):
            self.reviewed()

    def test_wrong_version(self) -> None:
        self.dep.unlink()
        make_wheel(self.wh, "dep", "0.9")
        with self.assertRaisesRegex(ValueError, "does not meet dep"):
            self.reviewed()

    def test_wrong_abi(self) -> None:
        self.dep.unlink()
        make_wheel(self.wh, "dep", tag="cp312-cp312-win_amd64")
        with self.assertRaisesRegex(ValueError, "target tags"):
            self.reviewed()

    def test_python_unsupported(self) -> None:
        self.dep.unlink()
        make_wheel(self.wh, "dep", python=">=3.15")
        with self.assertRaisesRegex(ValueError, "Python version not supported"):
            self.reviewed()

    def test_corrupt_record_fails_even_with_closed_lock(self) -> None:
        self.dep.unlink()
        make_wheel(self.wh, "dep", broken=True)
        with self.assertRaisesRegex(ValueError, "RECORD digest/size differs"):
            self.reviewed()

    def test_changed_lock(self) -> None:
        self.reviewed()
        self.lock.write_bytes(self.lock.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "does not match exact lock"):
            self.run_review()

    def test_active_extras_not_silently_ignored(self) -> None:
        self.requirements.write_text("demo[all]==1.0\n")
        with self.assertRaisesRegex(ValueError, "extras need separate review"):
            self.reviewed()


if __name__ == "__main__":
    unittest.main()
