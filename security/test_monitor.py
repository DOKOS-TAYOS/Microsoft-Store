"""Offline tests; no source app, dependency install or Windows build."""

import copy
import hashlib
import re
import json
import unittest
from pathlib import Path

import monitor


class MonitorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.data = json.loads((Path(__file__).parent / "inventory.json").read_text())

    def test_inventory_and_missing_app(self) -> None:
        monitor.validate(self.data)
        changed = copy.deepcopy(self.data)
        changed["snapshots"] = [s for s in changed["snapshots"] if s["app"] != "RegressionLab"]
        with self.assertRaises(ValueError):
            monitor.validate(changed)

    def test_rl_dl_private_input_snapshots(self) -> None:
        root = Path(__file__).parent.parent
        for app, short, count in (("regressionlab", "rl", 19), ("differentiallab", "dl", 14)):
            snapshots = {s["id"]: s for s in self.data["snapshots"]}
            row = snapshots[f"{app}-cp314-private-inputs"]
            self.assertEqual(row["stage"], "private_reference")
            self.assertEqual(snapshots[f"{app}-published"]["stage"], "published_reference")
            expected = {}
            bound = {s["path"]: s for s in row["sources"]}
            for group, role, size in ((short, "environment_or_candidate", count), ("tools", "build_or_freezer_environment", 9)):
                path = f"preflight/RLDLInputs/{group}-evidence/requirements.lock.txt"
                # Byte-addressed evidence must be preserved by .gitattributes.
                data = (root / path).read_bytes()
                self.assertEqual(hashlib.sha256(data).hexdigest(), bound[path]["sha256"])
                parsed = [re.fullmatch(r"([^=]+)==([^ ]+) --hash=sha256:[0-9a-f]{64}", line).groups()
                          for line in data.decode().splitlines() if line and not line.startswith("#")]
                self.assertEqual(len(parsed), size)
                for name, version in parsed:
                    expected.setdefault(name, (version, role))
            actual = {p["name"]: (p["version"], p["role"]) for p in row["packages"]}
            self.assertEqual(actual, expected)
            self.assertEqual(actual["pip"], ("26.3.1", "build_or_freezer_environment"))
            self.assertNotIn("streamlit", actual)
            self.assertNotIn("SQLite", {n["name"] for n in row["native"]})
            sbom_path = "preflight/RLDLInputs/cpython-3.14.11-amd64.exe.spdx.json"
            sbom_data = (root / sbom_path).read_bytes()
            self.assertEqual(hashlib.sha256(sbom_data).hexdigest(), bound[sbom_path]["sha256"])
            sbom = json.loads(sbom_data)
            source_cpes = {r["referenceLocator"] for p in sbom["packages"]
                           for r in p.get("externalRefs", []) if r["referenceType"] == "cpe23Type"}
            self.assertTrue({n["cpe"] for n in row["native"]} <= source_cpes)
            self.assertEqual(len(row["native"]), 9)

    def test_duplicate_pin(self) -> None:
        self.data["snapshots"][0]["packages"].append(self.data["snapshots"][0]["packages"][0])
        with self.assertRaises(ValueError):
            monitor.validate(self.data)

    def test_osv_pagination_and_order(self) -> None:
        calls = []
        def fetch(url, payload):
            self.assertEqual(url, monitor.OSV)
            calls.append(payload)
            if len(calls) == 1:
                return {"results": [{"vulns": [{"id": "GHSA-example"}], "next_page_token": "next"}, {}]}
            self.assertEqual(payload["queries"][0]["page_token"], "next")
            self.assertEqual(len(payload["queries"]), 1)
            return {"results": [{"vulns": [{"id": "CVE-2026-1234"}]}]}
        self.assertEqual(monitor.osv_query([("a", "1"), ("b", "2")], fetch), {("a", "1"): ["CVE-2026-1234", "GHSA-example"], ("b", "2"): []})

    def test_osv_partial_fails_closed(self) -> None:
        with self.assertRaises(ValueError):
            monitor.osv_query([("a", "1"), ("b", "2")], lambda *_: {"results": [{}]})

    def test_nvd_pagination(self) -> None:
        calls = []
        def fetch(url, _payload):
            offset = len(calls)
            calls.append(url)
            return {"startIndex": offset, "totalResults": 2, "vulnerabilities": [{"cve": {"id": f"CVE-2026-{offset + 1000}"}}]}
        self.assertEqual(monitor.nvd_query(["test"], fetch, lambda _: None), {"test": ["CVE-2026-1000", "CVE-2026-1001"]})
        self.assertIn("startIndex=1", calls[1])

    def test_release_watch_exact_windows_abi(self) -> None:
        watch = self.data["release_watch"]
        def fetch(*_):
            return {"releases": {"13.1.0": [{"filename": "pillow-13.1.0-cp314-cp314-win_amd64.whl", "yanked": False}, {"filename": "pillow-13.1.0-cp312-cp312-win_amd64.whl", "yanked": True}, {"filename": "pillow-13.1.0-cp312-cp312-win_arm64.whl", "yanked": False}]}}
        row = monitor.release_watch(watch, fetch)[0]
        self.assertEqual(row["available_abis"], ["cp314"])
        self.assertTrue(row["ready_for_review"])

    def test_scan_distinguishes_reference_and_error(self) -> None:
        def fetch(url, payload):
            if url == monitor.OSV:
                return {"results": [{"vulns": [{"id": "GHSA-example"}]} if q["package"]["name"] == "pillow" else {} for q in payload["queries"]]}
            if url.startswith(monitor.NVD):
                raise OSError("service unavailable")
            return {"releases": {}}
        report = monitor.scan(self.data, True, fetch, lambda _: None)
        self.assertEqual(report["osv_check"], "completed")
        self.assertEqual(report["native_check"], "incomplete")
        self.assertEqual(report["pypi_matches"][0]["name"], "pillow")
        expected = {
            s["id"] for s in self.data["snapshots"]
            if any(p["name"] == "pillow" and p["version"] == "13.0.0" for p in s["packages"])
        }
        actual = {s["snapshot"] for s in report["pypi_matches"][0]["snapshots"]}
        self.assertEqual(actual, expected)
        self.assertTrue({"regressionlab-cp314-private-inputs", "differentiallab-cp314-private-inputs"} <= actual)
        self.assertEqual(monitor.result_code(report), 2)
        self.assertIn("not confirmed exploitation", monitor.summary(report))
        self.assertEqual(monitor.result_code(monitor.scan(self.data, False, fetch)), 1)

    def test_clear_queries_do_not_claim_full_coverage(self) -> None:
        def fetch(url, payload):
            return {"results": [{} for _ in payload["queries"]]} if url == monitor.OSV else {"releases": {}}
        report = monitor.scan(self.data, False, fetch)
        self.assertEqual(monitor.result_code(report), 0)
        self.assertIn("incomplete/unqueried surfaces are not cleared", monitor.summary(report))
        self.assertEqual(report["native_check"], "not_scheduled")


if __name__ == "__main__":
    unittest.main()
