"""Portable tests; fabricated synthetic reports and mocked runtime only."""
import base64
import contextlib
import copy
import importlib.machinery
import json
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import soxr_diagnostic as d


def make_report(role):
    report = {"schema": d.SCHEMA, "role": role, "python": "3.12.10", "numpy": d.NUMPY_VERSION,
              "soxr": d.PACKAGE_VERSION, "libsoxr": "libsoxr-0.1.3",
              "extension": {"member": d.MEMBER, "identity": {"sha256": d.sha(role.encode()), "bytes": 1234}, "native_loaded_path_verified": True},
              "crt": {"member": "msvcp140.dll", "identity": {"sha256": d.sha(b"crt"), "bytes": 42}, "native_loaded_path_verified": True},
              "cases": []}
    for case in d.CASES:
        shape = d.case_shape(case, d.target_frames(case))
        samples = d.target_frames(case) * case['channels']
        fmt = d.float_format(case)
        raw = struct.pack('<' + fmt, 0.125) * samples
        out = {"shape": shape, "dtype": case["dtype"], "sha256": d.sha(raw), "base64": base64.b64encode(raw).decode()}
        count = len(d.boundaries(case))
        report["cases"].append({"case": copy.deepcopy(case), "input_sha256": d.sha(d.synthetic_input(case)),
            "engine": d.MARKER if role == "marker" else "cr32s", "oneshot": copy.deepcopy(out), "stream": copy.deepcopy(out),
            "chunk_frames": [0] * (count - 1) + [d.target_frames(case)], "chunk_delays": [0.0] * count,
            "oneshot_repeat_exact": True, "clear_repeat_exact": True, "oneshot_stream_exact": True, "num_clips": 0})
    return report


def modify_first_sample(report, value):
    row = report['cases'][0]
    for kind in ('oneshot', 'stream'):
        rec = row[kind]
        raw = base64.b64decode(rec['base64'])
        raw = struct.pack('<f', value) + raw[4:]
        rec['sha256'] = d.sha(raw)
        rec['base64'] = base64.b64encode(raw).decode()


class TestComparator(unittest.TestCase):
    def setUp(self):
        self.ref = make_report('reference')
        self.base = make_report('baseline')
        self.mark = make_report('marker')

    def compare(self):
        return d.compare_reports(self.ref, self.base, self.mark)

    def test_exact(self):
        result = self.compare()
        self.assertTrue(result['controlled_recombination_pass'])
        self.assertTrue(result['reference_outputs_and_behavior_exact'])
        self.assertFalse(result['production_replacement_authorized'])

    def test_exact_reference_not_inferred(self):
        modify_first_sample(self.ref, 0.25)
        result = self.compare()
        self.assertTrue(result['controlled_recombination_pass'])
        self.assertFalse(result['reference_outputs_and_behavior_exact'])
        self.assertTrue(result['reference_equivalence_pending'])
        diff = result['cases'][0]['reference_baseline']['oneshot']
        self.assertEqual(diff['bitwise_differing_samples'], 1)
        self.assertEqual(diff['numerically_differing_samples'], 1)
        self.assertEqual(diff['max_abs_difference'], .125)

    def test_marker_output_differs(self):
        modify_first_sample(self.mark, .25)
        self.assertFalse(self.compare()['controlled_recombination_pass'])

    def test_marker_same_binary_invalid(self):
        self.mark['extension'] = copy.deepcopy(self.base['extension'])
        self.assertFalse(self.compare()['controlled_recombination_pass'])

    def test_runtime_identity_differs(self):
        self.mark['crt']['identity']['sha256'] = d.sha(b'other CRT')
        self.assertFalse(self.compare()['controlled_recombination_pass'])

    def test_delay_differs(self):
        self.mark['cases'][0]['chunk_delays'][0] = 0.25
        self.assertFalse(self.compare()['controlled_recombination_pass'])

    def test_wrong_marker(self):
        self.mark['cases'][1]['engine'] = 'ordinary'
        with self.assertRaises(d.ProbeError): self.compare()

    def test_wrong_finite_check(self):
        modify_first_sample(self.mark, float('nan'))
        with self.assertRaises(d.ProbeError): self.compare()

    def test_report_tampering(self):
        for key, value in [('dtype','int16'), ('shape',[1]), ('sha256','0'*64)]:
            with self.subTest(key=key):
                orig = copy.deepcopy(self.mark)
                self.mark['cases'][0]['oneshot'][key] = value
                with self.assertRaises(d.ProbeError): self.compare()
                self.mark = orig

    def test_missing_case(self):
        self.mark['cases'].pop()
        with self.assertRaises(d.ProbeError): self.compare()

    def test_bitwise_signed_zero(self):
        result = d.difference(struct.pack('<f', 0), struct.pack('<f', -0.0), d.CASES[0])
        self.assertEqual(result['bitwise_differing_samples'], 1)
        self.assertEqual(result['numerically_differing_samples'], 0)
        self.assertFalse(result['exact'])

    def test_cli_reference_difference_report_written(self):
        modify_first_sample(self.ref, .25)
        with tempfile.TemporaryDirectory() as path:
            root = Path(path)
            reports = [(role, rep) for role,rep in [('reference',self.ref), ('baseline',self.base), ('marker',self.mark)]]
            args = ['compare']
            for role, rep in reports:
                p = root / (role+'.json')
                d.write_json(p, rep)
                args += ['--'+role,str(p)]
            for strict, expected in [(False,0),(True,1)]:
                out = root / ('strict.json' if strict else 'normal.json')
                rc = d.main(args + ['--report',str(out)] + (['--require-reference-exact'] if strict else []))
                self.assertEqual(rc,expected)
                self.assertFalse(d.read_json(out)['reference_outputs_and_behavior_exact'])
                self.assertNotIn(str(root),out.read_text())

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as p:
            f = Path(p)/'report.json'
            f.write_text('{"a":1,"a":2}')
            with self.assertRaises(d.ProbeError): d.read_json(f)


class TestLoadedIdentity(unittest.TestCase):
    def test_extension_identity_and_loaded_path(self):
        with tempfile.TemporaryDirectory() as p:
            root=Path(p).resolve()
            ext=root/d.MEMBER
            ext.parent.mkdir()
            ext.write_bytes(b'fake PE mock only')
            loader=importlib.machinery.ExtensionFileLoader('soxr.soxr_ext',str(ext))
            soxr=SimpleNamespace(soxr_ext=SimpleNamespace(__file__=str(ext), __spec__=SimpleNamespace(loader=loader, origin=str(ext))))
            identity=d.identity(ext)
            with patch.object(d,'loaded_module_path',return_value=ext):
                actual=d.verify_extension(soxr,root,identity['sha256'],identity['bytes'])
                self.assertTrue(actual['native_loaded_path_verified'])
                with self.assertRaises(d.ProbeError): d.verify_extension(soxr,root,'0'*64,identity['bytes'])
            with patch.object(d,'loaded_module_path',return_value=root/'other.pyd'):
                with self.assertRaises(d.ProbeError): d.verify_extension(soxr,root,identity['sha256'],identity['bytes'])

    def test_wrong_file(self):
        with tempfile.TemporaryDirectory() as p:
            root=Path(p).resolve()
            ext=root/d.MEMBER
            ext.parent.mkdir()
            ext.write_bytes(b'fake')
            other=root/'other.pyd'
            other.write_bytes(b'fake')
            with self.assertRaises(d.ProbeError): d.exact_installed_path(other,root,d.MEMBER)


class TestSyntheticProbe(unittest.TestCase):
    def test_run_case_calls_exact_marker_and_clear_with_mock(self):
        try:
            import numpy as np
        except ImportError:
            self.skipTest('NumPy not installed; no dependencies acquired')
        class MockStream:
            def __init__(self,*args,dtype,quality):
                self.dtype=dtype
                self._csoxr=SimpleNamespace(engine=lambda: d.MARKER)
                self.cleared=False
                self.n=0
                self.rate=args[1]/args[0]
            def resample_chunk(self,x,last=False):
                self.n+=len(x)
                return np.full(d.case_shape(d.CASES[0],round(self.n*self.rate) if last else 0), .125, dtype=self.dtype)
            def clear(self): self.n=0; self.cleared=True
            def num_clips(self): return 0
            def delay(self): return 0.0
        case=d.CASES[0]
        soxr=SimpleNamespace(ResampleStream=MockStream,resample=lambda x,ir,orr,quality: np.full(d.case_shape(case,d.target_frames(case)),.125,dtype=x.dtype))
        self.assertTrue(d.run_case(np,soxr,case,'marker')['clear_repeat_exact'])
        with self.assertRaises(d.ProbeError): d.run_case(np,soxr,case,'baseline')


if __name__ == '__main__':
    unittest.main()
