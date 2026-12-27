"""Exercise source-only projection gates with no Windows build or real payload."""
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


if __name__ == "__main__":
    unittest.main()
