import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from prepare_recipient_assets_step87 import git
from resume_shared_recipient_step89 import inspect_tree, recover_snapshot, verify_previous


class SharedRecoveryTests(unittest.TestCase):
    def test_local_tree_detects_missing_blob_without_fetch(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            git(root,"init","-q")
            (root/"a.c").write_bytes(b"int x;\n")
            git(root,"add","a.c")
            git(root,"-c","user.name=Test","-c","user.email=test@example.invalid",
                "commit","-qm","fixture")
            commit = git(root,"rev-parse","HEAD").decode().strip()
            tree = git(root,"rev-parse","HEAD^{tree}").decode().strip()
            blob = git(root,"rev-parse","HEAD:a.c").decode().strip()
            spec = {"commit":commit,"root_tree":tree,"subtree":None}
            self.assertEqual(inspect_tree(root,spec)["missing"],[])
            (root/".git"/"objects"/blob[:2]/blob[2:]).unlink()
            self.assertEqual(inspect_tree(root,spec)["missing"],[
                {"oid":blob,"paths":["a.c"]}])
            with self.assertRaises(ValueError):
                inspect_tree(root,{**spec,"root_tree":"0"*40})

    def test_unreviewed_remote_rejected_before_creation(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d)/"new.git"
            spec = {"source_url":"https://example.invalid/repo","commit":"a"*40}
            with self.assertRaises(ValueError):
                recover_snapshot(target,spec)
            self.assertFalse(target.exists())

    def test_previous_asset_hashes_are_preserved(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            data = b"fixture"
            digest = hashlib.sha256(data).hexdigest()
            (root/"asset.zip").write_bytes(data)
            row = {"file":"asset.zip","bytes":len(data),"sha256":digest}
            i = {"status":{"shared":{"status":"STOP"},"one":"PASS"},
                 "assets":{"one":row}}
            b = json.dumps(i).encode()
            (root/"private-asset-index.json").write_bytes(b)
            with patch("resume_shared_recipient_step89.OLD_INDEX_SHA",hashlib.sha256(b).hexdigest()), \
                    patch("resume_shared_recipient_step89.OLD_ASSETS",{"one":("asset.zip",len(data),digest)}):
                self.assertEqual(verify_previous(root),i)
                (root/"asset.zip").write_bytes(b"tamper!")
                with self.assertRaises(ValueError):
                    verify_previous(root)


if __name__ == "__main__":
    unittest.main()
