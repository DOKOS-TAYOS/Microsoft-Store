"""Portable projection tests; never require private binary inputs."""
from __future__ import annotations

import copy
from pathlib import Path
from typing import Any
import tempfile
import unittest

from derive_tne import inventory_digest, row, sha
from prepare_tne_step81 import encode, project, inventory
from pack_tne import reviewed_inventory


def fixture() -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    name = "_internal/numpy.libs/ilp64.dll"
    historical = {name: row(name, b"old")}
    for i in range(47):
        p = f"_internal/matplotlib/mpl-data/fonts/afm/{i}.afm"
        historical[p] = row(p, b"metric")
    p = "_internal/matplotlib/mpl-data/fonts/pdfcorefonts/keep.afm"
    historical[p] = row(p, b"keep")
    additions = {f"licenses/old/{i}.txt": row(f"licenses/old/{i}.txt", b"notice")
                 for i in range(15)}
    reference = {**historical, **additions}
    new = {f"licenses/new/{i}.txt": row(f"licenses/new/{i}.txt", b"new")
           for i in range(3)}
    expected = {p: r for p, r in reference.items() if "/afm/" not in p}
    expected[name] = row(name, b"new")
    expected.update(new)
    native = {p: r for p, r in expected.items() if not p.startswith("licenses/")}
    def stats(r: dict[str, Any]) -> dict[str, Any]:
        return {"sha256": sha(encode(r)), "canonical_digest": inventory_digest(r), "files": len(r)}
    plan = {"step55_inventory": stats(historical), "step74_inventory": stats(reference),
            "supplemental_step74_notice_rows": list(additions.values()),
            "remove_legacy_afms": [r for p,r in historical.items() if "/afm/" in p],
            "replace": {"before": historical[name], "after": expected[name]},
            "add_notice_rows": list(new.values()),
            "result": {"inventory_sha256": sha(encode(expected)), "canonical_digest": inventory_digest(expected),
                       "files": len(expected), "bytes": sum(r["bytes"] for r in expected.values()),
                       "native_count": len(native), "native_digest": inventory_digest(native)}}
    return historical, reference, expected, plan


class ProjectionTests(unittest.TestCase):
    def test_exact_delta(self) -> None:
        old, ref, expected, plan = fixture()
        self.assertEqual(project(encode(old), encode(ref), plan), expected)

    def test_changed_baseline(self) -> None:
        old, ref, _, plan = fixture()
        old["_internal/numpy.libs/ilp64.dll"]["sha256"] = "0"*64
        with self.assertRaises(ValueError):
            project(encode(old), encode(ref), plan)

    def test_ref_extra(self) -> None:
        old, ref, _, plan = fixture()
        ref["unreviewed"] = row("unreviewed", b"file")
        with self.assertRaises(ValueError):
            project(encode(old), encode(ref), plan)

    def test_reject_pdfcore_removal(self) -> None:
        old, ref, _, plan = fixture()
        plan["remove_legacy_afms"][0] = ref["_internal/matplotlib/mpl-data/fonts/pdfcorefonts/keep.afm"]
        with self.assertRaises(ValueError):
            project(encode(old), encode(ref), plan)

    def test_collision(self) -> None:
        old, ref, _, plan = fixture()
        plan["add_notice_rows"][0] = row("LICENSES/OLD/0.TXT", b"new")
        with self.assertRaises(ValueError):
            project(encode(old), encode(ref), plan)

    def test_packer_scope_and_tamper(self) -> None:
        old, _, expected, plan = fixture()
        native = {"expected_native_only_inventory_sha256": inventory_digest(old),
                  "expected_native_only_count": len(old)}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "inventory.json"
            p.write_bytes(encode(old))
            self.assertEqual(reviewed_inventory(p, sha(p.read_bytes()), native), old)
            p.write_bytes(encode(expected))
            self.assertEqual(reviewed_inventory(p, sha(p.read_bytes()), native, selected_delta=plan), expected)
            with self.assertRaises(ValueError):
                reviewed_inventory(p, sha(p.read_bytes()), native)
            changed = copy.deepcopy(expected)
            changed["licenses/new/0.txt"]["sha256"] = "0"*64
            p.write_bytes(encode(changed))
            with self.assertRaises(ValueError):
                reviewed_inventory(p, sha(p.read_bytes()), native, selected_delta=plan)

    def test_inv_case_collision(self) -> None:
        with self.assertRaises(ValueError):
            inventory(encode({"a": row("a", b"x"), "A": row("A", b"x")}))


if __name__ == "__main__":
    unittest.main()
