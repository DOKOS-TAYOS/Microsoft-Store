import hashlib
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import prepare
import review
import probe


class InputTests(unittest.TestCase):
    def test_patch_requires_exact_single_change_and_expected_hash(self):
        old=b'\t-shared -o ../$(LIBDLLNAME) -Wl,--out-implib,../$(IMPLIBNAME) \\\n\t-Wl,--whole-archive ../$(LIBNAME) -Wl,--no-whole-archive $(FEXTRALIB) $(EXTRALIB)\n'
        new=b'\t-shared -o ../$(LIBDLLNAME) -Wl,-gc-sections -Wl,-s -Wl,-Map,output.map \\\n\t-Wl,--whole-archive ../$(LIBNAME) -Wl,--no-whole-archive $(FEXTRALIB) $(EXTRALIB)\n\tdlltool -D $(LIBDLLNAME) -d $(LIBPREFIX).def -l ../$(LIBDLLNAME).a\n'
        with patch.object(prepare,'SOURCE_MAKE_SHA',prepare.sha(old)), patch.object(prepare,'PATCHED_MAKE_SHA',prepare.sha(new)):
            self.assertEqual(prepare.patch_makefile(old),new)
            with self.assertRaises(ValueError):prepare.patch_makefile(old+b'x')
            with self.assertRaises(ValueError):prepare.patch_makefile(new)

    def test_raw_materialization_preserves_git_bytes_not_checkout_filters(self):
        with TemporaryDirectory() as td:
            root=Path(td);repo=root/'repo';repo.mkdir();work=root/'work';work.mkdir()
            def git(*args):
                return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.DEVNULL)
            git('init','-q')
            git('config','user.name','Synthetic test')
            git('config','user.email','synthetic@example.invalid')
            git('config','core.autocrlf','true')
            (repo/'one.txt').write_bytes(b'one\r\ntwo\r\n')
            (repo/'nested').mkdir()
            (repo/'nested'/'two.bin').write_bytes(b'\x00\xff\x01')
            git('add','.')
            git('commit','-qm','synthetic')
            expected=prepare.tree_manifest(repo)
            sha=prepare.materialize_tree(repo,expected,work,work/'source')
            self.assertEqual(len(sha),64)
            self.assertEqual((work/'source'/'one.txt').read_bytes(),git('show','HEAD:one.txt'))
            self.assertEqual((work/'source'/'one.txt').read_bytes(),b'one\ntwo\n')
            self.assertEqual((work/'source'/'nested'/'two.bin').read_bytes(),b'\x00\xff\x01')

    def test_pacman_descriptor_and_version_guard(self):
        fields=prepare.read_desc('%NAME%\nx\n\n%VERSION%\n1-2\n\n%DEPENDS%\na\nb\n')
        self.assertEqual(prepare.scalar(fields,'VERSION'),'1-2')
        self.assertEqual(fields['DEPENDS'],['a','b'])
        with self.assertRaises(ValueError):prepare.read_desc('%NAME%\na\n%NAME%\nb\n')
        with self.assertRaises(ValueError):prepare.scalar(fields,'DEPENDS')
        packages={n:{'version':v} for n,v in prepare.RTOOLS_PACKAGES.items()}
        prepare.verify_package_versions(packages)
        packages[next(iter(packages))]['version']='different'
        with self.assertRaises(ValueError):prepare.verify_package_versions(packages)


class MapTests(unittest.TestCase):
    def test_inclusion_distinct_from_discarded_map_mentions(self):
        text=('Archive member included to satisfy reference by file (symbol)\n\n'
              '/ucrt64/lib/libgfortran.a(a.o)  x.o (a)\n'
              '../libscipy_openblas.a(x.o)  x.o (b)\n'
              'Discarded input sections\n /ucrt64/lib/libgfortran.a(b.o)\n'
              'Memory Configuration\n /ucrt64/lib/libquadmath.a(c.o)\n')
        r=review.parse_map(text)
        self.assertEqual(r['included_pair_count'],2)
        self.assertEqual(r['all_reference_pair_count'],4)
        self.assertEqual(r['quadmath_member_mentions'],1)
        self.assertTrue(r['included_libgfortran'])

    def test_missing_map_sections_fail(self):
        for text in ('garbage','Archive member included to satisfy reference by file (symbol)\nfoo.a(x.o)'):
            with self.assertRaises(ValueError):review.parse_map(text)


class AbiTests(unittest.TestCase):
    def test_all_named_exports_and_exact_required_names(self):
        names={f'scipy_name_{i}':{'ordinal':i+1,'forwarder':None} for i in range(9547)}
        base={'named_exports':names,'normal_imports':[{'dll':'kernel32.dll'}],'delay_imports':[]}
        required=list(names)[:1644]
        self.assertTrue(review.validate_abi(base,base,required)[0])
        copy={**base,'named_exports':dict(names)}
        copy['named_exports'].pop(required[0])
        self.assertFalse(review.validate_abi(base,copy,required)[0])
        self.assertFalse(review.validate_abi(base,{**base,'normal_imports':[{'dll':'extra.dll'}]},required)[0])
        self.assertFalse(review.validate_abi(base,{**base,'delay_imports':[{'dll':'extra.dll'}]},required)[0])
        forwarder=dict(names);forwarder[required[0]]={'ordinal':1,'forwarder':'other.dll'}
        self.assertFalse(review.validate_abi(base,{**base,'named_exports':forwarder},required)[0])

    def test_native_report_must_preserve_exact_results(self):
        a={'exact_requested_module_loaded':True,'lp64_int_bytes':4,'numerical':{'x':[1,2]},
           'dll_sha256':'baseline','config':'A','scope':'synthetic'}
        b={**a,'dll_sha256':'candidate','config':'B'}
        self.assertTrue(probe.compare(a,b)['passed'])
        with self.assertRaises(ValueError):probe.compare(a,{**b,'numerical':{'x':[1,3]}})
        with self.assertRaises(ValueError):probe.compare(a,{**b,'lp64_int_bytes':8})


if __name__=='__main__':unittest.main()
