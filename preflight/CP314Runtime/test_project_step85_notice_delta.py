from pathlib import Path
import tempfile
import unittest

from derive_tne import row, sha
from project_step85_notice_delta import (
    NOTICE_SPECS, PLAN, encode, package_gate, parse_inventory, project, verify_projected,
)


class NoticeProjectionTests(unittest.TestCase):
    def setUp(self):
        self.base = {p: row(p, b) for p, b in (
            ("app.exe", b"exe"), ("_internal/extension.pyd", b"pyd"),
            ("licenses/runtime/LICENSE.txt", b"old"),
        )}
        self.raw = encode(self.base)
        self.spec = self.spec_for(self.raw)
        self.sources = {"source": b"notice\n"}
        self.notices = (("source", "licenses/runtime/NOTICE.txt", 7, sha(b"notice\n")),)

    @staticmethod
    def spec_for(raw):
        rows = parse_inventory(raw)
        return {"inventory_sha256": sha(raw), "files": len(rows),
                "bytes": sum(r["bytes"] for r in rows.values())}

    def run_projection(self, raw=None, spec=None, notices=None, sources=None):
        return project(self.raw if raw is None else raw, self.spec if spec is None else spec,
                       self.notices if notices is None else notices,
                       self.sources if sources is None else sources)

    def test_exact_delta(self):
        base, result, added = self.run_projection()
        self.assertEqual(base, self.base)
        self.assertEqual(set(result) - set(base), {"licenses/runtime/NOTICE.txt"})
        self.assertEqual({k: result[k] for k in base}, base)
        self.assertEqual(result["licenses/runtime/NOTICE.txt"], added["licenses/runtime/NOTICE.txt"])
        verify_projected(encode(result), result)

    def test_reject_wrong_original(self):
        with self.assertRaises(ValueError):
            self.run_projection(raw=self.raw + b"\n")

    def test_reject_wrong_notice(self):
        with self.assertRaises(ValueError):
            self.run_projection(sources={"source": b"NOTICE\n"})

    def test_reject_extra_missing_source(self):
        for v in ({}, {"source": b"notice\n", "extra": b"x"}):
            with self.subTest(v=v), self.assertRaises(ValueError):
                self.run_projection(sources=v)

    def test_reject_case_collision(self):
        with self.assertRaises(ValueError):
            self.run_projection(notices=(("source", "licenses/runtime/license.txt", 7, sha(b"notice\n")),))

    def test_reject_directory_alias(self):
        with self.assertRaises(ValueError):
            self.run_projection(notices=(("source", "licenses/RUNTIME/NOTICE.txt", 7, sha(b"notice\n")),))

    def test_reject_file_as_parent(self):
        with self.assertRaises(ValueError):
            self.run_projection(notices=(("source", "licenses/runtime/LICENSE.txt/NOTICE.txt", 7, sha(b"notice\n")),))

    def test_reject_notice_as_parent(self):
        base = dict(self.base)
        p = "licenses/runtime/NOTICE.txt/sub.txt"
        base[p] = row(p, b"x")
        new = encode(base)
        with self.assertRaises(ValueError):
            self.run_projection(raw=new, spec=self.spec_for(new))

    def test_reject_executable_and_traversal(self):
        for name in ("licenses/new.exe", "licenses/../app.txt", "_internal/new.txt", "licenses/CON.txt"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.run_projection(notices=(("source", name, 7, sha(b"notice\n")),))

    def test_reject_duplicate_keys(self):
        with self.assertRaises(ValueError):
            parse_inventory(b'[{"path":"a","path":"b","bytes":0,"sha256":"' + b"0"*64 + b'"}]')

    def test_reject_duplicate_casefolded_rows(self):
        with self.assertRaises(ValueError):
            parse_inventory(encode({"a": row("a", b"x"), "A": row("A", b"x")}))

    def test_reject_changed_observed_inventory(self):
        _, expected, _ = self.run_projection()
        for change in (row("app.exe", b"new"), None):
            observed = dict(expected)
            if change is not None:
                observed["app.exe"] = change
            else:
                del observed["app.exe"]
            with self.assertRaises(ValueError):
                verify_projected(encode(observed), expected)
        with self.assertRaises(ValueError):
            verify_projected(encode(expected) + b"\n", expected)

    def test_exact_original_package_identity_gate(self):
        with tempfile.TemporaryDirectory() as root:
            p = Path(root) / "synthetic.bin"
            p.write_bytes(b"synthetic")
            spec = {"package_bytes": 9, "package_sha256": sha(b"synthetic")}
            package_gate(p, spec)
            p.write_bytes(b"modified!")
            with self.assertRaises(ValueError):
                package_gate(p, spec)

    def test_retained_notice_sources_match_pins(self):
        hub = Path(__file__).resolve().parents[2]
        for specs in NOTICE_SPECS.values():
            for source, _, size, digest in specs:
                with self.subTest(source=source):
                    data = (hub / source).read_bytes()
                    self.assertEqual(len(data), size)
                    self.assertEqual(sha(data), digest)

    def test_production_scope(self):
        self.assertEqual(len(NOTICE_SPECS["tne"]), 3)
        self.assertEqual(len(NOTICE_SPECS["transtools"]), 1)
        self.assertEqual(sum(r[2] for r in NOTICE_SPECS["tne"]), 2616)
        self.assertEqual(sum(r[2] for r in NOTICE_SPECS["transtools"]), 468)
        self.assertEqual(PLAN["tne"]["package_files"] - PLAN["tne"]["files"], 7)
        self.assertEqual(PLAN["transtools"]["package_files"] - PLAN["transtools"]["files"], 7)


if __name__ == "__main__":
    unittest.main()
