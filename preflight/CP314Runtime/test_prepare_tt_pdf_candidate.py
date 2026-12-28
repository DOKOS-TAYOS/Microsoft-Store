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


class OmittedLogoTests(unittest.TestCase):
    def setUp(self) -> None:
        self.logo = b"synthetic logo"
        self.logo_row = row(gate.LOGO, self.logo)
        self.old = {gate.APP: row(gate.APP, b"old"), gate.LOGO: self.logo_row}
        self.new = {gate.APP: row(gate.APP, b"new")}
        self.base = dict(self.old)

    def reconcile(self, old: dict, new: dict, base: dict, logo: bytes) -> dict:
        with patch.object(gate, "LOGO_ROW", self.logo_row):
            return gate.reconcile_omitted_logo(old, new, base, logo)

    def test_exact_omission_keeps_baseline_logo_without_mutating_raw(self) -> None:
        reconciled = self.reconcile(self.old, self.new, self.base, self.logo)
        result, delta = gate.select(self.old, reconciled, self.base)
        self.assertEqual(delta, [gate.APP])
        self.assertEqual(result[gate.LOGO], self.logo_row)
        self.assertNotIn(gate.LOGO, self.new)

    def test_other_roster_changes_rejected(self) -> None:
        for new in ({}, {**self.new, "extra.dll": row("extra.dll", b"extra")},
                    {**self.new, gate.LOGO: self.logo_row}):
            with self.assertRaisesRegex(ValueError, "raw path roster"):
                self.reconcile(self.old, new, self.base, self.logo)

    def test_each_logo_identity_required(self) -> None:
        changed = row(gate.LOGO, b"different")
        for old, base, logo in (({**self.old, gate.LOGO: changed}, self.base, self.logo),
                                (self.old, {**self.base, gate.LOGO: changed}, self.logo),
                                (self.old, self.base, b"different"),
                                (self.old, {gate.APP: self.old[gate.APP]}, self.logo)):
            with self.assertRaisesRegex(ValueError, "Logo does not match"):
                self.reconcile(old, self.new, base, logo)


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
