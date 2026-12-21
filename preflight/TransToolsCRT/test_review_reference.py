import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

import review_reference as r


class RequirementsTests(unittest.TestCase):
    def test_exact_input_and_unions(self):
        data = r.read_requirements(Path(__file__).with_name('requirements.json'))
        self.assertEqual({k:len(v) for k,v in r.merged_requirements(data).items()}, {'msvcp140.dll':92, 'vcomp140.dll':18, 'vcruntime140.dll':33, 'vcruntime140_1.dll':1})

    def test_crlf_canonicalization(self):
        with TemporaryDirectory() as d:
            p = Path(d)/'req.json'
            p.write_bytes(Path(__file__).with_name('requirements.json').read_bytes().replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
            self.assertEqual(r.read_requirements(p)['basis']['observed_pe_paths'],279)

    def test_drift_rejected(self):
        with TemporaryDirectory() as d:
            p = Path(d)/'req.json';p.write_text('{}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'Unreviewed requirements'):
                r.read_requirements(p)


class ResolutionTests(unittest.TestCase):
    def setUp(self):
        self.providers = {'msvcp140.dll': {'exports': {'A': None, 'B': 'VCRUNTIME140.C', 'C': 'KERNEL32.Sleep', 'D': 'msvcp140.D', 'E': 'msvcp140_1.F'}}, 'vcruntime140.dll': {'exports': {'C': None, '#7': None}}}
        self.system = Mock(return_value={'kind':'mock-system'})

    def test_selected_export(self):
        self.assertEqual(r.resolve_symbol('MSVCP140.DLL','A',self.providers,self.system)['kind'],'selected-redist-export');self.system.assert_not_called()

    def test_selected_forwarder(self):
        x=r.resolve_symbol('msvcp140.dll','B',self.providers,self.system); self.assertEqual(x['target']['module'],'vcruntime140.dll');self.system.assert_not_called()

    def test_system_forwarder(self):
        x=r.resolve_symbol('msvcp140.dll','C',self.providers,self.system);self.assertEqual(x['target']['kind'],'mock-system');self.system.assert_called_once_with('kernel32.dll','Sleep')

    def test_missing_does_not_fall_back(self):
        with self.assertRaisesRegex(ValueError,'Missing selected export'):
            r.resolve_symbol('msvcp140.dll','Z',self.providers,self.system)
        self.system.assert_not_called()

    def test_cycles_and_unstaged_runtime_rejected(self):
        for name in ('D','E'):
            with self.assertRaises(ValueError):
                r.resolve_symbol('msvcp140.dll',name,self.providers,self.system)
        self.system.assert_not_called()

    def test_paths_and_optional_tbb_rejected(self):
        for name in ('../kernel32.dll','tbb12.dll','vcruntime140_1.dll','C:/Windows/System32/kernel32.dll'):
            with self.assertRaises(ValueError):
                r.resolve_symbol(name,'A',self.providers,self.system)
        self.system.assert_not_called()

    def test_ordinal(self):
        self.assertEqual(r.resolve_symbol('vcruntime140.dll','#7',self.providers,self.system)['symbol'],'#7')

    def test_os_contract(self):
        self.assertEqual(r.resolve_symbol('api-ms-win-crt-runtime-l1-1-0.dll','exit',self.providers,self.system)['kind'],'mock-system')


class IdentityTests(unittest.TestCase):
    def test_exact_path_and_hash_and_version(self):
        with TemporaryDirectory() as d:
            directory='14.52.37025';relative=f'VC/Redist/MSVC/{directory}/x64/Microsoft.VC145.CRT/msvcp140.dll'
            p=Path(d)/relative;p.parent.mkdir(parents=True);p.write_bytes(b'fake fixture')
            rec={'name':'msvcp140.dll','relative_redist_path':relative,'local_path':str(p.resolve()),'file_version':[14,52,37029,0],'signature_status':'Valid','signer_subject':'CN=Microsoft Test Fixture','signer_thumbprint':'fixture','bytes':p.stat().st_size,'sha256':r.digest(p.read_bytes())}
            self.assertEqual(r.validate_record(rec,directory),b'fake fixture')
            for k,v in [('file_version',[14,44,35208,0]),('signature_status','UnknownError'),('relative_redist_path','System32/msvcp140.dll'),('sha256','0'*64)]:
                with self.subTest(k=k),self.assertRaises(ValueError):
                    r.validate_record({**rec,k:v},directory)
            p.write_bytes(b'changed')
            with self.assertRaises(ValueError):r.validate_record(rec,directory)


if __name__ == '__main__':
    unittest.main()
