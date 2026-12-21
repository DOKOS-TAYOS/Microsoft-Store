from __future__ import annotations

import copy
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path

from notice_bundle import (
    SCHEMA, canonical_components, canonical_manifest, encode_manifest,
    read_manifest, verify_notice_bundle, verify_notice_payload_rows,
)
from final_file_ledger import encode_ledger, ledger_digest

SHARED = b"synthetic notice bytes\r\n"
OTHER = b"unrelated synthetic notice bytes\n"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def notice(member, path, data=SHARED):
    return {
        "source_member": member, "path": path, "bytes": len(data),
        "sha256": digest(data),
    }


def component(name, notices):
    return {
        "component_id": name,
        "source": {"reference": "synthetic input:" + name, "sha256": digest(name.encode())},
        "disposition": "reviewed",
        "review_ref": "synthetic review fixture; does not determine legal rights",
        "notices": notices,
    }


def manifest():
    return {
        "schema": SCHEMA,
        "components": [
            component("beta@2.0", [notice("COPYING.txt", "beta/COPYING.txt")]),
            component("alpha@1.0", [
                notice("NOTICE", "alpha/NOTICE", OTHER),
                notice("LICENSE", "alpha/LICENSE"),
            ]),
        ],
    }


def roster(doc):
    return [{"component_id": row["component_id"], "source": copy.deepcopy(row["source"])}
            for row in doc["components"]]


def populate(root):
    for path, data in (
        ("alpha/LICENSE", SHARED), ("alpha/NOTICE", OTHER), ("beta/COPYING.txt", SHARED),
    ):
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes(data)


def verify(root, doc, expected=None):
    raw = encode_manifest(doc)
    return verify_notice_bundle(root, raw, digest(raw), roster(doc) if expected is None else expected)


class NoticeBundleTests(unittest.TestCase):
    def test_exact_bundle_and_distinct_attribution_of_equal_bytes(self):
        doc = manifest()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            populate(root)
            output = verify(root, doc)
            self.assertEqual(True, output["technical_bundle_match"])
            self.assertEqual("not_assessed", output["legal_clearance"])
            self.assertEqual(2, output["components"])
            self.assertEqual(3, output["notice_files"])
            self.assertEqual(2, output["distinct_content_identities"])
            canonical = canonical_manifest(doc)["components"]
            alpha, beta = canonical
            self.assertNotEqual(alpha["source"], beta["source"])
            self.assertEqual(alpha["notices"][0]["sha256"], beta["notices"][0]["sha256"])
            self.assertNotEqual(alpha["notices"][0]["path"], beta["notices"][0]["path"])

    def test_canonical_json_sort_and_digest(self):
        original = manifest()
        permuted = copy.deepcopy(original)
        permuted["components"].reverse()
        for row in permuted["components"]:
            row["notices"].reverse()
        raw = encode_manifest(original)
        self.assertEqual(raw, encode_manifest(permuted))
        self.assertEqual(canonical_manifest(original), read_manifest(raw, digest(raw)))
        self.assertTrue(raw.endswith(b"\n"))
        for bad in (raw.rstrip(), json.dumps(original).encode(), b"\xff", b"{}"):
            with self.subTest(bad=bad[:12]), self.assertRaises(ValueError):
                read_manifest(bad, digest(bad))
        for bad in ("0"*64, digest(raw).upper(), None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                read_manifest(raw, bad)

    def test_duplicate_json_keys(self):
        raw = encode_manifest(manifest())
        duplicate = raw.replace(b'"schema":', b'"schema":"tt-notice-bundle-v1","schema":', 1)
        self.assertNotEqual(raw, duplicate)
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            read_manifest(duplicate, digest(duplicate))
        duplicate = raw.replace(b'"component_id":"alpha@1.0"', b'"component_id":"beta@2.0","component_id":"alpha@1.0"', 1)
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            read_manifest(duplicate, digest(duplicate))

    def test_reviewed_requires_actual_source_and_notice(self):
        for change in ("source", "notices", "blank review", "bad disposition"):
            doc = manifest()
            row = doc["components"][0]
            if change == "source":
                row["source"] = None
                row["notices"] = []
            elif change == "notices":
                row["notices"] = []
            elif change == "blank review":
                row["review_ref"] = " "
            else:
                row["disposition"] = "approved"
            with self.subTest(change=change), self.assertRaises(ValueError):
                encode_manifest(doc)

    def test_unresolved_or_unsupported_are_recordable_but_block(self):
        for disposition in ("unresolved", "unsupported"):
            doc = manifest()
            row = doc["components"][0]
            row["disposition"] = disposition
            row["review_ref"] = "synthetic blocker reason"
            # Even present, exact matching files must not satisfy the gate.
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                populate(root)
                self.assertEqual(disposition, read_manifest(encode_manifest(doc), digest(encode_manifest(doc)))["components"][1]["disposition"])
                with self.subTest(disposition=disposition), self.assertRaisesRegex(ValueError, "Unresolved/unsupported"):
                    verify(root, doc)
                row["source"] = None
                row["notices"] = []
                with self.assertRaisesRegex(ValueError, "Unresolved/unsupported"):
                    verify(root, doc)

    def test_partial_source_attribution_not_invented(self):
        doc = manifest()
        row = doc["components"][0]
        row["disposition"] = "unresolved"
        row["source"] = None  # Can't assign bytes to unknown source
        with self.assertRaisesRegex(ValueError, "Notices require source attribution"):
            encode_manifest(doc)

    def test_independent_roster_rejects_missing_extra_and_modified_source(self):
        doc = manifest()
        expected = roster(doc)
        extra = {"component_id": "gamma", "source": None}
        changed = copy.deepcopy(expected)
        changed[0]["source"]["sha256"] = "e"*64
        also_changed = copy.deepcopy(expected)
        also_changed[0]["source"]["reference"] += " changed"
        for wrong in (expected[:1], expected + [extra], changed, also_changed):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                populate(root)
                with self.assertRaisesRegex(ValueError, "roster differs"):
                    verify(root, doc, wrong)
        self.assertEqual(canonical_components(expected), canonical_components(list(reversed(expected))))

    def test_manifest_review_digest_cannot_self_reapprove_change(self):
        doc = manifest()
        trusted = digest(encode_manifest(doc))
        changed = copy.deepcopy(doc)
        changed["components"][0]["review_ref"] = "replacement review"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            populate(root)
            with self.assertRaisesRegex(ValueError, "identity differs"):
                verify_notice_bundle(root, encode_manifest(changed), trusted, roster(doc))

    def test_strict_row_types_and_notice_ids(self):
        for change in (
            {"bytes": True}, {"bytes": 0}, {"bytes": -1}, {"bytes": "3"},
            {"sha256": "A"*64}, {"sha256": "a"*63}, {"extra": "no"},
            {"source_member": "../x"}, {"path": "a/../x"}, {"source_member": "NUL.txt"},
        ):
            doc = manifest()
            doc["components"][0]["notices"][0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                encode_manifest(doc)
        for bad in ("", "Alpha", "a\x00b", "../x", None):
            doc = manifest()
            doc["components"][0]["component_id"] = bad
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                encode_manifest(doc)

    def test_duplicate_component_and_source_member(self):
        doc = manifest()
        doc["components"].append(copy.deepcopy(doc["components"][0]))
        with self.assertRaisesRegex(ValueError, "Duplicate component"):
            encode_manifest(doc)
        doc = manifest()
        doc["components"][1]["notices"][0]["source_member"] = "license"
        with self.assertRaisesRegex(ValueError, "Duplicate or conflicting path"):
            encode_manifest(doc)

    def test_same_exact_source_member_cannot_disagree(self):
        doc=manifest()
        src={"reference":"same material", "sha256":"a"*64}
        a,b=doc["components"]
        a["source"]=src.copy()
        b["source"]=src.copy()
        a["notices"]=[notice("LICENSE","beta/LICENSE",SHARED)]
        b["notices"]=[notice("LICENSE","alpha/LICENSE",OTHER)]
        with self.assertRaisesRegex(ValueError,"Conflicting notice member identity"):
            encode_manifest(doc)
        b["notices"]=[notice("LICENSE","alpha/LICENSE",SHARED)]
        self.assertEqual(2,len(canonical_manifest(doc)["components"]))
        b["review_ref"]="TODO: choose reviewed reference"
        with self.assertRaisesRegex(ValueError,"placeholder"):
            encode_manifest(doc)

    def test_payload_projection_binds_exact_prefix_and_ledger_digest(self):
        doc=manifest()
        raw=encode_manifest(doc)
        rows=[{k:n[k] for k in ("bytes","sha256")} | {"path":"Notices/"+n["path"]}
              for c in doc["components"] for n in c["notices"]]
        rows.append({"path":"TransTools.exe","bytes":3,"sha256":digest(b"abc")})
        ledger=encode_ledger(rows)
        def check(value=ledger, prefix="Notices",sha=None):
            return verify_notice_payload_rows(raw,digest(raw),roster(doc),value,
                                               sha or ledger_digest(value),prefix)
        self.assertTrue(check()["notice_payload_rows_match"])
        for kwargs in ({"prefix":"notices"},{"sha":"0"*64},
                       {"value":encode_ledger(rows[1:])},
                       {"value":encode_ledger(rows+[{"path":"Notices/EXTRA","bytes":4,"sha256":digest(b"more")}])}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                check(**kwargs)

    def test_path_collision_and_traversal_manifest(self):
        for path in (
            "alpha/LICENSE", "ALPHA/license", "ALPHA/extra",
            "alpha", "alpha/LICENSE/extra", "/absolute", "C:/file", "x:ADS",
            "a\\b", "a/../b", "a//b", "a/CON.txt", "a./b",
        ):
            doc = manifest()
            doc["components"][0]["notices"][0]["path"] = path
            with self.subTest(path=path), self.assertRaises(ValueError):
                encode_manifest(doc)

    def test_closed_file_and_directory_tree(self):
        for change in ("extra", "deleted", "equal-length change", "renamed", "empty dir", "in-bundle manifest"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                populate(root)
                doc = manifest()
                if change == "extra":
                    (root / "unexpected.txt").write_bytes(SHARED)
                elif change == "deleted":
                    (root / "alpha/LICENSE").unlink()
                elif change == "equal-length change":
                    (root / "alpha/LICENSE").write_bytes(b"x"*len(SHARED))
                elif change == "renamed":
                    (root / "alpha/LICENSE").rename(root / "alpha/OTHER")
                elif change == "empty dir":
                    (root / "unexpected-empty").mkdir()
                else:
                    (root / "manifest.json").write_bytes(encode_manifest(doc))
                with self.assertRaises(ValueError):
                    verify(root, doc)

    def test_actual_casefold_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            populate(root)
            alternate = root / "ALPHA"
            if alternate.exists():
                self.skipTest("case-insensitive filesystem")
            alternate.mkdir()
            (alternate / "LICENSE").write_bytes(SHARED)
            with self.assertRaises(ValueError):
                verify(root, manifest())

    def test_actual_file_and_directory_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "bundle").mkdir()
            (root / "external").write_bytes(SHARED)
            bundle = root / "bundle"
            populate(bundle)
            target = bundle / "alpha/LICENSE"
            target.unlink()
            try:
                target.symlink_to(root / "external")
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable")
            with self.assertRaises(ValueError):
                verify(bundle, manifest())
            target.unlink()
            target.write_bytes(SHARED)
            (bundle / "unexpected-link").symlink_to(root, target_is_directory=True)
            with self.assertRaises(ValueError):
                verify(bundle, manifest())
            (bundle / "unexpected-link").unlink()
            (root / "alias").symlink_to(bundle, target_is_directory=True)
            with self.assertRaises(ValueError):
                verify(root / "alias", manifest())

    def test_hardlink_rejected_even_for_equal_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            populate(root)
            target = root / "beta/COPYING.txt"
            target.unlink()
            try:
                os.link(root / "alpha/LICENSE", target)
            except (OSError, NotImplementedError):
                self.skipTest("hardlinks unavailable")
            with self.assertRaises(ValueError):
                verify(root, manifest())

    def test_missing_extra_or_invalid_schema_fields(self):
        for change in ("top extra", "row missing", "source unknown field", "source bad digest", "blank source"):
            doc = manifest()
            row = doc["components"][0]
            if change == "top extra":
                doc["unexpected"] = True
            elif change == "row missing":
                del row["review_ref"]
            elif change == "source unknown field":
                row["source"]["url"] = "x"
            elif change == "source bad digest":
                row["source"]["sha256"] = "xx"
            else:
                row["source"]["reference"] = " "
            with self.subTest(change=change), self.assertRaises(ValueError):
                encode_manifest(doc)


if __name__ == "__main__":
    unittest.main()
