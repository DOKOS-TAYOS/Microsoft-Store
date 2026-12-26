"""Portable projection guard tests. No real binary or build."""
import copy
import unittest

from derive_tne import inventory_digest
from stage_tt_retained_native import BEFORE, BASE_FILE_SHA, BASE_DIGEST, SCHEMA, project


class TestReplacementPlan(unittest.TestCase):
    def setup_plan(self):
        base={r["path"]:r for r in BEFORE.values()}
        base["TransTools.exe"]={"path":"TransTools.exe","bytes":123,"sha256":"9"*64}
        selected={}
        expected=dict(base)
        for n,b in BEFORE.items():
            after={**b,"sha256":"a"*64,"bytes":321}
            selected[n]={"before":dict(b),"after":after,"native_review_sha256":"b"*64,
                         "material_manifest_sha256":"c"*64}
            expected[b["path"]]=after
        plan={"schema":SCHEMA,"baseline_inventory_file_sha256":BASE_FILE_SHA,
              "baseline_inventory_sha256":BASE_DIGEST,"replacement_inputs":selected,
              "expected_native_inventory_sha256":inventory_digest(expected)}
        return base,plan,expected

    def test_exact_three_preserves_entry(self):
        base,plan,expected=self.setup_plan()
        self.assertEqual(project(base,plan),expected)
        self.assertEqual(project(base,plan)["TransTools.exe"],base["TransTools.exe"])

    def test_wrong_path_preimage_report_digest_and_projection(self):
        base,plan,_=self.setup_plan()
        for key,value in (("after",{"path":"TransTools.exe","bytes":321,"sha256":"a"*64}),
                          ("before",{"path":"wrong","bytes":1,"sha256":"b"*64}),
                          ("native_review_sha256","bad")):
            wrong=copy.deepcopy(plan);wrong["replacement_inputs"]["sndfile"][key]=value
            with self.assertRaises(ValueError):project(base,wrong)
        wrong=copy.deepcopy(plan);wrong["expected_native_inventory_sha256"]="0"*64
        with self.assertRaises(ValueError):project(base,wrong)

    def test_missing_component_rejected(self):
        base,plan,_=self.setup_plan();del plan["replacement_inputs"]["lp64"]
        with self.assertRaises(ValueError):project(base,plan)


if __name__=="__main__":
    unittest.main()
