"""Portable fail-closed checks for the exact isolated source adaptation."""
from pathlib import Path
import unittest
from unittest.mock import patch

from apply_source_patch import (
    ADDITION, BEFORE, PATCH_NAME, PATCH_SHA, blob, exact_patch, newline_form,
    replace_guard, sha,
)


class SourcePatchTests(unittest.TestCase):
    def test_patch_tracked_identity(self):
        data = Path(__file__).with_name(PATCH_NAME).read_bytes()
        self.assertEqual(sha(newline_form(data)[0]), PATCH_SHA)

    def test_only_one_guard(self):
        self.assertEqual(replace_guard(b"prefix\n" + BEFORE + b"suffix\n"),
                         b"prefix\n" + ADDITION + BEFORE + b"suffix\n")
        for source in (b"missing\n", BEFORE + BEFORE):
            with self.assertRaises(RuntimeError):
                replace_guard(source)

    def test_preserve_line_endings(self):
        self.assertEqual(newline_form(b"a\nb\n"), (b"a\nb\n", "LF"))
        self.assertEqual(newline_form(b"a\r\nb\r\n"), (b"a\nb\n", "CRLF"))
        for data in (b"a\r\nb\n", b"a\rb\n", b"a"):
            with self.assertRaises(RuntimeError):
                newline_form(data)

    def test_reject_unreviewed_original(self):
        data = Path(__file__).with_name(PATCH_NAME).read_bytes()
        with self.assertRaisesRegex(RuntimeError, "original MAT4"):
            exact_patch(BEFORE, data)

    def test_reject_unreviewed_patch(self):
        with patch("apply_source_patch.SOURCE_SHA", sha(BEFORE)), \
             patch("apply_source_patch.SOURCE_BLOB", blob(BEFORE)):
            with self.assertRaisesRegex(RuntimeError, "tracked MAT4 patch"):
                exact_patch(BEFORE, b"unreviewed\n")

    def test_reject_mismatched_diff_even_if_pinned(self):
        wrong = b"not an actual unified diff\n"
        with patch("apply_source_patch.SOURCE_SHA", sha(BEFORE)), \
             patch("apply_source_patch.SOURCE_BLOB", blob(BEFORE)), \
             patch("apply_source_patch.PATCH_SHA", sha(wrong)):
            with self.assertRaisesRegex(RuntimeError, "exact source transformation"):
                exact_patch(BEFORE, wrong)
