"""Portable projection tests; never require private binary inputs."""
from __future__ import annotations

import copy
import unittest

from derive_tne import inventory_digest, row, sha
from prepare_tne_step81 import encode
from prepare_tt_step85 import SND, project


def fixture():
    blas = "_internal/numpy.libs/ilp64.dll"
    base = {
        "TransTools.exe": row("TransTools.exe", b"approved"),
        SND: row(SND, b"production"),
        blas: row(blas, b"old"),
    }
    for i in range(47):
        p = f"_internal/matplotlib/mpl-data/fonts/afm/{i}.afm"
        base[p] = row(p, b"legacy")
    historical = {"licenses/original.txt": row("licenses/original.txt", b"notice")}
    old = base | historical
    additions = {f"licenses/added/{i}.txt": row(f"licenses/added/{i}.txt", b"text")
                 for i in range(26)}
    after = row(blas, b"new")
    native = {p: r for p, r in base.items() if "/afm/" not in p}
    native[blas] = after
    expected = native | historical | additions
    def stats(r):
        return {"sha256": sha(encode(r)), "canonical_digest": inventory_digest(r),
                "files": len(r), "bytes": sum(x["bytes"] for x in r.values())}
    plan = {
        "schema": "tt-step85-assembly-v1",
        "historical_inventory": stats(old) | {"notice_count": 1},
        "candidate_inventory": stats(base),
        "replace": {"before": base[blas], "after": after},
        "remove_legacy_afms": [r for p, r in base.items() if "/afm/" in p],
        "notice_additions": [{"row": r, "hub_path": p} for p, r in additions.items()],
        "production_libsndfile_sha256": base[SND]["sha256"],
        "diagnostic_libsndfile_sha256": sha(b"diagnostic"),
        "result": stats(expected) | {"inventory_sha256": sha(encode(expected)),
                                     "native_count": len(native),
                                     "native_digest": inventory_digest(native)},
    }
    del plan["result"]["sha256"]
    return old, base, expected, plan


class ProjectionTests(unittest.TestCase):
    def test_exact_delta(self):
        old, base, expected, plan = fixture()
        self.assertEqual(project(encode(old), encode(base), plan)[-1], expected)

    def test_changed_input(self):
        old, base, _, plan = fixture()
        base["TransTools.exe"] = row("TransTools.exe", b"changed")
        with self.assertRaises(ValueError):
            project(encode(old), encode(base), plan)

    def test_reject_marker_in_production(self):
        old, base, _, plan = fixture()
        plan["production_libsndfile_sha256"] = plan["diagnostic_libsndfile_sha256"]
        with self.assertRaises(ValueError):
            project(encode(old), encode(base), plan)

    def test_reject_notice_collision(self):
        old, base, _, plan = fixture()
        plan["notice_additions"][0]["row"]["path"] = "licenses/original.txt"
        with self.assertRaises(ValueError):
            project(encode(old), encode(base), plan)

    def test_reject_extra_removal(self):
        old, base, _, plan = fixture()
        plan["remove_legacy_afms"][0] = base["TransTools.exe"]
        with self.assertRaises(ValueError):
            project(encode(old), encode(base), plan)

    def test_reject_wrong_projection(self):
        old, base, _, plan = fixture()
        plan = copy.deepcopy(plan)
        plan["result"]["inventory_sha256"] = "0"*64
        with self.assertRaises(ValueError):
            project(encode(old), encode(base), plan)


if __name__ == "__main__":
    unittest.main()
