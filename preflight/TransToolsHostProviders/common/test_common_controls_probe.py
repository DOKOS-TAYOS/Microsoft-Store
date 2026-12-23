"""Portable fail-closed guards; no Windows DLLs or executable code are loaded."""
from pathlib import Path
import ctypes
import json
import struct
import tempfile
import unittest
from unittest.mock import patch
import common_controls_probe as p


HERE = Path(__file__).parent
REAL_REDIRECT = p.Win32.redirect


def pe_sample():
    a = bytearray(0x800)
    a[:2] = b'MZ'
    struct.pack_into('<I', a, 0x3c, 0x80)
    a[0x80:0x84] = b'PE\x00\x00'
    struct.pack_into('<HHIIIHH', a, 0x84, 0x8664, 2, 0, 0, 0, 0xf0, 0x2000)
    opt = 0x98
    struct.pack_into('<H', a, opt, 0x20b)
    struct.pack_into('<II', a, opt + 56, 0x3000, 0x200)
    struct.pack_into('<III', a, opt + 108, 16, 0x2000, 0x300)
    for i, (name, va, rs, ro, flags) in enumerate(((b'.text', 0x1000, 0x200, 0x200, 0x60000020), (b'.edata', 0x2000, 0x400, 0x400, 0x40000040))):
        struct.pack_into('<8sIIIIIIHHI', a, opt + 0xf0 + i * 40, name, rs, va, rs, ro, 0, 0, 0, 0, flags)
    struct.pack_into('<IIHHIIIIIII', a, 0x400, 0, 0, 0, 0, 0, 380, 34, 1, 0x2050, 0x2100, 0x2110)
    for n, rva in ((380, 0x1010), (381, 0x1020), (410, 0x2150), (412, 0x1040), (413, 0x1050)):
        struct.pack_into('<I', a, 0x450 + (n - 380) * 4, rva)
    struct.pack_into('<I', a, 0x500, 0x2120)
    struct.pack_into('<H', a, 0x510, 1)
    a[0x520:0x520+len(b'InitCommonControlsEx\0')] = b'InitCommonControlsEx\0'
    a[0x550:0x550+len(b'KERNEL32.Some\0')] = b'KERNEL32.Some\0'
    return a


class PEGuards(unittest.TestCase):
    def test_exact_five_and_sparse(self):
        e = p.PEExports(bytes(pe_sample()))
        self.assertEqual(e.identity()['machine'], 'AMD64')
        self.assertEqual(e.slot('#380')['rva'], 0x1010)
        self.assertEqual(e.slot('InitCommonControlsEx')['ordinal'], 381)
        self.assertEqual(e.slot('#410')['forwarder_module'], 'kernel32.dll')
        self.assertEqual(e.slot('#410')['forwarder_symbol'], 'Some')
        self.assertTrue(all(e.slot(s)['present'] for s in p.REQUIRED))
        self.assertEqual(e.slot('#411')['reason'], 'zero EAT slot')
        self.assertFalse(e.slot('#414')['present'])
        self.assertFalse(e.slot('initcommoncontrolsex')['present'])

    def test_wrong_machine_or_header(self):
        a = pe_sample()
        struct.pack_into('<H', a, 0x84, 0x14c)
        with self.assertRaises(ValueError):
            p.PEExports(bytes(a))
        with self.assertRaises(ValueError):
            p.PEExports(bytes(pe_sample()[:0x150]))

    def test_invalid_export_rva(self):
        a = pe_sample()
        for rva in (0x2410, 0x5000, 0x2310):
            struct.pack_into('<I', a, 0x450, rva)
            with self.subTest(rva=rva), self.assertRaises(ValueError):
                p.PEExports(bytes(a)).slot('#380')

    def test_invalid_forwarder(self):
        a = pe_sample()
        a[0x550:0x550+len(b'../evil.Some\0')] = b'../evil.Some\0'
        with self.assertRaises(ValueError):
            p.PEExports(bytes(a)).slot('#410')
        a = pe_sample()
        struct.pack_into('<I', a, 0x450+30*4, 0x22ff)
        with self.assertRaises(ValueError):
            p.PEExports(bytes(a)).slot('#410')

    def test_ordinal_range_and_forwarders(self):
        for s in ('#0','#0001','#65536','#-1','evil/Some','x\\y','x:y'):
            with self.subTest(s=s), self.assertRaises(ValueError):
                p.symbol_ordinal(s)
        self.assertEqual(p.forward_target('NTDLL.#399'), ('ntdll.dll','#399'))
        for s in ('kernel32','#123', 'x..Some', 'C:\\bad.Some','kernel32.#0'):
            with self.subTest(s=s), self.assertRaises(ValueError):
                p.forward_target(s)


class ScopeGuards(unittest.TestCase):
    def test_exact_scope_and_manifest(self):
        raw = (HERE / 'historical-common-controls-scope.json').read_bytes()
        scopes = p.historical_scope(raw)
        self.assertEqual(tuple(scopes['symbols']),p.REQUIRED)
        self.assertEqual(len(scopes['consumers']),3)
        for bad in (raw+b'\n',raw.replace(b'#380',b'#381')):
            with self.assertRaises(ValueError):
                p.historical_scope(bad)
        manifest = (HERE / 'common-controls-v6.manifest').read_bytes()
        p.verify_manifest(manifest)
        with self.assertRaises(ValueError):
            p.verify_manifest(manifest.replace(b'amd64',b'arm64'))

    def test_sxs_identity_and_directory(self):
        suffix = 'amd64_microsoft.windows.common-controls_6595b64144ccf1df_6.0.26100.1_none_0123456789abcdef'
        self.assertEqual(p.sxs_directory(suffix),suffix)
        for bad in ('..\\'+suffix,suffix.replace('amd64','x86'),suffix.replace('6595b64144ccf1df','1234567890abcdef')):
            with self.assertRaises(ValueError):
                p.sxs_directory(bad)
        identity = 'Microsoft.Windows.Common-Controls,processorArchitecture="amd64",publicKeyToken="6595b64144ccf1df",type="win32",version="6.0.26100.1"'
        self.assertEqual(p.assembly_identity(identity)['version'],'6.0.26100.1')
        with self.assertRaises(ValueError):
            p.assembly_identity(identity+',version="6.0.1.1"')
        with self.assertRaises(ValueError):
            p.assembly_identity(identity.replace('amd64','x86'))

    def test_win64_structure_sizes(self):
        if ctypes.sizeof(ctypes.c_void_p) != 8:
            self.skipTest('64-bit ABI layout test')
        self.assertEqual(ctypes.sizeof(p.ACTCTXW),56)
        self.assertEqual(ctypes.sizeof(p.ASSEMBLY_METADATA),40)
        self.assertEqual(ctypes.sizeof(p.KEYED_DATA),112)
        self.assertEqual(ctypes.sizeof(p.ASSEMBLY_INFO),104)

    def test_no_lookup_for_absent_or_untrusted_forwarder(self):
        class Fake:
            safe_label = lambda self, path: 'System32/comctl32.dll'
            def find_address(self,*args):
                raise AssertionError('unsafe GetProcAddress invocation')
            class k:
                GetModuleHandleW = staticmethod(lambda ignored: None)
        for s in ({'present':False}, {'present':True,'kind':'forwarder','forwarder_module':'evil.dll','forwarder_symbol':'Some'}):
            with self.assertRaises(ValueError):
                p.Win32.resolve_slot(Fake(),123,None,'#410',s)


class ActivationGuards(unittest.TestCase):
    class Lookup:
        def __init__(self, handle):
            self.handle = handle
            self.released = []
            self.k = self

        def FindActCtxSectionStringW(self, flags, guid, section, name, data):
            if (flags, guid, section, name) != (1, None, 2, p.DLL):
                raise AssertionError('unexpected redirection request')
            d = ctypes.cast(data, ctypes.POINTER(p.KEYED_DATA)).contents
            d.hActCtx = self.handle
            d.ulDataFormatVersion = 1
            d.ulAssemblyRosterIndex = 0
            d.ulLength = 12
            d.lpData = 123
            return 1

        def QueryActCtxW(self, *args):
            raise AssertionError('queried a non-authoritative context')

        def ReleaseActCtx(self, handle):
            if not handle:
                raise AssertionError('released a NULL context')
            self.released.append(handle)

    def test_default_null_success_is_inconclusive(self):
        f = self.Lookup(None)
        observation, provider = p.Win32.redirect(f)
        self.assertIsNone(provider)
        self.assertTrue(observation['lookup_attempted'])
        self.assertTrue(observation['present'])
        self.assertFalse(observation['context_handle_present'])
        self.assertFalse(observation['provider_identified'])
        self.assertEqual(observation['result'],'inconclusive-no-context')
        self.assertEqual(observation['roster_index_observed'],0)
        self.assertFalse(f.released)

    def test_explicit_context_rejects_null_success(self):
        f = self.Lookup(None)
        with self.assertRaisesRegex(ValueError,'explicit v6 redirection returned no context'):
            p.Win32.redirect(f,456)
        self.assertFalse(f.released)

    def test_explicit_context_rejects_different_handle(self):
        f = self.Lookup(123)
        with self.assertRaisesRegex(ValueError,'redirection came from another activation context'):
            p.Win32.redirect(f,456)
        self.assertEqual(f.released,[123])

    class Native:
        def __init__(self,mode):
            self.mode = mode
            self.k = self
            self.system32 = HERE
            self.calls = []
            self.checked = False
            self.pe = p.PEExports(bytes(pe_sample()))

        def host(self):
            return {'synthetic_test':True}

        def image(self,path):
            return self.pe

        def safe_label(self,path,**kwargs):
            return 'System32/comctl32.dll'

        def GetModuleHandleW(self,name):
            return None

        def current_ctx(self,expected=None):
            self.calls.append(('current',expected))
            return bool(expected)

        def redirect(self,expected=None):
            self.calls.append(('redirect',expected))
            if self.mode == 'v6':
                if expected != 456:
                    raise AssertionError('explicit probe requested unrelated startup redirection')
                # Independent v6 reached the explicit lookup; it must still
                # fail closed when that lookup does not yield a verified handle.
                return REAL_REDIRECT(ActivationGuards.Lookup(None),expected)
            return REAL_REDIRECT(ActivationGuards.Lookup(None))

        def verify_unchanged(self):
            self.checked = True

        def LoadLibraryExW(self,*args):
            raise AssertionError('loaded unverified provider')

        def create_context(self,path,raw):
            self.calls.append(('create',None))
            p.verify_manifest(raw)
            return 456

        def ActivateActCtx(self,handle,cookie):
            self.calls.append(('activate',handle))
            return 1

        def DeactivateActCtx(self,flags,cookie):
            self.calls.append(('deactivate',None))
            return 1

        def ReleaseActCtx(self,handle):
            self.calls.append(('release',handle))

        def success(self,value,api):
            p.need(value,'synthetic operation failed')
            return value

    def test_default_report_does_not_load_or_claim_provider(self):
        f = self.Native('default')
        with tempfile.TemporaryDirectory(dir=HERE) as tmp, patch.object(p,'Win32',return_value=f):
            out = Path(tmp)/'default.json'
            self.assertEqual(p.main(['--mode','default','--report',str(out)]),0)
            report = json.loads(out.read_bytes())
        self.assertEqual(report['result'],'inconclusive-no-context')
        self.assertTrue(report['success'])
        for key in ('observation_complete','all_five_present_and_resolved',
                    'actual_provider_path_validated','runtime_load_attempted'):
            self.assertIs(report[key],False)
        for key in ('predicted_provider','loaded_provider','symbols'):
            self.assertNotIn(key,report)
        self.assertTrue(f.checked)
        self.assertEqual(f.calls,[('current',None),('redirect',None)])

    def test_explicit_v6_does_not_depend_on_startup_lookup(self):
        f = self.Native('v6')
        with tempfile.TemporaryDirectory(dir=HERE) as tmp, patch.object(p,'Win32',return_value=f):
            out = Path(tmp)/'v6.json'
            self.assertEqual(p.main(['--mode','v6','--manifest',
                              str(HERE/'common-controls-v6.manifest'),'--report',str(out)]),1)
            report = json.loads(out.read_bytes())
        self.assertFalse(report['success'])
        self.assertEqual(report['result'],'failed')
        self.assertIs(report['startup_redirection']['lookup_attempted'],False)
        self.assertEqual(report['error']['reason'],'explicit v6 redirection returned no context')
        self.assertFalse(report['runtime_load_attempted'])
        self.assertFalse(report['actual_provider_path_validated'])
        self.assertEqual(f.calls,[('current',None),('create',None),('activate',456),
                                  ('current',456),('redirect',456),('deactivate',None),('release',456)])


if __name__ == '__main__':
    unittest.main()
