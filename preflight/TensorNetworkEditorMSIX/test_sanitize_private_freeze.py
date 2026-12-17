"""Synthetic private-freeze metadata fixtures; no real user path or package."""
from __future__ import annotations

import base64
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pack_private import pack
from prepare_msix import EXECUTABLE, REVIEWED, read_reviewed_inventory, stage, verify_tree
from sanitize_private_freeze import (
    DIST_INFO, ORIGIN, ORIGIN_ROW, RECORD, checked_local_origin, derive, remove_origin_record,
)


ORIGIN_DATA = b'{"dir_info": {}, "url": "file:///C:/synthetic-builder/source"}'


def record_bytes(origin: bytes = ORIGIN_DATA, newline: bytes = b"\r\n") -> bytes:
    digest = base64.urlsafe_b64encode(hashlib.sha256(origin).digest()).rstrip(b"=")
    return newline.join([
        b"tensor_network_editor/__init__.py,sha256=fixture,7",
        ORIGIN_ROW.encode() + b",sha256=" + digest + b"," + str(len(origin)).encode(),
        f"{DIST_INFO}/RECORD,,".encode(),
        b'"../../../share/synthetic,data",sha256=fixture,1',
        b"",
    ])


def rows_for(contents: dict[str, bytes]) -> dict[str, dict]:
    return {
        name: {"path": name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        for name, data in contents.items()
    }


def write_fixture(root: Path, contents: dict[str, bytes]) -> tuple[Path, Path, str]:
    frozen = root / "frozen"
    frozen.mkdir()
    for name, data in contents.items():
        path = frozen / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    inv = root / "original-inventory.json"
    inv.write_bytes(json.dumps(list(rows_for(contents).values()), sort_keys=True).encode())
    return frozen, inv, hashlib.sha256(inv.read_bytes()).hexdigest()


def read_tree(root: Path) -> dict[str, bytes]:
    return {path.relative_to(root).as_posix(): path.read_bytes()
            for path in root.rglob("*") if path.is_file()}


class OriginTests(unittest.TestCase):
    def test_exact_local_directory_origin(self) -> None:
        checked_local_origin(ORIGIN_DATA)
        checked_local_origin(b'{"url":"file:///D:/a%20b/source","dir_info":{"editable":false}}')

    def test_unexpected_origin_rejected_without_values(self) -> None:
        for data in (
            b"{}",
            b'{"dir_info":{},"url":"https://synthetic.invalid/secret"}',
            b'{"dir_info":{},"url":"file://server/synthetic"}',
            b'{"dir_info":{},"url":"file:///relative-path"}',
            b'{"dir_info":{},"url":"file:///C:/a?secret"}',
            b'{"dir_info":{},"url":"file:///C:/a#secret"}',
            b'{"dir_info":{},"url":"file://user:secret@localhost/C:/a"}',
            b'{"dir_info":{"editable":true},"url":"file:///C:/a"}',
            b'{"dir_info":{},"url":"file:///C:/a","url":"file:///C:/b"}',
            b'{"dir_info":{},"url":"file:///C:/a%00"}',
        ):
            with self.subTest(case=data):
                with self.assertRaisesRegex(ValueError, "Unexpected installation origin"):
                    checked_local_origin(data)

    def test_record_surgery_preserves_other_bytes(self) -> None:
        for newline in (b"\r\n", b"\n"):
            raw = record_bytes(newline=newline)
            cleaned, count = remove_origin_record(raw, ORIGIN_DATA)
            expected = newline.join([raw.split(newline)[i] for i in (0, 2, 3, 4)])
            self.assertEqual(cleaned, expected)
            self.assertEqual(count, 3)

    def test_record_refuses_ambiguous_or_mismatched_metadata(self) -> None:
        raw = record_bytes()
        line = raw.split(b"\r\n")[1] + b"\r\n"
        for changed in (
            raw.replace(line, b""),
            raw + line,
            raw.replace(line, line.upper()),
            raw.replace(line, ORIGIN_ROW.encode() + b",,\r\n"),
            record_bytes(b"different origin"),
            raw.replace(b"../../../share/synthetic,data", b"multiline\nvalue"),
            raw.replace(f"{DIST_INFO}/RECORD,,".encode(), f"{DIST_INFO}/RECORD,hash,1".encode()),
        ):
            with self.subTest(data=changed):
                with self.assertRaises(ValueError):
                    remove_origin_record(changed, ORIGIN_DATA)


class DerivationTests(unittest.TestCase):
    def fixture(self) -> dict[str, bytes]:
        return {
            EXECUTABLE: b"synthetic executable not runnable",
            "licenses/synthetic.txt": b"synthetic license",
            "_internal/example.dll": b"synthetic DLL not runnable",
            ORIGIN: ORIGIN_DATA,
            RECORD: record_bytes(),
        }

    def test_exact_derivation_and_original_preservation(self) -> None:
        contents = self.fixture()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            frozen, inv, digest = write_fixture(root, contents)
            original_inventory = inv.read_bytes()
            pins = {name: hashlib.sha256(contents[name]).hexdigest()
                    for name in contents if name not in {ORIGIN, RECORD}}
            # Synthetic tests exercise the real parser and copy checks without real binaries.
            with patch.dict(REVIEWED, pins, clear=True):
                result = derive(frozen, inv, digest, root / "derived-private")
                work = root / "derived-private"
                expected = {name: data for name, data in contents.items() if name != ORIGIN}
                expected[RECORD], _ = remove_origin_record(contents[RECORD], contents[ORIGIN])
                actual = read_tree(work / "frozen")
                self.assertEqual(actual, expected)
                self.assertEqual(read_tree(frozen), contents)
                self.assertEqual(inv.read_bytes(), original_inventory)
                new = read_reviewed_inventory(
                    work / "derived-inventory.json", result["derived_inventory_sha256"]
                )
                verify_tree(work / "frozen", new)
                self.assertEqual(new, rows_for(expected))
                self.assertEqual(result["unchanged_files"], 3)
                self.assertEqual(result["original_files"], 5)
                self.assertEqual(result["derived_files"], 4)
                self.assertFalse(result["pack_digest_selected"])
                self.assertFalse(result["msix_created"])
                self.assertFalse(result["distribution_approved"])
                self.assertEqual(result["actual_startup"], "pending")
                report = (work / "sanitization.json").read_bytes()
                self.assertEqual(json.loads(report), result)
                self.assertNotIn(b"synthetic-builder", report)
                self.assertFalse((work / "frozen" / ORIGIN).exists())
                with self.assertRaises(ValueError):
                    derive(frozen, inv, digest, work)
                self.assertEqual(read_tree(work / "frozen"), expected)

    def test_pack_and_stage_reject_original_metadata(self) -> None:
        contents = self.fixture()
        identity = Path(__file__).with_name("store_identity.json")
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            frozen, inv, digest = write_fixture(root, contents)
            with patch.dict(REVIEWED, {}, clear=True):
                with self.assertRaisesRegex(ValueError, "Installer origin metadata"):
                    stage(frozen, inv, digest, identity, root / "stage", confirmed_identity=True)
                with self.assertRaisesRegex(ValueError, "Installer origin metadata"):
                    pack(
                        frozen, inv, digest, identity, root / "pack", root / "MakeAppx.exe",
                        root / "package.json", confirmed_identity=True,
                    )
                self.assertFalse((root / "stage").exists())
                self.assertFalse((root / "pack").exists())
                self.assertEqual(read_tree(frozen), contents)

    def test_rejects_bad_inputs_before_output(self) -> None:
        for case in ("digest", "changed", "extra-origin", "wrong-row", "editable", "nested"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                contents = self.fixture()
                if case == "extra-origin":
                    contents["_internal/Other.dist-info/DIRECT_URL.JSON"] = ORIGIN_DATA
                if case == "wrong-row":
                    contents[RECORD] = record_bytes(b"not original")
                if case == "editable":
                    contents[ORIGIN] = b'{"dir_info":{"editable":true},"url":"file:///C:/a"}'
                    contents[RECORD] = record_bytes(contents[ORIGIN])
                frozen, inv, digest = write_fixture(root, contents)
                if case == "changed":
                    (frozen / EXECUTABLE).write_bytes(b"changed")
                if case == "digest":
                    digest = "0"*64
                work = frozen / "nested" if case == "nested" else root / "derived-private"
                before = read_tree(frozen)
                with patch.dict(REVIEWED, {}, clear=True):
                    with self.assertRaises(ValueError):
                        derive(frozen, inv, digest, work)
                self.assertFalse(work.exists())
                self.assertEqual(read_tree(frozen), before)


if __name__ == "__main__":
    unittest.main()
