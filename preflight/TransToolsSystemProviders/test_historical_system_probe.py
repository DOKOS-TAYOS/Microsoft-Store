"""Portable controls; NEVER invokes the real Windows resolver."""
import copy
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import historical_system_probe as probe


HERE = Path(__file__).resolve().parent


class HistoricalProviderProbe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The override is test-only for reproduction from scratch; the actual
        # probe always uses the fixed repository-relative release module path.
        release = Path(os.environ.get(
            "TT_PROVIDER_TEST_MODULES", HERE.parents[1] / "release" / "TransTools"))
        cls.release = release.resolve()
        cls.modules = probe.load_release_modules(cls.release)
        cls.provider = cls.modules["system_provider_gate"]
        cls.raw = (HERE / "historical-r168-system-roster.json").read_bytes()
        cls.roster = probe.read_roster(cls.raw, cls.modules)

    @classmethod
    def tearDownClass(cls):
        import sys
        for name in cls.modules:
            if sys.modules.get(name) is cls.modules[name]:
                del sys.modules[name]

    def test_exact_pins_and_counts(self):
        self.assertEqual(len(self.raw), 51869)
        self.assertEqual(probe.sha(self.raw), probe.ROSTER_SHA256)
        self.assertEqual(len(self.roster["system32_pairs"]), 1267)
        self.assertEqual(len(self.roster["activation_context_pending"]), 5)
        self.assertEqual(len(self.roster["optional_feature_pending"]), 21)
        self.assertEqual(self.roster["packaged_basename_pairs"]["count"], 3573)

    def test_mutated_roster_cannot_reach_resolver(self):
        raw = self.raw.replace(b"InitCommonControlsEx", b"InitCommonControlsXx", 1)
        self.assertNotEqual(raw, self.raw)
        with self.assertRaisesRegex(ValueError, "Pinned historical roster"):
            probe.read_roster(raw, self.modules)

    def test_role_swap_and_duplicate_rejected(self):
        data = copy.deepcopy(self.roster)
        data["system32_pairs"][0] = data["activation_context_pending"][0]
        with self.assertRaises(ValueError):
            probe.validate_roster(data, self.provider)
        data = copy.deepcopy(self.roster)
        data["system32_pairs"][1] = data["system32_pairs"][0]
        with self.assertRaises(ValueError):
            probe.validate_roster(data, self.provider)

    def test_old_and_wrong_host_rejected(self):
        probe.require_host([10, 0, 26100])
        for version in ([10, 0, 19041], [10, 0, 26200], [10, 1, 26100]):
            with self.assertRaises(ValueError):
                probe.require_host(version)

    def test_pinned_release_sources_checked_before_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in probe.MODULE_PINS:
                (root / (name + ".py")).write_bytes((self.release / (name + ".py")).read_bytes())
            (root / "system_provider_gate.py").write_bytes(b"raise RuntimeError('must never execute')")
            with self.assertRaisesRegex(ValueError, "identity differs"):
                probe.release_sources(root)

    def test_already_loaded_release_modules_rejected(self):
        with self.assertRaisesRegex(ValueError, "fresh process"):
            probe.load_release_modules(self.release)

    def test_resolver_all_pairs_only(self):
        calls = []
        def dummy(dll, symbol):
            calls.append([dll, symbol])
            return {"loaded_module": dll, "export_owner": "kernelbase.dll"}
        got = probe.evaluate_historical(self.roster, self.provider, dummy)
        self.assertEqual(calls, self.roster["system32_pairs"])
        self.assertEqual(got["system32_pairs_resolved"], 1267)
        self.assertEqual(got["system32_pairs_failed"], 0)
        self.assertTrue(got["all_direct_system32_pairs_resolved"])
        self.assertFalse(any(got[k] for k in (
            "external_scope_complete", "actual_frozen_tree_verified",
            "final_candidate_validated", "minimum_windows_validated",
            "packaged_providers_validated", "dynamic_or_transitive_loads_validated",
            "installed_acceptance")))
        self.assertEqual(len(got["activation_context_pending"]), 5)
        self.assertEqual(len(got["optional_feature_pending"]), 21)
        self.assertEqual(got["packaged_basename_pairs_not_probed"]["count"], 3573)

    def test_resolver_failures_retained_and_no_paths(self):
        calls = []
        def dummy(dll, symbol):
            calls.append([dll, symbol])
            if len(calls) == 1:
                raise ValueError(f"Missing System32 export: {dll}!{symbol}")
            if len(calls) == 2:
                raise FileNotFoundError(2, "File missing", "/private/cwd")
            if len(calls) == 3:
                return {"loaded_module": dll, "export_owner": "C:/bad.dll"}
            return {"loaded_module": "kernelbase.dll", "export_owner": "kernelbase.dll"}
        got = probe.evaluate_historical(self.roster, self.provider, dummy)
        self.assertEqual(len(calls), 1267)
        self.assertEqual(got["system32_pairs_resolved"], 1264)
        self.assertEqual(got["system32_pairs_failed"], 3)
        self.assertFalse(got["all_direct_system32_pairs_resolved"])
        self.assertNotIn("/private/cwd", str(got))
        self.assertNotIn("C:/bad.dll", str(got))

    def test_wrong_platform_or_isolation_guard_no_native_calls(self):
        # Both tests are portable: no real Windows API can be reached.
        with patch.object(probe.os, "name", "posix"):
            with patch.object(self.provider, "windows_host_version", side_effect=AssertionError("native call")):
                with self.assertRaisesRegex(ValueError, "fresh Windows"):
                    probe.run_windows_historical(raw=self.raw, modules=self.modules)
        import types
        with patch.object(probe.os, "name", "nt"):
            with patch.object(probe.sys, "flags", types.SimpleNamespace(isolated=0)):
                with patch.object(self.provider, "windows_host_version", side_effect=AssertionError("native call")):
                    with self.assertRaisesRegex(ValueError, "fresh Windows"):
                        probe.run_windows_historical(raw=self.raw, modules=self.modules)

    def test_host_gate_precedes_resolver_construction(self):
        import types
        with patch.object(probe.os, "name", "nt"):
            with patch.object(probe.sys, "flags", types.SimpleNamespace(isolated=1)):
                with patch.object(self.provider, "windows_host_version", return_value=([10, 0, 19041], 0)):
                    with patch.object(self.provider, "System32Resolver", side_effect=AssertionError("native resolver")):
                        with self.assertRaisesRegex(ValueError, "not native Windows build"):
                            probe.run_windows_historical(raw=self.raw, modules=self.modules)


if __name__ == "__main__":
    unittest.main()
