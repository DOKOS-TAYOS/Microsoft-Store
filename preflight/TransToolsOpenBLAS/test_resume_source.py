"""Synthetic recovery tests; no third-party compilation or source downloads."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import prepare


class ResumeSourceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.tree = self.work/'source'
        self.tree.mkdir()
        self.files = {'A.txt': b'one\n', 'sub/B.txt': b'two\r\n', 'exports/Makefile': b'make original\n'}
        self.expected = {}
        for path, data in self.files.items():
            dest = self.tree/path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            self.expected[path.lower()] = (path, prepare.blob(data))
        self.ordered = sorted(self.expected.values())
        self.requests = self.work/'source-blob-requests.txt'
        self.requests.write_bytes(b''.join(d.encode('ascii')+b'\n' for _,d in self.ordered))

    def verify(self):
        return prepare.verify_retained_tree(self.expected, self.work, self.tree)

    def test_exact_tree(self):
        expected = prepare.sha(b''.join(f'{d}\t{p}\n'.encode() for p,d in self.ordered))
        self.assertEqual(self.verify(), expected)
        for path, data in self.files.items():
            self.assertEqual((self.tree/path).read_bytes(), data)

    def test_tampered_blob(self):
        (self.tree/'A.txt').write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError, 'raw Git blob differs'):
            self.verify()

    def test_missing_blob(self):
        (self.tree/'A.txt').unlink()
        with self.assertRaisesRegex(ValueError, 'Missing retained files'):
            self.verify()

    def test_extra_blob(self):
        (self.tree/'extra').write_bytes(b'not tracked')
        with self.assertRaisesRegex(ValueError, 'Unexpected file'):
            self.verify()

    def test_extra_directory(self):
        (self.tree/'extra').mkdir()
        with self.assertRaisesRegex(ValueError, 'Unexpected directory'):
            self.verify()

    def test_wrong_requests(self):
        self.requests.write_bytes(b'wrong')
        with self.assertRaisesRegex(ValueError, 'request list differs'):
            self.verify()

    def test_symlink(self):
        dest = self.tree/'A.txt'
        dest.unlink()
        target = self.work/'target'
        target.write_bytes(self.files['A.txt'])
        try:
            dest.symlink_to(target)
        except OSError:
            self.skipTest('Host does not support creating symlinks')
        with self.assertRaisesRegex(ValueError, 'Unexpected (filesystem member|reparse point)'):
            self.verify()

    def test_resume_never_materializes(self):
        evidence = self.work/'evidence'
        evidence.mkdir()
        with (
            patch.object(prepare, 'require_checkout'),
            patch.object(prepare, 'recipe_blobs', return_value={}),
            patch.object(prepare, 'tree_manifest', return_value=self.expected),
            patch.object(prepare, 'SOURCE_FILE_COUNT', len(self.expected)),
            patch.object(prepare, 'materialize_tree', side_effect=AssertionError('unexpected materialization')),
            patch.object(prepare, 'patch_makefile', return_value=b'patched fixture\n'),
        ):
            prepare.prepare_source(self.work, self.work, self.work, evidence, resume=True)
            with self.assertRaisesRegex(ValueError, 'report already exists'):
                prepare.prepare_source(self.work, self.work, self.work, evidence, resume=True)
        report = json.loads((evidence/'source-inputs.json').read_text())
        self.assertTrue(report['resumed_retained_materialization'])
        self.assertEqual(report['source_files_verified'], len(self.expected))
        self.assertEqual((self.tree/'exports/Makefile').read_bytes(), b'patched fixture\n')
        self.assertEqual((self.tree/'A.txt').read_bytes(), self.files['A.txt'])
        self.assertEqual((self.tree/'sub/B.txt').read_bytes(), self.files['sub/B.txt'])


if __name__ == '__main__':
    unittest.main()
