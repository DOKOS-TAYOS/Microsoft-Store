"""Portable fail-closed guards; no Windows DLLs or executable code are loaded."""
from pathlib import Path
import ctypes
import struct
import unittest
import common_controls_probe as p


HERE = Path(__file__).parent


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


if __name__ == '__main__':
    unittest.main()
