import unittest

import review_matplotlib_data as review


class StockDataProvenanceTests(unittest.TestCase):
    member = review.DATA + "sample_data/Stocks.csv"
    comment = b"# Data source: https://finance.yahoo.com"

    def test_exact_source_comment_preserves_byte_identity(self) -> None:
        for ending in (b"\n", b"\r\n", b""):
            with self.subTest(ending=ending):
                line = self.comment + ending
                raw = line + b"Date,Price\n" if ending else line
                row = review.classify(self.member, raw)
                self.assertEqual(row["category"], "sample-asset")
                self.assertEqual(
                    row["reference_ids"], ["wheel-license", "sample-readme"]
                )
                self.assertEqual(
                    row["provenance_comment_lead"],
                    {
                        "label": "Yahoo Finance data source (not a grant)",
                        "line_numbers": [1],
                        **review.identity(line),
                    },
                )

    def test_rejects_nonmatching_or_missing_source_comment(self) -> None:
        for raw in (
            b"",
            b"Date,Price\n" + self.comment,
            b"# Data source: https://example.invalid/?ref=https://finance.yahoo.com\n",
            self.comment + b".example.invalid\n",
            self.comment + b"@example.invalid\n",
            self.comment + b" extra text\n",
            b"# Not a data source: https://finance.yahoo.com\n",
        ):
            with (
                self.subTest(raw=raw),
                self.assertRaisesRegex(ValueError, "Stock data source comment missing"),
            ):
                review.classify(self.member, raw)


if __name__ == "__main__":
    unittest.main()
