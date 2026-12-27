"""Portable tests for the final source-only TT package projection."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from derive_tne import inventory_digest, row
import pack_tt_updated as helper


class UpdatedPackTest(unittest.TestCase):
    def setUp(self):
        files = [helper.APP, *helper.LOCALES, "_internal/base_library.zip"]
        files.extend(f"fixture/{i}" for i in range(1525))
        self.kept = {name: row(name, b"old") for name in files}
        self.removed = {f"_internal/reportlab/fonts/{i}": row(f"_internal/reportlab/fonts/{i}", b"font")
                        for i in range(48)}
        self.base = {**self.kept, **self.removed}
        self.updated = dict(self.kept)
        for n in (helper.APP, *helper.LOCALES):
            self.updated[n] = row(n, b"updated")
        self.notices = {f"licenses/{i}": row(f"licenses/{i}", b"x") for i in range(193)}
        self.notices["licenses/last"] = row("licenses/last", b"x" * (1280965 - 193))
        self.old = {**self.base, **self.notices}
        self.notice = (Path(helper.__file__).resolve().parents[2] / helper.NOTICE).read_bytes()

    def project(self, updated):
        with (patch.object(helper, "OLD_DIGEST", inventory_digest(self.old)),
              patch.object(helper, "fonts_projection", return_value=(self.removed, dict(self.kept))),
              patch.object(helper, "LOCALES", {n: self.updated[n]["sha256"] for n in helper.LOCALES})):
            return helper.project(self.base, self.old, updated, self.notice)

    def test_exact_notice_retention(self):
        result, notices, delta = self.project(self.updated)
        self.assertEqual(len(result), 1724)
        self.assertEqual(len(result) + len(helper.ASSETS), 1731)
        self.assertEqual(notices, self.notices)
        self.assertEqual(set(delta), {helper.APP, *helper.LOCALES})
        self.assertTrue(all(result[name] == value for name, value in self.notices.items()))
        self.assertFalse(set(self.removed) & set(result))
        self.assertIn(helper.NOTICE, result)

    def test_reject_unexpected_binary(self):
        bad = {**self.updated, "fixture/0": row("fixture/0", b"wrong")}
        with self.assertRaisesRegex(ValueError, "Unreviewed source delta"):
            self.project(bad)

    def test_receipt_requires_source_and_full_gates(self):
        _, _, delta = self.project(self.updated)
        inv_sha = "1" * 64
        report = {"scope": "Private test copy only", "source_commit": helper.SOURCE,
                  "source_tree": helper.SOURCE_TREE, "candidate_inventory_sha256": inv_sha,
                  "candidate_digest": inventory_digest(self.updated), "new_exe_sha256": self.updated[helper.APP]["sha256"],
                  "retained_native_files": 1529, "changed_raw_paths": delta, "optional_reportlab_fonts_removed": 48,
                  "exe_imports_equal": True, "archive_names_equal": True, "base_zip_members_equal": True,
                  "redistribution_approved": False}
        helper.confirm_candidate(report, self.updated, inv_sha, delta)
        with self.assertRaisesRegex(ValueError, "receipt differs"):
            helper.confirm_candidate({**report, "archive_names_equal": False}, self.updated, inv_sha, delta)

    def test_copy_only_selected_members(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            package = root / "old.zip"
            with ZipFile(package, "w") as archive:
                archive.writestr("licenses/a%20b", b"notice")
                archive.writestr("unrelated.exe", b"not selected")
            selected = {"licenses/a b": row("licenses/a b", b"notice")}
            out = root / "stage"
            out.mkdir()
            helper.copy_old_members(package, selected, out, lambda name: name.replace(" ", "%20"))
            self.assertEqual((out / "licenses/a b").read_bytes(), b"notice")
            self.assertFalse((out / "unrelated.exe").exists())
            with self.assertRaisesRegex(ValueError, "member differs"):
                helper.copy_old_members(package, {"licenses/a b": row("licenses/a b", b"WRONG!")},
                                        root / "bad", lambda name: name.replace(" ", "%20"))


if __name__ == "__main__":
    unittest.main()
