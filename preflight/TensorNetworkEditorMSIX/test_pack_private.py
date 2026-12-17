"""Verify the ZIP entry naming used by the Microsoft MSIX SDK."""

import hashlib
import tempfile
import unittest
import zipfile
from pathlib import Path
from typing import Any

from pack_private import inspect_unsigned_msix


class MsixEntryNameTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.package = Path(temporary.name) / "fixture.zip"
        self.manifest = b"manifest"
        self.metadata = [
            ("AppxBlockMap.xml", b"block map"),
            ("[Content_Types].xml", b"content types"),
        ]

    def inspect(
        self, files: dict[str, bytes], members: list[tuple[str, bytes]]
    ) -> dict[str, Any]:
        files = {"AppxManifest.xml": self.manifest, **files}
        expected = {
            path: {
                "path": path,
                "bytes": len(data),
                "sha256": hashlib.sha256(data).hexdigest(),
            }
            for path, data in files.items()
        }
        with zipfile.ZipFile(self.package, "w") as archive:
            for name, body in [
                ("AppxManifest.xml", self.manifest),
                *self.metadata,
                *members,
            ]:
                archive.writestr(name, body)
        return inspect_unsigned_msix(self.package, expected)

    def test_spaces_literal_percent_and_utf8_have_distinct_logical_names(self) -> None:
        result = self.inspect(
            {
                "sample files/Lorem ipsum.txt": b"space",
                "sample files/Lorem%20ipsum.txt": b"literal",
                "sample files/50%+.txt": b"percent",
                "sample files/café.txt": b"unicode",
            },
            [
                ("sample%20files/", b""),
                ("sample%20files/Lorem%20ipsum.txt", b"space"),
                ("sample%20files/Lorem%2520ipsum.txt", b"literal"),
                ("sample%20files/50%25%2B.txt", b"percent"),
                ("sample%20files/caf%C3%A9.txt", b"unicode"),
            ],
        )
        self.assertEqual(result["payload_files"], 5)

    def test_rejects_alternate_spellings_for_a_reviewed_path(self) -> None:
        for alias in ("Lorem ipsum.txt", "%4Corem%20ipsum.txt", "Lorem%2520ipsum.txt"):
            with (
                self.subTest(alias=alias),
                self.assertRaisesRegex(ValueError, "Unexpected package entry"),
            ):
                self.inspect(
                    {"Lorem ipsum.txt": b"text"},
                    [("Lorem%20ipsum.txt", b"text"), (alias, b"text")],
                )

    def test_rejects_casefold_collision_in_encoded_names(self) -> None:
        with self.assertRaisesRegex(
            ValueError, "Duplicate or conflicting package entry"
        ):
            self.inspect(
                {"Lorem ipsum.txt": b"a", "lorem ipsum.txt": b"b"},
                [("Lorem%20ipsum.txt", b"a"), ("lorem%20ipsum.txt", b"b")],
            )

    def test_rejects_unsafe_paths_and_unexpected_metadata(self) -> None:
        for name in (
            "safe%2Fname.txt",
            "safe%5Cname.txt",
            "safe%00name.txt",
            "safe/%2E%2E/name.txt",
            "safe/../name.txt",
            "/safe/name.txt",
            "C%3A/safe/name.txt",
            "safe/name.txt%3Astream",
            "safe//name.txt",
            "safe/%GGname.txt",
            "[Content%5FTypes].xml",
            "AppxSignature.p7x",
            "safe/direct_url.json",
        ):
            with (
                self.subTest(name=name),
                self.assertRaisesRegex(ValueError, "Unexpected package entry"),
            ):
                self.inspect({"safe/name.txt": b"text"}, [(name, b"text")])

    def test_rejects_an_allowed_directory_with_payload(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unexpected package directory"):
            self.inspect({"a b/file.txt": b"text"}, [("a%20b/", b"unexpected")])

    def test_rejects_same_length_tampering_in_encoded_entry(self) -> None:
        with self.assertRaisesRegex(ValueError, "Packaged content differs"):
            self.inspect({"Lorem ipsum.txt": b"text"}, [("Lorem%20ipsum.txt", b"test")])
