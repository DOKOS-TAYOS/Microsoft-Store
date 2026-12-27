"""Portable tests for the narrowly scoped PDF-only projection."""

from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

from derive_tne import row
import prepare_tt_pdf_candidate as gate


class ProjectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.old = {name: row(name, b"old") for name in (gate.APP, gate.BASE_ZIP, "native.dll")}
        self.new = {**self.old, gate.APP: row(gate.APP, b"new")}
        self.base = {**self.old, "native.dll": row("native.dll", b"reviewed native")}

    def test_only_changed_application_bytes_projected(self) -> None:
        result, delta = gate.select(self.old, self.new, self.base)
        self.assertEqual(delta, [gate.APP])
        self.assertEqual(result["native.dll"], self.base["native.dll"])
        self.assertEqual(result[gate.APP], self.new[gate.APP])

    def test_base_zip_repack_permitted_subject_to_later_content_check(self) -> None:
        new = {**self.new, gate.BASE_ZIP: row(gate.BASE_ZIP, b"new zip")}
        result, delta = gate.select(self.old, new, self.base)
        self.assertEqual(set(delta), {gate.APP, gate.BASE_ZIP})
        self.assertEqual(result[gate.BASE_ZIP], new[gate.BASE_ZIP])

    def test_native_change_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unexpected PDF-only raw delta"):
            gate.select(self.old, {**self.new, "native.dll": row("native.dll", b"bad")}, self.base)

    def test_roster_change_and_no_change_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Raw path roster"):
            gate.select(self.old, {**self.new, "extra.dll": row("extra.dll", b"bad")}, self.base)
        with self.assertRaisesRegex(ValueError, "Unexpected PDF-only raw delta"):
            gate.select(self.old, self.old, self.base)

    def test_different_baseline_entry_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "overwrite"):
            gate.select(self.old, self.new, {**self.base, gate.APP: row(gate.APP, b"other")})


class FakeArchive:
    def __init__(self, module: bytes, other: bytes, outer: bytes = b"boot") -> None:
        self.options = []
        self.toc = {"PYZ.pyz": (0, 0, 0, 0, "z"), "entry": (0, 0, 0, 0, "s")}
        self.inner = types.SimpleNamespace(
            toc={gate.EXPECTED_MODULE: (0, 0, 0), "unrelated": (0, 0, 0)},
            extract=lambda name, raw: {gate.EXPECTED_MODULE: module, "unrelated": other}[name],
        )
        self.outer = outer

    def extract(self, name: str) -> bytes:
        return self.outer

    def open_embedded_archive(self, name: str) -> types.SimpleNamespace:
        return self.inner


class ArchiveTests(unittest.TestCase):
    def compare(self, new: FakeArchive) -> list[str]:
        old = FakeArchive(b"old", b"same")
        shim = types.ModuleType("PyInstaller.archive.readers")
        shim.CArchiveReader = lambda path: old if path == "old" else new
        with patch.dict(sys.modules, {"PyInstaller.archive.readers": shim}), patch.object(
            gate, "archive_names", return_value=(set(), set())
        ):
            return gate.compare_archives(Path("old"), Path("new"))

    def test_only_exporter_changes(self) -> None:
        self.assertEqual(self.compare(FakeArchive(b"new", b"same")), [gate.EXPECTED_MODULE])

    def test_unrelated_or_missing_exporter_change_rejected(self) -> None:
        for new in (FakeArchive(b"new", b"different"), FakeArchive(b"old", b"same")):
            with self.assertRaisesRegex(ValueError, "Unexpected PYZ content delta"):
                self.compare(new)

    def test_outer_script_change_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unexpected CArchive content change"):
            self.compare(FakeArchive(b"new", b"same", b"changed"))


if __name__ == "__main__":
    unittest.main()
