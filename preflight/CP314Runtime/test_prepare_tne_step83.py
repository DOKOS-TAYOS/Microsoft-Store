"""Portable notice-only projection checks; no private payload needed."""
from __future__ import annotations

import copy
from pathlib import Path
import tempfile
import unittest

from derive_tne import inventory_digest, row, sha
from pack_tne import reviewed_inventory
from prepare_tne_step81 import encode
from prepare_tne_step83 import NAMES, project


def fixture():
    base = {"app.exe": row("app.exe", b"unchanged")}
    base["licenses/original.txt"] = row("licenses/original.txt", b"old")
    new = {p: row(p, p.encode()) for p in NAMES}
    expected = base | new
    native = {"app.exe": base["app.exe"]}
    plan = {
        "schema": "tne-step83-notice-addition-v1",
        "base_inventory_sha256": sha(encode(base)),
        "base_canonical_digest": inventory_digest(base),
        "add_notice_rows": list(new.values()),
        "result": {
            "inventory_sha256": sha(encode(expected)),
            "canonical_digest": inventory_digest(expected),
            "files": len(expected),
            "bytes": sum(r["bytes"] for r in expected.values()),
            "native_count": len(native),
            "native_digest": inventory_digest(native),
        },
    }
    return base, expected, plan


class NoticeProjectionTests(unittest.TestCase):
    def test_exact_projection_and_pack_gate(self):
        base, expected, plan = fixture()
        self.assertEqual(project(encode(base), plan), expected)
        with tempfile.TemporaryDirectory() as work:
            p = Path(work) / "inventory.json"
            p.write_bytes(encode(expected))
            self.assertEqual(
                reviewed_inventory(
                    p, plan["result"]["inventory_sha256"], {}, selected_delta=plan
                ),
                expected,
            )

    def test_modified_input_rejected(self):
        base, _, plan = fixture()
        base["app.exe"] = row("app.exe", b"modified")
        with self.assertRaises(ValueError):
            project(encode(base), plan)

    def test_wrong_name_rejected(self):
        base, _, plan = fixture()
        plan["add_notice_rows"][0]["path"] = "unreviewed.txt"
        with self.assertRaises(ValueError):
            project(encode(base), plan)

    def test_duplicate_notice_rejected(self):
        base, _, plan = fixture()
        plan["add_notice_rows"][1] = copy.deepcopy(plan["add_notice_rows"][0])
        with self.assertRaises(ValueError):
            project(encode(base), plan)

    def test_wrong_final_digest_rejected(self):
        base, _, plan = fixture()
        plan["result"]["native_digest"] = "0" * 64
        with self.assertRaises(ValueError):
            project(encode(base), plan)


if __name__ == "__main__":
    unittest.main()
