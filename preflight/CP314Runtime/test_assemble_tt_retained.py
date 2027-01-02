"""Portable retained-assembly gates, never build, stage or pack."""
from pathlib import Path
import tempfile
import unittest

from derive_tne import row
from stage_tt_retained_native import BEFORE
from assemble_tt_retained import (
    SCHEMA, PRIOR_SHA, EXTRA_SHA, BASE_LICENSE, selected_additions, merge_rows,
    replacement_notice, read_selected,
)


class TestFinalAssembly(unittest.TestCase):
    def plan(self):
        return {"schema":SCHEMA,"native_replacement_plan_sha256":"a"*64,
                "prior_notice_report_sha256":PRIOR_SHA,"supplemental_notice_report_sha256":EXTRA_SHA,
                "expected_native_inventory_sha256":"b"*64,"expected_assembled_inventory_sha256":"c"*64,
                "replacement_notice_rows":[row(f"licenses/native-replacements/{key}/LICENSE",b"license")
                                           for key in BEFORE]}

    def test_require_exact_three_notice_scopes(self):
        plan=self.plan()
        self.assertEqual(len(selected_additions(plan,"a"*64)),3)
        plan["replacement_notice_rows"].pop()
        with self.assertRaises(ValueError):selected_additions(plan,"a"*64)
        plan=self.plan()
        plan["replacement_notice_rows"][0]["path"]="licenses/elsewhere/LICENSE"
        with self.assertRaises(ValueError):selected_additions(plan,"a"*64)

    def test_reports_and_native_plan_pins(self):
        for key in ("native_replacement_plan_sha256","prior_notice_report_sha256","supplemental_notice_report_sha256"):
            plan=self.plan();plan[key]="0"*64
            with self.assertRaises(ValueError):selected_additions(plan,"a"*64)

    def test_merge_rejects_case_collision(self):
        a={"licenses/A":row("licenses/A",b"a")}
        b={"licenses/a":row("licenses/a",b"b")}
        with self.assertRaises(ValueError):merge_rows(a,b)
        self.assertEqual(len(merge_rows(a,{"licenses/B":row("licenses/B",b"b")})),2)

    def test_selected_notice_bytes_and_extra_path(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);p=root/"licenses/A";p.parent.mkdir();p.write_bytes(b"a")
            rows={"licenses/A":row("licenses/A",b"a")}
            self.assertEqual(read_selected(root,rows),{"licenses/A":b"a"})
            p.write_bytes(b"b")
            with self.assertRaises(ValueError):read_selected(root,rows)

    def test_generated_replacement_provenance(self):
        plan={"replacement_inputs":{key:{"before":b,"after":{**b,"sha256":"d"*64}}
                                    for key,b in BEFORE.items()}}
        notice=replacement_notice(plan).decode()
        self.assertEqual(notice.count("Original SHA-256:"),3)
        self.assertEqual(notice.count("Replacement SHA-256:"),3)
        self.assertIn("remain separate release requirements",notice)
        self.assertEqual(BASE_LICENSE["bytes"],35407)


if __name__=="__main__":
    unittest.main()
