"""Synthetic staging fixtures only. No real candidate or production build."""
from __future__ import annotations

import hashlib
import os
import tempfile
import time
from pathlib import Path
import unittest
from unittest.mock import patch

import final_file_ledger as ledger
from final_file_ledger import ledger_digest,verify_tree
from test_final_file_ledger import file_observation
from package_postflight import staged_ledger
import test_review_candidate as fixture_module
import stage_private as s


class CopyIdentityTests(unittest.TestCase):
    def test_copy_rewritten_file(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary) / "source.exe"
            destination = Path(temporary) / "destination.exe"
            source.write_bytes(b"before")
            time.sleep(0.1)
            source.write_bytes(b"after")
            reviewed = {"bytes": 5, "sha256": hashlib.sha256(b"after").hexdigest()}
            s.copy_reviewed_file(source, destination, reviewed)
            self.assertEqual(destination.read_bytes(), b"after")

    def test_windows_copy_accepts_discrepant_views_but_not_changed_handle(self) -> None:
        before = file_observation(st_mode=0o100777)
        opened = file_observation(st_mode=0o100666, st_ctime_ns=200)
        for changed in (False, True):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as temporary:
                source = Path(temporary) / "source"
                destination = Path(temporary) / "destination"
                source.write_bytes(b"after")
                reviewed = {"bytes": 5, "sha256": hashlib.sha256(b"after").hexdigest()}
                last = file_observation(st_mode=0o100666, st_ctime_ns=201) if changed else opened
                with patch.object(ledger, "WINDOWS", True), \
                        patch.object(s, "safe_stat", return_value=before), \
                        patch.object(ledger, "safe_stat", return_value=before), \
                        patch.object(ledger.os, "fstat", side_effect=[opened, opened, last]):
                    if changed:
                        with self.assertRaisesRegex(ValueError, "changed after copying"):
                            s.copy_reviewed_file(source, destination, reviewed)
                    else:
                        s.copy_reviewed_file(source, destination, reviewed)
                        self.assertEqual(destination.read_bytes(), b"after")


class StageTests(unittest.TestCase):
    def setUp(self):
        self.fixture=fixture_module.ReviewTests(methodName="test_exact_coordinated_fixture")
        self.addCleanup(self.fixture.doCleanups)
        self.fixture.setUp()
        f=self.fixture;e=f.evidence();p=f.plan(e)
        stage=staged_ledger(f.freeze_raw,f.freeze_sha,e["manifest_contract"],ledger_digest(e["manifest_contract"]))
        self.out=f.root/"staged"
        self.kwargs=dict(plan_raw=p,trusted_plan_sha256=ledger_digest(p),evidence=e,frozen=f.frozen,
                         assets=f.assets,private_sources=f.private,stage=self.out,staged_raw=stage,
                         trusted_staged_sha256=ledger_digest(stage))

    def run_stage(self,**changes):
        return s.stage_reviewed_inputs(**dict(self.kwargs,**changes))

    def test_exact_fresh_stage(self):
        result=self.run_stage();self.assertTrue(result["stage_created"])
        self.assertFalse(result["package_created"]);self.assertFalse(result["distribution_authorized"])
        verify_tree(self.out,self.kwargs["staged_raw"],self.kwargs["trusted_staged_sha256"])
        self.assertTrue((self.out/"AppxManifest.xml").is_file())
        with self.assertRaises(ValueError):self.run_stage()

    def test_independent_stage_pin_and_exact_raw(self):
        for change in ({"trusted_staged_sha256":"0"*64},{"staged_raw":self.kwargs["staged_raw"]+b"\n"}):
            with self.subTest(change=list(change)):
                with self.assertRaises(ValueError):self.run_stage(**change)
                self.assertFalse(self.out.exists())

    def test_stage_overlap_existing_or_parent_traversal(self):
        f=self.fixture
        for dest in (f.frozen/"stage",f.private/"stage",f.assets/"stage",f.root/f"../{f.root.name}/stage",f.frozen):
            with self.subTest(dest=dest.name):
                with self.assertRaises(ValueError):self.run_stage(stage=dest)
        self.out.mkdir()
        with self.assertRaises(ValueError):self.run_stage()

    def test_refuse_symlink_ancestor_if_supported(self):
        f=self.fixture;target=f.root/"target";target.mkdir();alias=f.root/"alias"
        try: alias.symlink_to(target,target_is_directory=True)
        except (OSError,NotImplementedError):self.skipTest("symlink creation unavailable")
        with self.assertRaises(ValueError):self.run_stage(stage=alias/"new")
        self.assertFalse((target/"new").exists())

    def test_gate_error_before_any_write(self):
        (self.fixture.frozen/"notices/sample/LICENSE.txt").write_bytes(b"changed")
        with self.assertRaises(ValueError):self.run_stage()
        self.assertFalse(self.out.exists())

    def test_new_unreviewed_asset_during_copy_invalidates_stage(self):
        original=s.copy_reviewed_file
        def mutate_after_copy(source,destination,row):
            original(source,destination,row)
            if Path(source).parent == self.fixture.assets:
                (self.fixture.assets/"unexpected.txt").write_bytes(b"not approved")
        with patch.object(s,"copy_reviewed_file",side_effect=mutate_after_copy):
            with self.assertRaisesRegex(ValueError,"Asset input tree changed"):
                self.run_stage()
        self.assertTrue(self.out.is_dir())

    def test_copy_failure_leaves_uncertified_stage_and_no_retry(self):
        with patch.object(s,"copy_reviewed_file",side_effect=ValueError("synthetic copy failure")):
            with self.assertRaisesRegex(ValueError,"synthetic copy failure"):self.run_stage()
        self.assertTrue(self.out.is_dir());self.assertFalse((self.out/"AppxManifest.xml").exists())
        with self.assertRaises(ValueError):self.run_stage()

if __name__=="__main__":unittest.main()
