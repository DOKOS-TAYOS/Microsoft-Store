"""Exercise source-only projection gates with no Windows build or real payload."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from derive_tne import row, inventory_digest
import prepare_tt_updated_candidate as helper


class UpdatedCandidateTest(unittest.TestCase):
    def setUp(self):
        self.old = {name: row(name, b"old") for name in (helper.APP, helper.BASE_ZIP, *helper.LOCALES, "native.dll")}
        self.native = dict(self.old)
        self.native["native.dll"] = row("native.dll", b"replaced")
        self.new = dict(self.old)
        for name in (helper.APP, *helper.LOCALES):
            self.new[name] = row(name, b"updated")

    def project(self, new):
        # Pad the old manifest to the pinned count, then mock only its fixture
        # identity and the independent font/native baseline verification.
        old = {**self.old, **{f"fixture/{i}": row(f"fixture/{i}", b"") for i in range(1625)}}
        new = {**old, **new}
        with (
            patch.object(helper, "RAW_DIGEST", inventory_digest(old)),
            patch.object(helper, "project", return_value=({}, dict(self.native))),
            patch.object(helper, "LOCALES", {n: self.new[n]["sha256"] for n in helper.LOCALES}),
        ):
            return helper.selected(old, new, self.native)

    def test_only_app_replaced(self):
        result, delta = self.project(self.new)
        self.assertEqual(set(delta), {helper.APP, *helper.LOCALES})
        self.assertEqual(result["native.dll"], self.native["native.dll"])
        self.assertEqual(result[helper.APP], self.new[helper.APP])

    def test_unexpected_native_difference_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unreviewed raw changes"):
            self.project({**self.new, "native.dll": row("native.dll", b"unexpected")})

    def test_wrong_locale_rejected(self):
        name = next(iter(helper.LOCALES))
        with self.assertRaisesRegex(ValueError, "Locale differs"):
            self.project({**self.new, name: row(name, b"wrong")})

    def test_new_path_rejected(self):
        with self.assertRaisesRegex(ValueError, "Raw path roster changed"):
            self.project({**self.new, "extra.dll": row("extra.dll", b"extra")})

    def test_cannot_overwrite_native_derivation(self):
        self.native[helper.APP] = row(helper.APP, b"different")
        with self.assertRaisesRegex(ValueError, "overwrite"):
            self.project(self.new)


class ExactEolTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.lf = {name: b'{\n  "fixture": true\n}\n' for name in helper.JSON_PINS}
        self.crlf = {name: data.replace(b"\n", b"\r\n") for name, data in self.lf.items()}
        self.old = {name: row(name, data) for name, data in self.lf.items()}
        self.pins = {
            name: (len(data), row(name, data)["sha256"], len(self.crlf[name]),
                   row(name, self.crlf[name])["sha256"])
            for name, data in self.lf.items()
        }

    def run_reconciliation(self, data: dict[str, bytes], old: dict | None = None) -> tuple:
        for name, content in data.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        before = {name: row(name, content) for name, content in data.items()}
        with patch.object(helper, "JSON_PINS", self.pins):
            result = helper.reconcile_eol(self.old if old is None else old, before, self.root)
        self.assertEqual(before, {name: row(name, (self.root / name).read_bytes()) for name in data})
        return result

    def test_exact_crlf_is_canonicalized_without_editing_raw(self) -> None:
        canonical, corrected = self.run_reconciliation(self.crlf)
        self.assertEqual(canonical, self.old)
        self.assertEqual(corrected, self.lf)

    def test_lf_left_unchanged(self) -> None:
        canonical, corrected = self.run_reconciliation(self.lf)
        self.assertEqual(canonical, self.old)
        self.assertEqual(corrected, {})

    def test_substantive_and_mixed_changes_rejected(self) -> None:
        for bad in (b'{\n  "fixture": false\n}\n', b'{\r\n  "fixture": true\n}\r\n'):
            with self.subTest(bad=bad), self.assertRaisesRegex(ValueError, "Unreviewed source JSON"):
                self.run_reconciliation({**self.crlf, helper.CONTACTS: bad})

    def test_changed_original_contacts_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Original contacts"):
            self.run_reconciliation(self.crlf, {**self.old, helper.CONTACTS: row(helper.CONTACTS, b"wrong")})

    def test_unknown_file_not_normalized(self) -> None:
        name = "unreviewed.txt"
        canonical, corrected = self.run_reconciliation({**self.crlf, name: b"data\r\n"})
        self.assertEqual(canonical[name], row(name, b"data\r\n"))
        self.assertNotIn(name, corrected)

    def test_bytes_changed_after_scan_rejected(self) -> None:
        self.run_reconciliation(self.crlf)
        (self.root / helper.CONTACTS).write_bytes(b"changed")
        before = {name: row(name, content) for name, content in self.crlf.items()}
        with patch.object(helper, "JSON_PINS", self.pins), self.assertRaisesRegex(ValueError, "after scan"):
            helper.reconcile_eol(self.old, before, self.root)


if __name__ == "__main__":
    unittest.main()
