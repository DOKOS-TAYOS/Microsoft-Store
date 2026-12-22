"""Portable controls; no real OS, DLL or target export invocation."""
import copy
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest

import portaudio_dynamic_probe as probe


ROSTER = Path(__file__).with_name("portaudio-dynamic-roster.json")


def identity(name):
    return {"module": name, "path": f"System32/{name}", "machine": "AMD64",
            "bytes": 128, "sha256": hashlib.sha256(name.encode()).hexdigest()}


def success(dll, symbol):
    owner = "kernelbase.dll" if dll == "kernel32.dll" else dll
    return {"loaded_module": identity(dll), "export_owner": identity(owner),
            "lookup_method": "existing-module-handle" if dll in probe.EXISTING_MODULE_NAMES else "absolute-System32-load"}


class PortableControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = ROSTER.read_bytes()
        cls.roster = probe.read_roster(cls.raw)

    def test_exact_roster(self):
        pairs = list(probe.probe_pairs(self.roster))
        self.assertEqual(len(pairs), 17)
        self.assertEqual({(d, s) for d,s,_ in pairs}, probe.TARGETS)
        self.assertTrue(probe.TARGETS.isdisjoint(probe.ANCILLARY_OLD))
        self.assertEqual(len(probe.BACKEND_REQUIRED), 7)
        self.assertEqual(len(probe.FALLBACK), 7)
        self.assertEqual(len(probe.CONDITIONAL), 1)
        self.assertEqual(len(probe.ANCILLARY_NEW), 2)

    def test_mutated_roster_cannot_run(self):
        with self.assertRaises(probe.SafetyError):
            probe.read_roster(self.raw[:-2]+b" \n")
        with self.assertRaises(probe.SafetyError):
            probe.read_roster(self.raw + b"\n")

    def test_actual_scope_not_expandable(self):
        roster = copy.deepcopy(self.roster)
        roster["pairs"][0]["symbol"] = "UnsafeUnknown"
        with self.assertRaises(probe.SafetyError):
            list(probe.probe_pairs(roster))
        roster = copy.deepcopy(self.roster)
        roster["existing_module_version_helpers"][0]["probe_in_new_scope"] = True
        with self.assertRaises(probe.SafetyError):
            list(probe.probe_pairs(roster))

    def test_success_and_claim_boundary(self):
        result = probe.evaluate(self.roster, success)
        self.assertEqual(result["pairs_resolved"], 17)
        self.assertTrue(result["diagnostic_gate_pass"])
        self.assertTrue(result["all_named_pairs_resolved"])
        self.assertEqual(len(result["earlier_direct_pairs_not_reprobed"]), 3)
        self.assertFalse(result["actual_portaudio_loaded"])
        self.assertFalse(result["target_exports_invoked"])
        self.assertFalse(result["audio_device_or_microphone_accessed"])
        self.assertFalse(result["minimum_windows_validated"])
        self.assertFalse(result["dynamic_or_transitive_closure_validated"])
        self.assertFalse(result["final_candidate_validated"])
        self.assertFalse(result["installed_acceptance"])

    def test_optional_missing_stays_observed_not_requirement(self):
        def resolver(dll, symbol):
            if (dll,symbol) not in probe.BACKEND_REQUIRED:
                raise probe.LookupUnavailable("provider-file-missing" if dll == "dsound.dll" else "GetProcAddress", 2)
            return success(dll, symbol)
        result = probe.evaluate(self.roster, resolver)
        self.assertTrue(result["diagnostic_gate_pass"])
        self.assertTrue(result["probe_integrity_pass"])
        self.assertFalse(result["all_named_pairs_resolved"])
        self.assertEqual(result["pairs_resolved"], 7)
        self.assertEqual(result["groups"]["fallback-capable"]["not_resolved"], 7)
        self.assertEqual(result["groups"]["conditional-fallback"]["not_resolved"], 1)
        self.assertEqual(result["groups"]["ancillary-version-check-fallback"]["not_resolved"], 2)

    def test_backend_prerequisite_failure(self):
        def resolver(dll, symbol):
            if dll == "ksuser.dll":
                raise probe.LookupUnavailable("GetProcAddress", 127)
            return success(dll, symbol)
        result = probe.evaluate(self.roster, resolver)
        self.assertFalse(result["diagnostic_gate_pass"])
        self.assertFalse(result["all_backend_prerequisite_leads_resolved"])
        self.assertTrue(result["probe_integrity_pass"])
        self.assertFalse(result["app_global_requirement_established"])

    def test_path_escape_in_optional_module_is_integrity_failure(self):
        def resolver(dll, symbol):
            result = success(dll, symbol)
            if dll == "dsound.dll":
                result["export_owner"]["path"] = "C:/user/private/dsound.dll"
            return result
        result = probe.evaluate(self.roster, resolver)
        self.assertTrue(result["all_backend_prerequisite_leads_resolved"])
        self.assertFalse(result["probe_integrity_pass"])
        self.assertFalse(result["diagnostic_gate_pass"])
        self.assertNotIn("C:/user/private", str(result))

    def test_conflicting_identity_rejected(self):
        count = 0
        def resolver(dll, symbol):
            nonlocal count
            result = success(dll, symbol)
            if dll == "dsound.dll":
                count += 1
                if count > 1:
                    result["loaded_module"]["bytes"] = 129
            return result
        result = probe.evaluate(self.roster, resolver)
        self.assertFalse(result["diagnostic_gate_pass"])
        self.assertFalse(result["probe_integrity_pass"])

    def test_invalid_module_lookup_method_rejected(self):
        def resolver(dll, symbol):
            result = success(dll, symbol)
            if dll == "ntdll.dll":
                result["lookup_method"] = "absolute-System32-load"
            return result
        self.assertFalse(probe.evaluate(self.roster, resolver)["diagnostic_gate_pass"])

    def test_unsafe_basenames_rejected(self):
        for name in ("../../kernel32.dll", "C:\\kernel32.dll", "Foo.dll", ".dll", "x..dll",
                     "kernel32.dll\x00", "résumé.dll", "folder/x.dll", "kernel32.dll "):
            with self.subTest(name=name), self.assertRaises(probe.SafetyError):
                probe.safe_basename(name)

    def test_native_version_guard(self):
        probe.require_host((10,0,26100), [10,0,26100])
        for a,b in (((10,0,19041), [10,0,26100]), ((10,0,26100), [10,0,19041]),
                    ((10,0,26200), [10,0,26200])):
            with self.subTest(host=(a,b)), self.assertRaises(probe.SafetyError):
                probe.require_host(a,b)

    def test_pe_hash_and_architecture_gate(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)/"test.dll"
            buf = bytearray(128)
            buf[:2] = b"MZ"
            struct.pack_into("<I",buf,60,64)
            buf[64:68] = b"PE\0\0"
            struct.pack_into("<H",buf,68,0x8664)
            struct.pack_into("<H",buf,88,0x20B)
            p.write_bytes(buf)
            result=probe.native_pe_identity(p)
            self.assertEqual(result, {"bytes":128, "machine":"AMD64",
                                     "sha256":hashlib.sha256(buf).hexdigest()})
            struct.pack_into("<H",buf,68,0x14C)
            p.write_bytes(buf)
            with self.assertRaises(probe.SafetyError):
                probe.native_pe_identity(p)

    def test_all_pairs_attempted_after_os_error_no_private_path(self):
        count=[]
        def resolver(dll, symbol):
            count.append((dll,symbol))
            raise OSError("private C:/Users/path")
        result = probe.evaluate(self.roster,resolver)
        self.assertFalse(result["probe_integrity_pass"])
        self.assertEqual(len(count),17)
        self.assertNotIn("C:/Users/path",str(result))


if __name__ == "__main__":
    unittest.main()
