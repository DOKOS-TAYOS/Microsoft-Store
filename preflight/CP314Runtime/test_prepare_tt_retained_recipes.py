"""Portable checks of retained input reuse; never download or build."""
import hashlib
from pathlib import Path
import tempfile
import unittest

from prepare_tt_retained_recipes import acquire_with_reuse, derive_reuse_runner


def row(name, data):
    return {"filename":name, "bytes":len(data), "sha256":hashlib.sha256(data).hexdigest(),
            "groups":["test"]}


class TestReuse(unittest.TestCase):
    def test_only_missing_downloaded(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); cache=root/"cache";cache.mkdir()
            (cache/"a.whl").write_bytes(b"a")
            rows=[row("a.whl",b"a"),row("b.whl",b"b")]
            def download(missing,dest):
                self.assertEqual(missing,[rows[1]])
                dest.mkdir();(dest/"b.whl").write_bytes(b"b")
                return missing
            records,reused=acquire_with_reuse(rows,root/"out",[cache],download)
            self.assertEqual(records,rows);self.assertEqual(reused,["a.whl"])
            self.assertEqual((root/"out"/"a.whl").read_bytes(),b"a")
            self.assertEqual((cache/"a.whl").read_bytes(),b"a")

    def test_mismatch_and_symlink_fails_before_download(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);cache=root/"cache";cache.mkdir()
            (cache/"a.whl").write_bytes(b"x")
            def download(*_):
                self.fail("must not download")
            with self.assertRaises(ValueError):
                acquire_with_reuse([row("a.whl",b"a")],root/"out",[cache],download)
            self.assertFalse((root/"out").exists())

    def test_wrong_download_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"out";rows=[row("a.whl",b"a")]
            def download(missing,dest):
                dest.mkdir();(dest/"a.whl").write_bytes(b"x")
                return missing
            with self.assertRaises(ValueError):
                acquire_with_reuse(rows,out,[],download)

    def test_reject_arbitrary_runner(self):
        with self.assertRaises(ValueError):
            derive_reuse_runner(b"arbitrary code")


if __name__=="__main__":
    unittest.main()
