"""Portable controls; no Windows DLL is loaded and no native build is run."""
import copy
import ctypes as C
import io
import tarfile
from pathlib import Path
import tempfile
import unittest
from typing import Any, Callable
from unittest.mock import patch

import retained_ilp64 as m


class Function:
    def __init__(self, func: Callable[..., Any]) -> None:
        self.func = func

    def __call__(self, *args: Any) -> Any:
        return self.func(*args)


class Library:
    def __init__(self, width: int = 64, overwrite_guard: bool = False) -> None:
        def gemm(*args: Any) -> None:
            args[-2][:] = [19, 43, 22, 50]

        def gesv(n: Any, nrhs: Any, a: Any, lda: Any, pivot: Any, rhs: Any, ldb: Any, info: Any) -> None:
            rhs[:2] = [2, 3]
            if width == 64:
                pivot[0], pivot[1] = 2, 2
                info[0] = 0
            else:
                p32 = C.cast(pivot, C.POINTER(C.c_int32))
                i32 = C.cast(info, C.POINTER(C.c_int32))
                p32[0], p32[1] = 2, 2
                i32[0] = 0
            if overwrite_guard:
                pivot[2] = 0

        self.scipy_cblas_dgemm64_ = Function(gemm)
        self.scipy_dgesv_64_ = Function(gesv)


class ILP64Tests(unittest.TestCase):
    def test_exact_build_recipe(self) -> None:
        raw = m.raw_build_script()
        derived = m.derive_build_script(raw)
        self.assertEqual(m.sha(derived), "d4149675a882b560f263522218972de9354d56cf60b72a381c1ec3aaac99848a")
        self.assertIn(b"INTERFACE64=1 SYMBOLSUFFIX=64_ LIBNAMESUFFIX=64_", derived)
        self.assertIn(b"-fdefault-integer-8", derived)
        self.assertIn(b"test -s libscipy_openblas64_.dll", derived)
        with self.assertRaises(ValueError):
            m.derive_build_script(raw + b"\n")

    def test_pinned_evidence(self) -> None:
        raw = m.EVIDENCE.read_bytes()
        e = m.pinned_evidence(raw)
        self.assertEqual(e["baseline"]["exports"]["named_count"], 10064)
        self.assertEqual(len(e["r168"]["app_and_probe_common"]["required_names_and_original_ordinals"]), 57)
        with self.assertRaises(ValueError):
            m.pinned_evidence(raw + b"\n")

    def test_wrapper_gitlink_and_members(self) -> None:
        records = [f"100644 blob {'a'*40}\tfile{i}".encode() for i in range(49)]
        raw = b"\0".join([*records, b"160000 commit " + b"b"*40 + b"\tOpenBLAS"]) + b"\0"
        with patch.object(m.lp_prepare, "git", return_value=raw):
            self.assertEqual(len(m.wrapper_manifest(Path("."), "b"*40)), 49)
            with self.assertRaises(ValueError):
                m.wrapper_manifest(Path("."), "c"*40)
        with patch.object(m.lp_prepare, "git", return_value=raw.replace(b"file1\0", b"file0\0")):
            with self.assertRaises(ValueError):
                m.wrapper_manifest(Path("."), "b"*40)

    def test_abi_rejects_names_ordinals_forwarders_and_new_import(self) -> None:
        names = {f"x{i}": {"ordinal": i, "forwarder": None} for i in range(1, 10065)}
        old = {"sha256": m.DLL_SHA, "named_exports": names, "unnamed_export_ordinals": [],
               "normal_imports": [{"dll": "kernel32.dll"}], "delay_imports": []}
        required = [{"name": f"x{i}", **names[f"x{i}"]} for i in range(1, 58)]
        self.assertTrue(m.abi_matches(old, copy.deepcopy(old), required))
        for mutate in (
            lambda x: x["named_exports"].pop("x1"),
            lambda x: x["named_exports"]["x2"].update(ordinal=1),
            lambda x: x["named_exports"]["x2"].update(forwarder="other.fn"),
            lambda x: x["normal_imports"].append({"dll": "unknown.dll"}),
            lambda x: x["delay_imports"].append({"dll": "kernel32.dll"}),
            lambda x: x["unnamed_export_ordinals"].append(10065),
        ):
            candidate = copy.deepcopy(old)
            mutate(candidate)
            self.assertFalse(m.abi_matches(old, candidate, required))
        self.assertFalse(m.abi_matches(old, copy.deepcopy(old), required[:-1]))

    def test_full_width_native_outputs(self) -> None:
        self.assertEqual(m.numerical(Library())["pivot"], [2, 2])
        with self.assertRaisesRegex(ValueError, "64-bit write"):
            m.numerical(Library(32))
        with self.assertRaisesRegex(ValueError, "guard mismatch"):
            m.numerical(Library(overwrite_guard=True))

    def test_raw_material_retention(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            members = {"test": ("test", "a" * 40)}
            expected = b"a"*40 + b"\ttest\n"
            with patch.object(m.lp_prepare, "materialize_tree", return_value=m.sha(expected)):
                self.assertEqual(m.retain_tree(root, members, root / "work", root / "raw"), m.sha(expected))
            self.assertEqual((root / "work/members.tsv").read_bytes(), expected)
            with patch.object(m.lp_prepare, "materialize_tree", return_value="bad"):
                with self.assertRaises(ValueError):
                    m.retain_tree(root, members, root / "work2", root / "raw2")

    def test_exact_retained_tar_materialization(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            archive = root / "source.tar"
            values = [("a/file", b"one"), ("b", b"two")]
            members = {name: (name, m.lp_prepare.blob(data)) for name, data in values}
            manifest = b"".join(f"{oid}\t{name}\n".encode() for name, oid in sorted(members.values()))
            with tarfile.open(archive, "w:") as tar:
                for name, data in values:
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    tar.addfile(info, io.BytesIO(data))
            pin = (archive.stat().st_size, m.file_sha(archive), m.sha(manifest))
            m.check_archive(archive, pin)
            with patch.object(m.lp_prepare, "materialize_tree", side_effect=AssertionError("Git blob retrieval")):
                self.assertEqual(m.retain_archive(archive, members, root / "work", root / "raw", pin), pin[2])
            self.assertEqual((root / "raw/a/file").read_bytes(), b"one")
            self.assertEqual((root / "work/members.tsv").read_bytes(), manifest)
            with self.assertRaisesRegex(ValueError, "reviewed bytes"):
                m.check_archive(archive, (pin[0], "0" * 64, pin[2]))
            with self.assertRaisesRegex(ValueError, "Git roster"):
                m.retain_archive(archive, members, root / "work2", root / "raw2", (*pin[:2], "0" * 64))
            self.assertFalse((root / "raw2").exists())

    def test_retained_tar_rejects_unexpected_members(self) -> None:
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            data = b"expected"
            oid = m.lp_prepare.blob(data)
            members = {"a": ("a", oid)}
            roster = m.sha(f"{oid}\ta\n".encode())
            for i, (name, content, link, extra) in enumerate((
                ("../a", data, False, False),
                ("a", data, True, False),
                ("a", b"wrong", False, False),
                ("a", data, False, True),
            )):
                archive = root / f"bad{i}.tar"
                with tarfile.open(archive, "w:") as tar:
                    info = tarfile.TarInfo(name)
                    if link:
                        info.type = tarfile.SYMTYPE
                        info.linkname = "../outside"
                        tar.addfile(info)
                    else:
                        info.size = len(content)
                        tar.addfile(info, io.BytesIO(content))
                    if extra:
                        tar.addfile(tarfile.TarInfo("extra"), io.BytesIO(b""))
                pin = (archive.stat().st_size, m.file_sha(archive), roster)
                with self.assertRaises(ValueError):
                    m.retain_archive(archive, members, root / f"work{i}", root / f"raw{i}", pin)
            self.assertFalse((root / "a").exists())
            self.assertFalse((root / "outside").exists())


if __name__ == "__main__":
    unittest.main()
