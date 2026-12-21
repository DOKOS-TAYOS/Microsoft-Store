import base64
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import stage_crt as s
import crt_runtime_probe as p
import compare_crt_probe as c
import stage_ucrt as u


class StageTests(unittest.TestCase):
    def test_inventory_compare_case_insensitive_and_exact(self):
        a={'files':[{'path':'_internal/A.dll','sha256':'a','bytes':1,'machine':'x64'},{'path':'old.dll','sha256':'b','bytes':2}]}
        b={'files':[{'path':'_internal/a.DLL','sha256':'c','bytes':1,'machine':'x64'}]}
        self.assertEqual(len(s.compare(a,b)['changed']),1);self.assertEqual(len(s.compare(a,b)['removed']),1);self.assertFalse(s.compare(a,b)['added'])

    def test_alias_descriptor_requires_one_normal_import(self):
        alias=next(iter(s.ALIASES));r={'path':'x','imports':[{'name':alias,'type':'normal'}]}
        self.assertEqual(s.alias_consumers([r]),{'x':alias})
        for rows in [[{**r,'imports':[{'name':alias,'type':'delay'}]}],[r,r]]:
            with self.assertRaises(ValueError):s.alias_consumers(rows)

    def test_binary_alias_detection_ascii_and_wide(self):
        a=next(iter(s.ALIASES));self.assertEqual(s.alias_hits(a.upper().encode('ascii')),[a]);self.assertEqual(s.alias_hits(a.encode('utf-16le')),[a]);self.assertFalse(s.alias_hits(b'msvcp140.dll'))

    def test_historical_record_exact_row_only(self):
        alias=next(iter(s.ALIASES));member='llvmlite.libs/'+alias;key='_internal/'+member;sha='ab'*32;h='sha256='+base64.urlsafe_b64encode(bytes.fromhex(sha)).decode().rstrip('=');name='_internal/llvmlite-0.50.0.dist-info/RECORD';data=f'{member},{h},7\n'.encode();providers={key:{'sha256':sha,'bytes':7}}
        self.assertEqual(s.record_rows(name,data,providers),[member])
        for path,raw in [(name,data.replace(b',7',b',8')),('_internal/unknown.txt',data),(name,data.replace(b'llvmlite.libs',b'other.libs'))]:
            with self.assertRaises(ValueError):s.record_rows(path,raw,providers)

    def test_compare_detects_removed_added_and_unchanged(self):
        a={'files':[{'path':'a','sha256':'1','bytes':2}]};b={'files':[{'path':'b','sha256':'1','bytes':2}]}
        self.assertEqual(len(s.compare(a,b)['removed']),1);self.assertEqual(len(s.compare(a,b)['added']),1);self.assertFalse(any(s.compare(a,a).values()))


class ModuleTests(unittest.TestCase):
    def rows(self):
        return [{'name':n,'sha256':h,'location':'payload','path':f'_internal/{n}'} for n,h in p.EXPECTED.items()]+[{'name':'ucrtbase.dll','sha256':'0'*64,'location':'System32','path':'ucrtbase.dll'}]

    def test_exact_modules_and_nested_copy_allowed(self):
        rows=self.rows();rows.append({'name':'msvcp140.dll','sha256':p.EXPECTED['msvcp140.dll'],'location':'payload','path':'_internal/sklearn/.libs/MSVCP140.dll'});p.validate_candidate_modules(rows)

    def test_wrong_path_bytes_missing_duplicate_alias_and_tbb(self):
        for index,change in [(0,{'location':'System32'}),(1,{'sha256':'x'}),(2,{'path':'else.dll'})]:
            rows=self.rows();rows[index].update(change)
            with self.assertRaises(RuntimeError):p.validate_candidate_modules(rows)
        for extra in [p.ALIASES[0],'tbb12.dll']:
            with self.assertRaises(RuntimeError):p.validate_candidate_modules(self.rows()+[{'name':extra}])
        with self.assertRaises(RuntimeError):p.validate_candidate_modules(self.rows()[1:])

    def dual_rows(self):
        return self.rows()+[{'name':'ucrtbase.dll','location':'payload','path':'_internal/ucrtbase.dll','sha256':p.PAYLOAD_UCRT}]

    def test_dual_ucrt_continuity_then_single_current_system_copy(self):
        dual=self.dual_rows();p.validate_ucrt_transition(dual,dual,pruned=False)
        p.validate_ucrt_transition(dual,self.rows(),pruned=True)
        for before,after,pruned in [(dual,self.rows(),False),(dual,dual,True),(self.rows(),self.rows(),True),
                                    (dual,[{**r,'sha256':'wrong'} if r['location']=='System32' else r for r in self.rows()],True)]:
            with self.assertRaises(RuntimeError):p.validate_ucrt_transition(before,after,pruned=pruned)

    def test_pruned_stage_rejects_api_set_external_path(self):
        api={'name':'api-ms-win-crt-math-l1-1-0.dll','location':'external','path':'api-ms-win-crt-math-l1-1-0.dll','sha256':'x'}
        with self.assertRaises(RuntimeError):p.validate_ucrt_transition(self.dual_rows(),self.rows()+[api],pruned=True)

    def test_probe_comparison_preserves_prior_and_numeric(self):
        common={'microphone_opened':False,'installed_app':False,'pitch':220,'portaudio_path':'rootA'}
        base={**common,'crt_probe':{'mode':'baseline','host_windows_version':[10,0,26100],'numeric':{'x':[1]},'loaded_runtime_modules':self.dual_rows()}}
        after={**common,'portaudio_path':'rootB','crt_probe':{'mode':'candidate','host_windows_version':[10,0,26100],'numeric':{'x':[1]},'loaded_runtime_modules':self.dual_rows()}}
        self.assertTrue(c.compare(base,after)['passed'])
        pruned={**after,'crt_probe':{**after['crt_probe'],'mode':'ucrt-pruned','loaded_runtime_modules':self.rows()}}
        self.assertTrue(c.compare(after,pruned,pruned=True)['passed'])
        for changed in [{**after,'pitch':221},{**after,'crt_probe':{**after['crt_probe'],'numeric':{'x':[2]}}}]:
            with self.assertRaises(ValueError):c.compare(base,changed)


class UcrtInventoryTests(unittest.TestCase):
    def test_exact_record_paths_bytes_and_no_extras(self):
        rows=[{'path':f'_internal/api-ms-win-crt-test-{i}.dll','sha256':'a'*64,'bytes':1,'machine':'x64'} for i in range(43)]
        rows.append({'path':'_internal/ucrtbase.dll','sha256':'b'*64,'bytes':2,'machine':'x64'})
        summary={x:{'former_50_actual_pe_paths':rows} for x in ('app','probe')}
        expected=u.reviewed_removals(summary)
        u.verify_removals({'files':rows},expected)
        for changed in [rows[:-1],rows+[{**rows[0],'path':'extra/'+rows[0]['path']}],[{**rows[0],'sha256':'changed'}]+rows[1:]]:
            with self.assertRaises(ValueError):u.verify_removals({'files':changed},expected)


if __name__=='__main__':unittest.main()
