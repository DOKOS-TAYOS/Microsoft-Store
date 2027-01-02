"""Portable checks of exact source notice extraction; no assembly or pack."""
import unittest
from prepare_tt_assembly_notices import first_comment


class HeaderNoticeTests(unittest.TestCase):
    def test_exact_bytes_and_line_endings(self) -> None:
        for newline in (b"\n", b"\r\n"):
            with self.subTest(newline=newline):
                notice = b"/*" + newline + b"License text" + newline + b"*/" + newline
                self.assertEqual(first_comment(notice + b"#include <x>"), notice)

    def test_reject_incomplete_or_nonleading_notice(self) -> None:
        for malformed in (b"text /* license */\n", b"/* license", b"/* license */code"):
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                first_comment(malformed)


if __name__ == "__main__":
    unittest.main()
