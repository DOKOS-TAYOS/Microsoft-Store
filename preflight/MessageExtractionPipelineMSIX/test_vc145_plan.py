"""Portable scope tests and synthetic native checks, without real candidate bytes."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

import vc145_plan as plan


def fixture_pe(*, bound: bool = False, signed: bool = False) -> bytes:
    """Non-executable fixture with two import descriptors and one alias field."""
    data = bytearray(1536)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 60, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", data, 0x84, 0x8664, 1, 0, 0, 0, 240, 2)
    opt = 0x98
    struct.pack_into("<H", data, opt, 0x20B)
    struct.pack_into("<QII", data, opt + 24, 0x140000000, 0x1000, 0x200)
    struct.pack_into("<II", data, opt + 56, 0x2000, 0x200)
    struct.pack_into("<H", data, opt + 68, 3)
    struct.pack_into("<I", data, opt + 108, 16)
    struct.pack_into("<II", data, opt + 112 + 8, 0x1000, 60)
    if signed:
        struct.pack_into("<II", data, opt + 112 + 4 * 8, 0x580, 16)
    section = opt + 240
    struct.pack_into("<8sIIIIIIHHI", data, section, b".rdata", 0x400, 0x1000,
                     0x400, 0x200, 0, 0, 0, 0, 0x40000040)
    struct.pack_into("<IIIII", data, 0x200, 0x1100, int(bound), 0, 0x1080, 0x1140)
    struct.pack_into("<IIIII", data, 0x214, 0x1120, 0, 0, 0x10c0, 0x1160)
    data[0x280:0x280 + len(plan.ALIAS)] = plan.ALIAS.encode()
    data[0x2c0:0x2cd] = b"KERNEL32.dll\0"
    for pos, rva in ((0x300, 0x1180), (0x340, 0x1180), (0x320, 0x11a0), (0x360, 0x11a0)):
        struct.pack_into("<QQ", data, pos, rva, 0)
    data[0x380:0x38a] = b"\0\0Example\0"
    data[0x3a0:0x3b0] = b"\0\0GetLastError\0\0"
    return bytes(data)


class ScopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.removed = [f"_internal/api-ms-win-test-{i}.dll" for i in range(43)] + ["_internal/ucrtbase.dll"]
        surviving = [f"_internal/survivor-{i}.txt" for i in range(693)]
        self.raw = {path: "a" * 64 for path in self.removed + surviving}
        self.derived = {path: {"sha256": sha} for path, sha in self.raw.items() if path not in self.removed}

    def test_exact_projection(self) -> None:
        self.derived["licenses/notice.txt"] = {"sha256": "b" * 64}
        removed, added = plan.projection(self.raw, self.derived)
        self.assertEqual(removed, sorted(self.removed))
        self.assertEqual(added, ["licenses/notice.txt"])

    def test_wrong_removed_or_changed_survivor(self) -> None:
        path = "_internal/survivor-1.txt"
        self.derived[path] = {"sha256": "b" * 64}
        with self.assertRaises(ValueError):
            plan.projection(self.raw, self.derived)
        self.derived.pop(path)
        with self.assertRaises(ValueError):
            plan.projection(self.raw, self.derived)

    def test_added_native_and_case_alias(self) -> None:
        for path in ("licenses/added.pyd", "_internal/API-MS-WIN-TEST-1.DLL"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    plan.projection(self.raw, {**self.derived, path: {"sha256": "b" * 64}})

    def test_exact_edit_and_extra_byte(self) -> None:
        old = plan.ALIAS.encode()
        before = b"xyz" + old + b"\0abc"
        after = b"xyz" + b"msvcp140.dll".ljust(len(old), b"\0") + b"\0abc"
        plan.checked_edit(before, after, 3, old)
        for bad in (after[:-1] + b"X", after + b"\0", before):
            with self.assertRaises(ValueError):
                plan.checked_edit(before, bad, 3, old)

    def test_markers_in_decompressed_bytes(self) -> None:
        data = plan.ALIAS.upper().encode("utf-16le") + b"rapidfuzz.libs"
        self.assertEqual(plan.markers(data, (plan.ALIAS, "rapidfuzz.libs", "other")),
                         [plan.ALIAS, "rapidfuzz.libs"])

    def test_archive_review_checks_decoded_members_and_excludes_wheel_record(self) -> None:
        class FakePYZ:
            toc = {f"module{i}": None for i in range(1172)} | {"rapidfuzz": None}

            def extract(self, name: str, *, raw: bool) -> bytes | None:
                if not raw:
                    raise AssertionError("Never unmarshal bundled module code")
                return (plan.ALIAS + " rapidfuzz.libs").encode() if name == "rapidfuzz" else None

        class FakeArchive:
            toc = {f"entry{i}": None for i in range(12)} | {"PYZ.pyz": None}

            def __init__(self, _name: str) -> None:
                pass

            def extract(self, _name: str) -> bytes:
                return b""

            def open_embedded_archive(self, _name: str) -> FakePYZ:
                return FakePYZ()

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "_internal").mkdir()
            with zipfile.ZipFile(root / "_internal/base_library.zip", "w", zipfile.ZIP_DEFLATED) as base:
                base.writestr("a.pyc", plan.ALIAS)
            wheel = root / "example.whl"
            with zipfile.ZipFile(wheel, "w", zipfile.ZIP_DEFLATED) as source:
                source.writestr("rapidfuzz/__init__.py", "os.add_dll_directory('rapidfuzz.libs')")
                source.writestr("rapidfuzz-4.0.1.dist-info/RECORD", plan.ALIAS)
            with patch.dict(sys.modules, {"PyInstaller.archive.readers": SimpleNamespace(CArchiveReader=FakeArchive)}):
                result = plan.scan_archives(root, wheel)
            self.assertEqual(result["runtime_alias_hits"], ["PYZ:rapidfuzz", "base_library.zip:a.pyc"])
            self.assertEqual(result["wheel_non_native_alias_hits"], [])
            self.assertEqual({row["location"] for row in result["rapidfuzz_loader_markers"]},
                             {"PYZ:rapidfuzz", "wheel:rapidfuzz/__init__.py"})


@unittest.skipUnless(importlib.util.find_spec("pefile"), "requires reviewed pefile")
class NativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        sys.path.insert(0, str(plan.HUB / "scripts"))

    @classmethod
    def tearDownClass(cls) -> None:
        sys.path.pop(0)

    def test_shared_rewrite_and_full_import_comparison(self) -> None:
        from inspect_vclibs import canonical
        from probe_win32_runtime import rewrite_imports

        before = fixture_pe()
        info = plan.pe_details(before)
        self.assertEqual(len(info["imports"]), 2)
        self.assertEqual(len(info["spans"]), 1)
        counts, required = plan.crt_requirements(info, canonical)
        self.assertEqual(dict(counts), {plan.ALIAS: 1})
        self.assertEqual(required, {"msvcp140.dll": {"Example"}})
        after = rewrite_imports(before, {plan.ALIAS: "msvcp140.dll"})
        plan.checked_edit(before, after, *info["spans"][0])
        self.assertEqual(plan.pe_details(after)["imports"], [
            ("msvcp140.dll" if dll == plan.ALIAS else dll, delay, symbols)
            for dll, delay, symbols in info["imports"]
        ])

    def test_refuse_signed_and_bound(self) -> None:
        from probe_win32_runtime import rewrite_imports

        for raw in (fixture_pe(signed=True), fixture_pe(bound=True)):
            with self.assertRaises(ValueError):
                rewrite_imports(raw, {plan.ALIAS: "msvcp140.dll"})

    def test_reject_ordinal_delay_and_unknown_crt(self) -> None:
        from inspect_vclibs import canonical

        for entry in ((plan.ALIAS, False, ((None, 42, None),)),
                      (plan.ALIAS, True, (("Example", None, 0),)),
                      ("concrt140.dll", False, (("Example", None, 0),))):
            with self.assertRaises(ValueError):
                plan.crt_requirements({"imports": [entry]}, canonical)


if __name__ == "__main__":
    unittest.main()
