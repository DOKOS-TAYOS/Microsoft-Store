import os
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import retain_private as target
import final_file_ledger as ledger


class RetentionContractTests(unittest.TestCase):
    def test_exact_inputs(self):
        target.verify_pins()

    def test_refuse_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "changed"
            p.write_bytes(b"changed")
            with patch.object(target, "PINS", {p: "0" * 64}):
                with self.assertRaises(ValueError):
                    target.verify_pins()

    def test_verify_exact_wheelhouse_and_reject_extra_missing_changed(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            records = []
            for n in range(34):
                p = folder / f"{n}.whl"
                p.write_bytes(str(n).encode())
                records.append({"filename": p.name, "bytes": p.stat().st_size,
                                "sha256": target.digest(p)})
            target.verify_wheels(folder, records)
            p = folder / "extra.whl"
            p.write_bytes(b"extra")
            with self.assertRaises(ValueError):
                target.verify_wheels(folder, records)
            p.unlink()
            p = folder / "0.whl"
            p.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                target.verify_wheels(folder, records)
            p.unlink()
            with self.assertRaises(ValueError):
                target.verify_wheels(folder, records)

    def test_no_inherited_pip_index_or_credentials(self):
        with patch.dict(os.environ, {"PIP_INDEX_URL": "not-a-real-index",
                                     "PIP_TRUSTED_HOST": "not-a-real-host",
                                     "PIP_FIND_LINKS": "not-a-real-path",
                                     "PYTHONPATH": "not-a-real-path"}):
            result = target.clean_pip_env()
            for key in ("PIP_INDEX_URL", "PIP_TRUSTED_HOST", "PIP_FIND_LINKS", "PYTHONPATH"):
                self.assertNotIn(key, result)
            self.assertEqual(result["PIP_CONFIG_FILE"], os.devnull)

    def test_corrected_report_only_reuses_unchanged_oracles(self):
        reference = json.loads(target.REPORT.read_text(encoding="utf-8"))
        source = json.loads(target.SOURCE_PIN.read_text(encoding="utf-8"))
        self.assertNotEqual(reference["source"], source)
        report = {**reference, "source": source, "python": source["python"]}
        target.verify_report(report, reference, source)
        for key, value in (("source", reference["source"]), ("scope", "core"),
                           ("resource_hashes", {}), ("wheel_lock_sha256", "0" * 64),
                           ("smoke", {}), ("source_desktop_tests", "FAIL"),
                           ("http_worker_policy", "FAIL"), ("msix", "BUILT")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                target.verify_report({**report, key: value}, reference, source)

    def test_corrected_retention_matches_report_and_is_exclusive(self):
        with tempfile.TemporaryDirectory() as d:
            work = Path(d)
            tree = work / "freeze/dist/MarketingWebAnalytics"
            tree.mkdir(parents=True)
            executable = tree / "MarketingWebAnalytics.exe"
            executable.write_bytes(b"synthetic executable, not runnable")
            rows = ledger.capture_tree(tree)
            with self.assertRaises(ValueError):
                target.retain(work, {"frozen": [dict(rows[0], sha256="0" * 64)]})
            self.assertFalse((work / "retained-file-ledger.json").exists())
            target.retain(work, {"frozen": rows})
            raw = (work / "retained-file-ledger.json").read_bytes()
            status = json.loads((work / "retention-status.json").read_text())
            self.assertEqual(ledger.read_ledger(raw, status["ledger_sha256"]), rows)
            self.assertEqual(status["source"], json.loads(target.SOURCE_PIN.read_text()))
            with self.assertRaises(ValueError):
                target.retain(work, {"frozen": rows})
            self.assertEqual((work / "retained-file-ledger.json").read_bytes(), raw)


if __name__ == "__main__":
    unittest.main()
