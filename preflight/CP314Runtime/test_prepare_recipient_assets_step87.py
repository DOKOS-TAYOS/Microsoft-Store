import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
import zipfile

from prepare_recipient_assets_step87 import (
    check_text, git_archive_exact, load_plan, sha, write_zip, git,
)


class RecipientAssetsTests(unittest.TestCase):
    def test_pinned_plan(self):
        hub = Path(__file__).resolve().parents[2]
        plan = load_plan(hub)
        self.assertEqual(len(plan["apps"]["tne"]["notice_rows"]), 102)
        self.assertEqual(len(plan["apps"]["transtools"]["notice_rows"]), 248)
        self.assertEqual(len(plan["shared"]["git_archives"]), 5)
        self.assertEqual(len(plan["transtools"]["recipe_texts"]), 18)

    def test_zip_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "asset.zip"
            data = b"license\n"
            result = write_zip(p, [({"name":"LICENSE.txt","sha256":sha(data),"bytes":len(data)},data)])
            with zipfile.ZipFile(p) as z:
                self.assertEqual(z.read("LICENSE.txt"), data)
            self.assertEqual(result["members"][0]["sha256"], sha(data))

    def test_zip_rejects_bad_hash(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                write_zip(Path(d)/"asset.zip",[
                    ({"name":"LICENSE.txt","sha256":"0"*64}, b"wrong")
                ])

    def test_private_marker(self):
        check_text(b"source directory: relative/path", "example")
        for marker in (b"C:\\Users\\aleja\\hidden", b"-----BEGIN PRIVATE KEY-----"):
            with self.assertRaises(ValueError):
                check_text(marker, "fixture")

    def test_pinned_git_archive(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d)
            root = base/"source"
            root.mkdir()
            subprocess.run(["git","init","-q",str(root)],check=True)
            (root/"src").mkdir()
            (root/"src"/"a.c").write_bytes(b"int x;\n")
            (root/"LICENSE").write_bytes(b"license\n")
            git(root,"add",".")
            git(root,"-c","user.name=Test","-c","user.email=test@example.invalid",
                "commit","-qm","fixture")
            commit = git(root,"rev-parse","HEAD").decode().strip()
            tree = git(root,"rev-parse","HEAD^{tree}").decode().strip()
            spec = {"name":"src.tar","input_repo":"source","commit":commit,
                    "root_tree":tree,"subtree":"src","source_url":"https://example.invalid"}
            out = base/"src.tar"
            result = git_archive_exact(base,spec,out)
            with tarfile.open(out) as tar:
                self.assertEqual(tar.getnames(), ["a.c"])
                self.assertEqual(tar.extractfile("a.c").read(), b"int x;\n")
            self.assertEqual(result["files"],1)
            with self.assertRaises(ValueError):
                git_archive_exact(base,{**spec,"root_tree":"0"*40},base/"wrong.tar")


if __name__ == "__main__":
    unittest.main()
