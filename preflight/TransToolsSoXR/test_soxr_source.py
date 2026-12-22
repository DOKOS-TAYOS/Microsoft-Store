"""Portable negative and positive checks; no executable code from wheels is loaded."""
import base64
import csv
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import soxr_source as s


def pe_bytes(dll=b'msvcp140.dll', *, marker=False):
    """Small synthetic PE32+ with one name import and a real terminating thunk."""
    b = bytearray(1024)
    b[:2] = b'MZ'
    struct.pack_into('<I', b, 0x3c, 0x80)
    b[0x80:0x84] = b'PE\x00\x00'
    struct.pack_into('<HHIIIHH', b, 0x84, 0x8664, 1, 0, 0, 0, 240, 0x2000)
    o = 0x98
    struct.pack_into('<H', b, o, 0x20b)
    struct.pack_into('<I', b, o+60, 512)
    struct.pack_into('<I', b, o+108, 16)
    struct.pack_into('<II', b, o+112+8, 0x1000, 40)
    b[o+240:o+248] = b'.rdata\x00\x00'
    struct.pack_into('<IIII', b, o+248, 512, 0x1000, 512, 512)
    struct.pack_into('<IIIII', b, 512, 0x1080, 0, 0, 0x1030, 0x1090)
    b[560:560+len(dll)+1] = dll+b'\x00'
    struct.pack_into('<QQ', b, 640, 0x10a0, 0)
    struct.pack_into('<QQ', b, 656, 0x10a0, 0)
    struct.pack_into('<H', b, 672, 0)
    b[674:678] = b'fun\x00'
    if marker:
        b[700:701+len(s.MARKER)] = s.MARKER+b'\x00'
    return bytes(b)


def wheel(path, ext, *, mutate=None):
    files = {f: b'notice or package bytes\n' for f in s.REQUIRED}
    files[s.EXTENSION] = ext
    files[s.DIST+'METADATA'] = b'Name: soxr\nVersion: 1.2.0\nLicense-Expression: LGPL-2.1-or-later\n\n'
    files[s.DIST+'WHEEL'] = b'Wheel-Version: 1.0\nRoot-Is-Purelib: false\nTag: cp312-abi3-win_amd64\n\n'
    records = io.StringIO(newline='')
    writer = csv.writer(records, lineterminator='\n')
    for key, val in sorted(files.items()):
        if key == s.DIST+'RECORD':
            writer.writerow((key, '', ''))
        else:
            digest = base64.urlsafe_b64encode(hashlib.sha256(val).digest()).rstrip(b'=').decode('ascii')
            writer.writerow((key, 'sha256='+digest, str(len(val))))
    files[s.DIST+'RECORD'] = records.getvalue().encode('utf-8')
    if mutate:
        mutate(files)
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for key, val in sorted(files.items()):
            z.writestr(key, val)


class SourceGuards(unittest.TestCase):
    def test_paths(self):
        for bad in ['../out', '/root', 'a//b', 'a\\b', 'a:b', 'a/CON.log', 'a/file.', 'a/space ', 'a/../b', 'a/\x00b', 'a/é']:
            with self.subTest(path=bad), self.assertRaises(ValueError):
                s.safe_name(bad)
        for paths in [('A/x', 'a/y'), ('dir', 'dir/child'), ('same', 'same')]:
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                s.path_registry(paths)
        s.path_registry(['src/file.c', 'README.md'])

    def test_wrong_inputs_before_writes(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            fake = root/'bad.tar.gz'
            fake.write_bytes(b'not a pinned source')
            dest = root/'new'
            with self.assertRaisesRegex(ValueError, 'pin mismatch'):
                s.prepare(fake, dest, 'baseline')
            self.assertFalse(dest.exists())
            with self.assertRaises(ValueError):
                s.patched(b'wrong source')
            with self.assertRaisesRegex(ValueError, 'exact reference extension pin'):
                s.normalized_extension(pe_bytes())

    def test_tree_roster_new_and_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)/'tree'
            s.write_files(root, {'sub/file': b'data'})
            self.assertEqual({'sub/file': s.identity(b'data')}, s.tree_roster(root))
            with self.assertRaisesRegex(ValueError, 'already exists'):
                s.write_files(root, {'sub/file': b'tamper'})
            self.assertEqual((root/'sub/file').read_bytes(), b'data')

    def test_report_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'report.json'
            s.save_report(p, {'value': 1})
            with self.assertRaises(FileExistsError):
                s.save_report(p, {'value': 2})
            self.assertEqual(json.loads(p.read_bytes()), {'value': 1})


class PEAndWheelGuards(unittest.TestCase):
    def setUp(self):
        # The synthetic test wheel intentionally uses fake notice and wrapper bytes.
        mock_pins = patch.dict(s.SOURCE_MEMBER_PINS, {name: s.sha(b'notice or package bytes\n') for name in s.SOURCE_MEMBER_PINS})
        mock_pins.start()
        self.addCleanup(mock_pins.stop)

    def test_pe(self):
        ext = s.pe_identity(pe_bytes())
        self.assertEqual(ext['machine'], 'x64')
        self.assertEqual(ext['imports'], ['msvcp140.dll'])
        self.assertEqual(ext['delay_imports'], [])
        self.assertEqual(ext['import_descriptors'][0]['name_offset'], 560)
        self.assertEqual(ext['import_descriptors'][0]['symbols'], [{'hint': 0, 'name': 'fun'}])

    def test_pe_fail_closed(self):
        x86 = bytearray(pe_bytes())
        struct.pack_into('<H', x86, 0x84, 0x14c)
        outside = bytearray(pe_bytes())
        struct.pack_into('<I', outside, 512+12, 0xfffffffe)
        desc_unterminated = bytearray(pe_bytes())
        struct.pack_into('<I', desc_unterminated, 0x98+112+8+4, 20)
        for bad in [bytes(x86), bytes(outside), bytes(desc_unterminated), b'MZ', pe_bytes()[:800], pe_bytes(b'bad/path.dll')]:
            with self.subTest(sample=bad[:4]), self.assertRaises(ValueError):
                s.pe_identity(bad)

    def test_wheel_and_marker(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/s.WHEEL_NAME
            wheel(p, pe_bytes())
            report = s.inspect(p, 'baseline')
            self.assertTrue(report['record_verified'])
            self.assertFalse(report['extension']['marker_present'])
            self.assertEqual(report['extension']['sha256'], s.sha(pe_bytes()))
            with self.assertRaises(ValueError):
                s.inspect(p, 'marker')
            wheel(p, pe_bytes(marker=True))
            self.assertTrue(s.inspect(p, 'marker')['extension']['marker_present'])
            with self.assertRaises(ValueError):
                s.inspect(p, 'baseline')

    def test_wheel_guards(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/s.WHEEL_NAME
            for mutate in [lambda files: files.update({'../../evil': b'x'}),
                           lambda files: files.update({'soxr/third.dll': b'x'}),
                           lambda files: files.update({'soxr/__init__.py': b'tampered'})]:
                wheel(p, pe_bytes(), mutate=mutate)
                with self.assertRaises(ValueError):
                    s.inspect(p, 'baseline')
            wheel(p, pe_bytes(s.ALIAS.encode('ascii')))
            with self.assertRaisesRegex(ValueError, 'unexpected alias'):
                s.inspect(p, 'baseline')
            with self.assertRaises(ValueError):
                s.inspect(p, 'reference')


if __name__ == '__main__':
    unittest.main()
