"""Portable controls for the baseline-only retained SoXR recipe."""
from __future__ import annotations

import base64
import copy
import hashlib
import json
from pathlib import Path
import runpy
import struct
import subprocess
import tempfile
import unittest

from retained_soxr_recipe import (
    BASE_GIT_PATH, BASE_SHA256, PROBE_GIT_PATH, PROBE_SHA256,
    compare_retained_reports, derive_retained_recipe,
)


class RetainedSoXRTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        root = Path(__file__).resolve().parents[2]
        cls.original = subprocess.check_output(["git", "show", f"HEAD:{BASE_GIT_PATH}"], cwd=root)
        cls.probe_bytes = subprocess.check_output(["git", "show", f"HEAD:{PROBE_GIT_PATH}"], cwd=root)

    def test_exact_derivation(self) -> None:
        self.assertEqual(hashlib.sha256(self.original).hexdigest(), BASE_SHA256)
        self.assertEqual(hashlib.sha256(self.probe_bytes).hexdigest(), PROBE_SHA256)
        derived = derive_retained_recipe(self.original)
        self.assertEqual(hashlib.sha256(derived).hexdigest(),
                         "33a2b040da6b4719893c51a0a3d295ebf0d62745f4e99bcabbf4a8213a6b2a5d")
        compile(derived, "retained.py", "exec")
        self.assertNotIn(b'"marker"', derived)
        self.assertEqual(derived.count(b'for role in ("baseline",):'), 2)
        self.assertIn(b'for role in ("reference", "baseline"):', derived)
        self.assertIn(b'if role == "baseline":\n            regression_commands.append', derived)
        self.assertIn(b'["materials", "--root", root / role', derived)
        self.assertIn(b'require(comparison["exact_equivalence"]', derived)

    def test_modified_input_rejected(self) -> None:
        for changed in (b"", self.original + b"\n", self.original.replace(b"\n", b"\r\n"),
                        derive_retained_recipe(self.original)):
            with self.subTest(length=len(changed)), self.assertRaises(ValueError):
                derive_retained_recipe(changed)

    def test_reference_comparison_and_failure_controls(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            probe = root / "probe.py"
            probe.write_bytes(self.probe_bytes)
            d = runpy.run_path(str(probe))
            reference = {
                "schema": d["SCHEMA"], "role": "reference", "python": "3.12.10",
                "numpy": d["NUMPY_VERSION"], "soxr": d["PACKAGE_VERSION"], "libsoxr": "0.1.3",
                "extension": {"member": d["MEMBER"], "identity": {"sha256": "a" * 64, "bytes": 1},
                              "native_loaded_path_verified": True},
                "crt": {"member": "msvcp140.dll", "identity": {"sha256": "b" * 64, "bytes": 1},
                        "native_loaded_path_verified": True},
                "cases": [],
            }
            for case in d["CASES"]:
                frames = d["target_frames"](case)
                data = struct.pack("<" + d["float_format"](case), 0.125) * frames * case["channels"]
                out = {"shape": d["case_shape"](case, frames), "dtype": case["dtype"],
                       "sha256": d["sha"](data), "base64": base64.b64encode(data).decode("ascii")}
                chunks = len(d["boundaries"](case))
                reference["cases"].append({
                    "case": case, "input_sha256": d["sha"](d["synthetic_input"](case)),
                    "engine": "cr32s", "oneshot": out, "stream": copy.deepcopy(out),
                    "chunk_frames": [0] * (chunks-1) + [frames], "chunk_delays": [0.0] * chunks,
                    "oneshot_repeat_exact": True, "clear_repeat_exact": True,
                    "oneshot_stream_exact": True, "num_clips": 0,
                })
            baseline = copy.deepcopy(reference)
            baseline["role"] = "baseline"
            baseline["extension"]["identity"]["sha256"] = "c" * 64
            ref_path, base_path = root / "reference.json", root / "baseline.json"
            ref_path.write_text(json.dumps(reference), encoding="utf-8")

            def compare(report: dict) -> dict:
                base_path.write_text(json.dumps(report), encoding="utf-8")
                return compare_retained_reports(probe, ref_path, base_path)

            result = compare(baseline)
            self.assertTrue(result["exact_equivalence"])
            self.assertFalse(result["production_replacement_authorized"])
            changed = copy.deepcopy(baseline)
            changed["cases"][0]["engine"] = "other"
            self.assertFalse(compare(changed)["exact_equivalence"])
            changed = copy.deepcopy(baseline)
            changed["crt"]["identity"]["sha256"] = "d" * 64
            self.assertFalse(compare(changed)["exact_equivalence"])
            changed = copy.deepcopy(baseline)
            row = changed["cases"][0]
            raw = base64.b64decode(row["oneshot"]["base64"])
            raw = struct.pack("<f", 0.25) + raw[4:]
            for key in ("oneshot", "stream"):
                row[key]["base64"] = base64.b64encode(raw).decode("ascii")
                row[key]["sha256"] = hashlib.sha256(raw).hexdigest()
            result = compare(changed)
            self.assertFalse(result["exact_equivalence"])
            self.assertEqual(result["cases"][0]["oneshot"]["bitwise_differing_samples"], 1)
            changed = copy.deepcopy(baseline)
            changed["cases"][0]["oneshot"]["sha256"] = "e" * 64
            with self.assertRaises(Exception) as err:
                compare(changed)
            self.assertEqual(type(err.exception).__name__, "ProbeError")
            probe.write_bytes(self.probe_bytes + b"\n")
            with self.assertRaisesRegex(ValueError, "Unreviewed"):
                compare(baseline)


if __name__ == "__main__":
    unittest.main()
