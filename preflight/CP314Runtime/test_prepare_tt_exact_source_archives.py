"""Local disposable Git fixtures; no real source checkout or build."""
import hashlib
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest

from prepare_tt_exact_source_archives import git_blob, safe_name, tree_rows, write_archive, readback


def run(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args]).decode().strip()


class ExactSourceArchiveTest(unittest.TestCase):
    def test_raw_blobs_not_crlf_worktree(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)/'repo'; root.mkdir()
            run(root, 'init', '-q'); run(root, 'config', 'user.email', 'fixture@example.invalid'); run(root, 'config', 'user.name', 'Fixture')
            run(root, 'config', 'core.autocrlf', 'true')
            (root/'file.yml').write_bytes(b'first\r\nsecond\r\n')
            run(root, 'add', 'file.yml'); run(root, 'commit', '-qm', 'Fixture')
            commit, tree = run(root, 'rev-parse', 'HEAD'), run(root, 'rev-parse', 'HEAD^{tree}')
            rows, links = tree_rows(root, commit, tree)
            self.assertEqual(links, [])
            self.assertEqual(rows[0][1], git_blob(b'first\nsecond\n'))
            out = Path(temp)/'source.tar'; info = write_archive(root, rows, out)
            with tarfile.open(out) as tar:
                self.assertEqual(tar.extractfile('file.yml').read(), b'first\nsecond\n')
            self.assertEqual((root/'file.yml').read_bytes(), b'first\r\nsecond\r\n')
            self.assertEqual(info['sha256'], hashlib.sha256(out.read_bytes()).hexdigest())
            with self.assertRaises(FileExistsError):
                write_archive(root, rows, out)
            with self.assertRaisesRegex(ValueError, 'Pinned Git tree'):
                tree_rows(root, commit, '0'*40)

    def test_only_exact_gitlink_recorded(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)/'repo'; root.mkdir()
            run(root, 'init', '-q'); run(root, 'config', 'user.email', 'fixture@example.invalid'); run(root, 'config', 'user.name', 'Fixture')
            (root/'recipe.txt').write_text('recipe', encoding='utf-8'); run(root, 'add', '.'); run(root, 'commit', '-qm', 'initial')
            pinned = run(root, 'rev-parse', 'HEAD')
            run(root, 'update-index', '--add', '--cacheinfo', '160000,'+pinned+',OpenBLAS')
            run(root, 'commit', '-qm', 'gitlink')
            commit, tree = run(root, 'rev-parse', 'HEAD'), run(root, 'rev-parse', 'HEAD^{tree}')
            with self.assertRaisesRegex(ValueError, 'Unreviewed Git submodule'):
                tree_rows(root, commit, tree)
            rows, links = tree_rows(root, commit, tree, pinned)
            self.assertEqual(links, [{'path':'OpenBLAS','commit':pinned}]); self.assertEqual(len(rows),1)

    def test_unsafe_paths_refused(self):
        for path in ('../escape', '/absolute', 'x/.git/config', 'a\\b', 'a/../b', 'nul.txt', 'x/evil:ads'):
            with self.subTest(path=path), self.assertRaises(ValueError):
                safe_name(path)

    def test_readback_refuses_wrong_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            file = Path(temp)/'archive.tar'
            source = Path(temp)/'test.txt'; source.write_bytes(b'wrong')
            with tarfile.open(file, 'w:') as tar:
                tar.add(source, arcname='test.txt')
            with self.assertRaisesRegex(ValueError, 'TAR blob differs'):
                readback(file, [('test.txt', git_blob(b'right'), source.stat().st_mode & 0o777)])


if __name__ == '__main__':
    unittest.main()
