import hashlib
import json
import os
import stat
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import final_file_ledger as ledger

from final_file_ledger import (
    capture_tree, canonical_rows, encode_ledger, ledger_digest, read_ledger,
    relative_path, safe_stat, verify_tree, read_pinned_json, MAX_PATH_DEPTH,
)


def row(path, data=b'example'):
    return {'path': path, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def file_observation(**changes: int) -> SimpleNamespace:
    """Synthetic stat fields for path/handle observations of a regular file."""
    fields = dict(st_dev=1, st_ino=2, st_mode=stat.S_IFREG | 0o644, st_size=5,
                  st_mtime_ns=300, st_ctime_ns=100, st_nlink=1, st_birthtime_ns=100)
    return SimpleNamespace(**(fields | changes))


class LedgerTests(unittest.TestCase):
    def test_hash_rewritten_existing_file(self) -> None:
        # Actual regression on Windows/NTFS, portable on other filesystems.
        with tempfile.TemporaryDirectory() as temporary:
            for suffix in (".txt", ".exe", ".BAT", ".cmd", ".com"):
                with self.subTest(suffix=suffix):
                    path = Path(temporary) / ("rewrite" + suffix)
                    path.write_bytes(b"before")
                    time.sleep(0.1)
                    path.write_bytes(b"after")
                    self.assertEqual((5, hashlib.sha256(b"after").hexdigest()),
                                     ledger.hash_regular_file(path))

    def test_windows_path_synthesized_execute_bits_only(self) -> None:
        path_info = file_observation(st_mode=0o100777)
        handle_info = file_observation(st_mode=0o100666, st_ctime_ns=200)
        with patch.object(ledger, "WINDOWS", True):
            self.assertTrue(ledger.same_path_handle(path_info, handle_info))
            self.assertFalse(ledger.same_path_handle(handle_info, path_info))
            for mode in (0o100644, 0o100444, 0o100667, 0o040777):
                with self.subTest(mode=oct(mode)):
                    self.assertFalse(ledger.same_path_handle(
                        path_info, file_observation(st_mode=mode, st_ctime_ns=200)))
        with patch.object(ledger, "WINDOWS", False):
            self.assertFalse(ledger.same_path_handle(path_info, handle_info))
        # Same-view identity retains the complete mode and ctime.
        self.assertNotEqual(ledger.file_identity(path_info), ledger.file_identity(
            file_observation(st_mode=0o100666)))

    def test_path_handle_ctime_discrepancy_only_on_windows(self) -> None:
        path_info = file_observation()
        handle_info = file_observation(st_ctime_ns=200)
        with patch.object(ledger, "WINDOWS", True):
            self.assertTrue(ledger.same_path_handle(path_info, handle_info))
            for field in ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns",
                          "st_nlink", "st_birthtime_ns"):
                with self.subTest(field=field):
                    changed = file_observation(st_ctime_ns=200,
                                               **{field: getattr(handle_info, field) + 1})
                    self.assertFalse(ledger.same_path_handle(path_info, changed))
            del handle_info.st_birthtime_ns
            with self.assertRaisesRegex(ValueError, "birthtime"):
                ledger.same_path_handle(path_info, handle_info)
        with patch.object(ledger, "WINDOWS", False):
            self.assertFalse(ledger.same_path_handle(path_info, handle_info))

    def test_windows_hash_stable_discrepant_views(self) -> None:
        before = file_observation(st_mode=0o100777)
        opened = file_observation(st_mode=0o100666, st_ctime_ns=200)
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "fixture"
            path.write_bytes(b"after")
            with patch.object(ledger, "WINDOWS", True), \
                    patch.object(ledger, "safe_stat", side_effect=[before, before]), \
                    patch.object(ledger.os, "fstat", side_effect=[opened, opened, opened]):
                self.assertEqual((5, hashlib.sha256(b"after").hexdigest()),
                                 ledger.hash_regular_file(path))

    def test_windows_hash_rejects_changed_same_view_and_replacement(self) -> None:
        before = file_observation(st_mode=0o100777)
        opened = file_observation(st_mode=0o100666, st_ctime_ns=200)
        # Both path and handle retain independent ctime checks; the final
        # path recheck occurs while the handle remains open.
        scenarios = [
            ("before hashing", [before], [file_observation(st_mode=0o100666, st_ctime_ns=200, st_ino=9)]),
            ("during hashing", [before], [opened, file_observation(st_mode=0o100666, st_ctime_ns=201)]),
            ("during hashing", [before], [opened, file_observation(st_mode=0o100777, st_ctime_ns=200)]),
            ("after hashing", [before, file_observation(st_mode=0o100777, st_ctime_ns=101)],
             [opened, opened, opened]),
            ("after hashing", [before, file_observation(st_mode=0o100777, st_ino=9)],
             [opened, opened, opened]),
            ("after hashing", [before, file_observation(st_mode=0o100666)],
             [opened, opened, opened]),
            ("after hashing", [before, before], [opened, opened, file_observation(st_mode=0o100666, st_ctime_ns=201)]),
            ("after hashing", [before, before], [opened, opened, file_observation(st_mode=0o100777, st_ctime_ns=200)]),
        ]
        for message, paths, handles in scenarios:
            with self.subTest(message=message, paths=paths, handles=handles), \
                    tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "fixture"
                path.write_bytes(b"after")
                with patch.object(ledger, "WINDOWS", True), \
                        patch.object(ledger, "safe_stat", side_effect=paths), \
                        patch.object(ledger.os, "fstat", side_effect=handles), \
                        self.assertRaisesRegex(ValueError, message):
                    ledger.hash_regular_file(path)

    def test_exact_hashes_and_deterministic_order(self):
        files = {'TransTools.exe': b'fake', '_internal/data/empty': b'',
                 '_internal/locales/es.json': b'\r\n', 'images/logo.png': b'abc'}
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            a, b = Path(first), Path(second)
            for root, values in ((a, files.items()), (b, reversed(list(files.items())))):
                for name, value in values:
                    (root / name).parent.mkdir(parents=True, exist_ok=True)
                    (root / name).write_bytes(value)
            expected = [row(name, value) for name, value in sorted(files.items())]
            self.assertEqual(expected, capture_tree(a))
            canonical = encode_ledger(capture_tree(a))
            self.assertEqual(canonical, encode_ledger(capture_tree(b)))
            self.assertEqual(canonical, encode_ledger(list(reversed(expected))))
            self.assertEqual(ledger_digest(canonical), hashlib.sha256(canonical).hexdigest())
            self.assertEqual(expected, read_ledger(canonical, ledger_digest(canonical)))
            verify_tree(b, canonical, ledger_digest(canonical))

    def test_closed_tree_mismatch(self):
        for change in ('added', 'removed', 'same-size changed', 'renamed'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary)
                (path / 'a').write_bytes(b'old')
                raw = encode_ledger(capture_tree(path))
                if change == 'added':
                    (path / 'b').write_bytes(b'extra')
                elif change == 'removed':
                    (path / 'a').unlink()
                elif change == 'renamed':
                    (path / 'a').rename(path / 'b')
                else:
                    (path / 'a').write_bytes(b'new')
                with self.assertRaises(ValueError):
                    verify_tree(path, raw, ledger_digest(raw))

    def test_unsafe_windows_paths(self):
        invalid = [None, '', '/x', '//server/share', 'C:/x', 'C:x', 'a\\b',
                   'a/../b', 'a/./b', 'a//b', 'a/', 'a./b', 'a /b', 'a:stream',
                   'a/*', 'a/?', 'a/"', 'a/<', 'a/>', 'a/|', 'a\x00b', 'a\x1fb',
                   'a\x7fb', 'a\ud800b', 'con', 'PRN.txt', 'x/aux.dat', 'NUL .txt',
                   'COM1.TXT', 'lpt9', 'COM¹.dll', 'LPT².log', 'CONIN$', 'CONOUT$.x',
                   'e\u0301.txt', 'x' * 256, '😀' * 128,
                   'a\u202eb', 'a\u200db', 'a\ufffeb',
                   '/'.join(['a'] * (MAX_PATH_DEPTH + 1)),
                   '/'.join(['x' * 200] * 6)]
        for item in invalid:
            with self.subTest(path=repr(item)), self.assertRaises(ValueError):
                relative_path(item)
        for item in ('_internal/a b.dll', 'a/é', 'a/😀.txt', 'COM10.dll', 'a/100%[x].txt', 'x'*255):
            with self.subTest(valid=item):
                self.assertEqual(item, relative_path(item))

    def test_collision_at_all_levels(self):
        for paths in [('a', 'a'), ('A', 'a'), ('A/x', 'a/y'), ('a', 'a/x'),
                      ('a/x', 'A'), ('a/B/x', 'a/b/y'), ('straße/x', 'STRASSE/y'),
                      ('ı/x', 'I/y')]:
            with self.subTest(paths=paths), self.assertRaises(ValueError):
                canonical_rows([row(path) for path in paths])
        self.assertEqual(2, len(canonical_rows([row('a/x'), row('a/y')])))

    def test_digest_size_consistency_and_json_bounds(self):
        with self.assertRaises(ValueError):
            canonical_rows([row('a'), dict(row('b'), bytes=999)])
        with self.assertRaises(ValueError):
            canonical_rows([dict(row('a'), bytes=2**63)])
        for raw in (b'{"x": NaN}', b'{"x": 1e309}', b'{"x": 1,"x": 2}',
                    b'['*2000+b']'*2000):
            with self.subTest(raw=raw[:20]), self.assertRaises(ValueError):
                read_pinned_json(raw, ledger_digest(raw), label="fixture")

    def test_strict_rows(self):
        for rows in ({}, [], [None], [{'path': 'a', 'bytes': 1}], [dict(row('a'), machine='x64')],
                     [dict(row('a'), bytes=True)], [dict(row('a'), bytes=-1)],
                     [dict(row('a'), bytes='7')], [dict(row('a'), sha256='F'*64)],
                     [dict(row('a'), sha256='a'*63)], [dict(row('a'), sha256=None)]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                encode_ledger(rows)

    def test_digest_and_canonical_validation(self):
        rows = [row('b'), row('a')]
        valid = encode_ledger(rows)
        for bad in ('0'*64, ledger_digest(valid).upper(), None):
            with self.subTest(digest=bad), self.assertRaises(ValueError):
                read_ledger(valid, bad)
        for data in (json.dumps(rows).encode(), valid.rstrip(),
                     b'[{"path":"a","path":"b","bytes":0,"sha256":"'+b'a'*64+b'"}]\n',
                     b'\xff'):
            with self.subTest(raw=data), self.assertRaises(ValueError):
                read_ledger(data, hashlib.sha256(data).hexdigest())

    def test_fs_case_conflict_in_leaf_and_directory(self):
        for leaf in (True, False):
            with self.subTest(leaf=leaf), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                if leaf:
                    (root / 'A').write_bytes(b'1')
                    (root / 'a').write_bytes(b'2')
                else:
                    (root / 'A').mkdir()
                    (root / 'a').mkdir(exist_ok=True)
                    (root / 'A' / 'x').write_bytes(b'1')
                    (root / 'a' / 'y').write_bytes(b'2')
                if len(list(root.iterdir())) < 2:
                    self.skipTest('Filesystem is case insensitive')
                with self.assertRaises(ValueError):
                    capture_tree(root)

    def test_symlink_file_dir_and_root(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'external').mkdir()
            (root / 'external' / 'target').write_bytes(b'outside')
            (root / 'input').mkdir()
            (root / 'input' / 'good').write_bytes(b'good')
            for target, link, isdir in (
                (root / 'external' / 'target', root / 'input' / 'link', False),
                (root / 'external', root / 'input' / 'link', True),
                (root / 'input', root / 'link', True),
            ):
                with self.subTest(target=target):
                    try:
                        link.symlink_to(target, target_is_directory=isdir)
                    except OSError:
                        self.skipTest('Symlinks not available')
                    try:
                        with self.assertRaises(ValueError):
                            capture_tree(link if link.parent == root else root / 'input')
                    finally:
                        link.unlink()

    def test_root_ancestor_link_and_parent_traversal(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'actual' / 'input').mkdir(parents=True)
            (root / 'actual' / 'input' / 'file').write_bytes(b'outside')
            with self.assertRaises(ValueError):
                capture_tree(root / 'actual' / '..' / 'actual' / 'input')
            try:
                (root / 'alias').symlink_to(root / 'actual', target_is_directory=True)
            except OSError:
                self.skipTest('Symlinks not available')
            with self.assertRaises(ValueError):
                capture_tree(root / 'alias' / 'input')

    def test_reparse_attribute_rejected_even_without_symlink_mode(self):
        for directory in (True, False):
            info = SimpleNamespace(st_mode=stat.S_IFDIR if directory else stat.S_IFREG,
                                   st_nlink=1,
                                   st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
            with self.subTest(directory=directory), patch.object(Path, 'lstat', return_value=info):
                with self.assertRaises(ValueError):
                    safe_stat(Path('synthetic-reparse'), directory=directory)

    def test_hardlinked_file_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'input').mkdir()
            (root / 'external').write_bytes(b'PE-like bytes')
            try:
                os.link(root / 'external', root / 'input' / 'alias')
            except (OSError, NotImplementedError):
                self.skipTest('Hardlinks not available')
            with self.assertRaises(ValueError):
                capture_tree(root / 'input')
            # Equal bytes as independent files are legitimate aliases.
            (root / 'input' / 'alias').unlink()
            (root / 'input' / 'alias').write_bytes(b'PE-like bytes')
            (root / 'input' / 'second').write_bytes(b'PE-like bytes')
            rows = capture_tree(root / 'input')
            self.assertEqual(2, len(rows))
            self.assertEqual(rows[0]['sha256'], rows[1]['sha256'])

    @unittest.skipUnless(hasattr(os, 'mkfifo'), 'No FIFO support')
    def test_special_file_rejected_without_reading(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            os.mkfifo(root / 'fifo')
            with self.assertRaises(ValueError):
                capture_tree(root)

    def test_unrepresented_empty_directory_fails_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'emptydir').mkdir()
            with self.assertRaises(ValueError):
                capture_tree(root)
            (root / 'emptydir').rmdir()
            (root / 'a').write_bytes(b'')
            self.assertEqual([row('a', b'')], capture_tree(root))
            reviewed = encode_ledger(capture_tree(root))
            (root / 'empty-two').mkdir()
            with self.assertRaises(ValueError):
                verify_tree(root, reviewed, ledger_digest(reviewed))
            (root / 'empty-two' / 'nested').mkdir()
            with self.assertRaises(ValueError):
                capture_tree(root)


if __name__ == '__main__':
    unittest.main()
