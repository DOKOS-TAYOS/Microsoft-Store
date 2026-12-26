import json
from pathlib import Path
import tempfile
import unittest
from zipfile import ZipFile

import audit_diagnostic as a
from record_wheelhouse import record


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.bundle = self.work / a.BUNDLE
        self.bundle.mkdir(parents=True)
        self.requirements = self.work / "requirements.txt"
        self.requirements.write_text("example==1\n", encoding="utf-8")
        self.paths = {name: self.work / path for name, path in a.REPORTS.items()}
        for p in self.paths.values():
            p.parent.mkdir(parents=True, exist_ok=True)
        self.receipt = {
            "source_commit": "a" * 40, "source_tree": "b" * 40,
            "python": "3.12.10", "freezer": "6.22.3", "frozen_files": 4,
            "frozen_dlls": 2, "sha256": {},
        }
        synthetic_pe = b"MZ" + b"\0" * 72
        self.wheelhouse = self.work / "wheelhouse"
        self.wheelhouse.mkdir()
        self.wheel = self.wheelhouse / "example-1-py3-none-any.whl"
        with ZipFile(self.wheel, "w") as archive:
            archive.writestr("example-1.dist-info/METADATA",
                             "Metadata-Version: 2.4\nName: example\nVersion: 1\nLicense-Expression: MIT\n")
            archive.writestr("example/extension.dll", synthetic_pe)
            archive.writestr("example-1.dist-info/licenses/LICENSE", "Synthetic notice\n")
        lock, inventory = record(self.wheelhouse, self.requirements)
        self.paths["wheel_lock"].write_bytes(lock.encode("utf-8"))
        self.write("wheel_inventory", inventory)
        self.write("installed_versions", [["example", "1"]])
        self.write("pip_inspect", {"private": "do not export local path"})
        self.write("plan", {
            "pin": {
                "commit": self.receipt["source_commit"], "tree": self.receipt["source_tree"],
                "python": self.receipt["python"], "freezer": self.receipt["freezer"],
            },
            "dependency_inputs_sha256": {"requirements.txt": a.sha(self.requirements)},
            "command": ["do-not-export-local-path"],
        })
        data = {
            a.EXE: b"exe",
            "_internal/example.dll": synthetic_pe,
            "_internal/unmatched.dll": b"other",
            "_internal/licenses/example/LICENSE": b"Synthetic notice\n",
        }
        for name, contents in data.items():
            path = self.bundle / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(contents)
        self.expected = {name: a.sha(self.bundle / name) for name in data}
        self.write("frozen_inventory", self.expected)
        self.receipt["sha256"] = {name: a.sha(path) for name, path in self.paths.items()}
        self.receipt["sha256"]["frozen_executable"] = self.expected[a.EXE]

    def write(self, name, value):
        self.paths[name].write_text(json.dumps(value), encoding="utf-8")

    def test_exact_join_and_unmatched_are_evidence_only(self):
        result, wheels = a.audit(self.work, self.requirements, self.receipt)
        self.assertEqual(result["frozen_files_verified"], 4)
        self.assertEqual(result["wheel_count"], 1)
        native = {item["path"]: item for item in result["native_candidates"]}
        self.assertEqual(native["_internal/example.dll"]["exact_wheel_matches"][0]["distribution"], "example")
        self.assertEqual(native["_internal/unmatched.dll"]["exact_wheel_matches"], [])
        self.assertEqual(len(result["notice_candidates"][0]["exact_wheel_matches"]), 1)
        self.assertEqual(wheels["wheels"][0]["notices"][0]["utf8_text"], "Synthetic notice\n")
        self.assertNotIn("do-not-export", json.dumps(result))
        self.assertNotIn("do not export", json.dumps(result))

    def test_refuse_mutated_report_and_runtime(self):
        self.paths["pip_inspect"].write_text("different")
        with self.assertRaisesRegex(ValueError, "Hash mismatch"):
            a.audit(self.work, self.requirements, self.receipt)
        (self.bundle / "_internal/example.dll").write_bytes(b"other")
        with self.assertRaisesRegex(ValueError, "Hash mismatch"):
            a.frozen_files(self.bundle, self.expected)

    def test_refuse_extra_or_missing_frozen_file(self):
        extra = self.bundle / "extra"
        extra.touch()
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            a.frozen_files(self.bundle, self.expected)
        extra.unlink()
        (self.bundle / a.EXE).unlink()
        with self.assertRaisesRegex(ValueError, "Missing"):
            a.frozen_files(self.bundle, self.expected)

    def test_reject_unsafe_and_case_colliding_paths(self):
        for relative in ("../escape", "/absolute", "C:/file", "x\\y", ".", "a/../b"):
            with self.assertRaisesRegex(ValueError, "Unsafe"):
                a.frozen_files(self.bundle, {relative: "0" * 64})
        with self.assertRaisesRegex(ValueError, "collision"):
            a.frozen_files(self.bundle, {"file": "0" * 64, "FILE": "1" * 64})

    def test_refuse_changed_wheel(self):
        with ZipFile(self.wheel, "a") as archive:
            archive.writestr("extra.txt", "changed")
        with self.assertRaisesRegex(ValueError, "exactly match"):
            a.audit(self.work, self.requirements, self.receipt)

    def test_json_duplicate_keys(self):
        self.paths["plan"].write_text('{"pin":1,"pin":2}')
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            a.read_json(self.paths["plan"])


if __name__ == "__main__":
    unittest.main()
