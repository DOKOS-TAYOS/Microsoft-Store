import copy
import hashlib
import json
import unittest

from final_file_ledger import encode_ledger, ledger_digest
from sbom_aliases import PATH_PROP, native_components, validate_sbom, verify_sbom_artifacts


def row(path, data):
    return {'path': path, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


class SBOMAliasTests(unittest.TestCase):
    def setUp(self):
        self.rows = [row('_internal/a.dll', b'PEfakeA'),
                     row('_internal/pkg/.libs/A.dll', b'PEfakeA'),
                     row('_internal/b.dll', b'PEfakeB'),
                     row('TransTools.exe', b'PEfakeEXE'),
                     row('_internal/data.txt', b'not PE')]
        self.paths = [row['path'] for row in self.rows[:-1]]
        self.group = native_components(self.rows, self.paths)
        self.alias_ref = 'urn:sha256:' + self.rows[0]['sha256']
        refs = [component['bom-ref'] for component in self.group]
        self.sbom = {'bomFormat': 'CycloneDX', 'specVersion': '1.6',
                     'metadata': {'component': {'type': 'application', 'name': 'mock', 'bom-ref': 'app'}},
                     'components': [{'type': 'library', 'name': 'mock-wheel', 'bom-ref': 'wheel'}, *self.group],
                     'dependencies': [{'ref': 'app', 'dependsOn': ['wheel']},
                                      {'ref': 'wheel', 'dependsOn': refs}]}

    def alias(self, sbom):
        return next(c for c in sbom['components'] if c['bom-ref'] == self.alias_ref)

    def must_reject(self, modification):
        sbom = copy.deepcopy(self.sbom)
        modification(sbom)
        with self.assertRaises(ValueError):
            validate_sbom(sbom, self.rows, self.paths)

    def test_grouped_native_components_exact_paths_and_unique_refs(self):
        self.assertEqual(3, len(self.group))
        self.assertEqual(3, len({c['bom-ref'] for c in self.group}))
        component = self.alias(self.sbom)
        self.assertEqual([{'name': PATH_PROP, 'value': '_internal/a.dll'},
                          {'name': PATH_PROP, 'value': '_internal/pkg/.libs/A.dll'}], component['properties'])
        self.assertEqual(self.group, native_components(self.rows[::-1], self.paths[::-1]))
        validate_sbom(self.sbom, self.rows, self.paths)

    def test_duplicate_reference_and_name_only_not_used_as_key(self):
        self.must_reject(lambda s: s['components'].append(copy.deepcopy(s['components'][1])))
        self.must_reject(lambda s: s['components'][0].update({'bom-ref': 'app'}))
        # Distinct component refs can share a human-facing name.
        sbom = copy.deepcopy(self.sbom)
        sbom['components'].append({'type': 'library', 'name': 'mock-wheel', 'bom-ref': 'wheel-2'})
        validate_sbom(sbom, self.rows, self.paths)

    def test_reject_missing_duplicate_or_extraneous_alias(self):
        self.must_reject(lambda s: self.alias(s)['properties'].pop())
        self.must_reject(lambda s: self.alias(s)['properties'].append(copy.deepcopy(self.alias(s)['properties'][0])))
        self.must_reject(lambda s: self.alias(s)['properties'].append({'name': PATH_PROP, 'value': '_internal/data.txt'}))
        self.must_reject(lambda s: self.alias(s)['properties'][0].update({'value': '_internal/A.dll'}))
        self.must_reject(lambda s: self.alias(s)['properties'][0].update({'value': '_internal/../a.dll'}))
        self.must_reject(lambda s: self.alias(s)['properties'][0].update({'value': '_internal/b.dll'}))

    def test_reject_wrong_digest_or_duplicate_sha(self):
        self.must_reject(lambda s: self.alias(s)['hashes'][0].update({'content': '0'*64}))
        self.must_reject(lambda s: self.alias(s)['hashes'].append(copy.deepcopy(self.alias(s)['hashes'][0])))
        self.must_reject(lambda s: self.alias(s).update({'bom-ref': 'alias-incorrect-ref'}))
        self.must_reject(lambda s: self.alias(s).update({'type': 'library'}))
        self.must_reject(lambda s: self.alias(s).update({'properties': []}))

    def test_reject_missing_native_identity(self):
        self.must_reject(lambda s: s['components'].remove(self.alias(s)))

    def test_duplicate_unknown_or_invalid_native_scope(self):
        for values in ([], self.paths + [self.paths[0]], self.paths + ['absent.dll'],
                       self.paths + ['C:/x.dll'], self.paths + ['_internal/A.dll'], None):
            with self.subTest(value=values), self.assertRaises(ValueError):
                native_components(self.rows, values)
        rows = copy.deepcopy(self.rows)
        rows[1]['bytes'] += 1
        with self.assertRaises(ValueError):
            native_components(rows, self.paths)

    def test_reject_unknown_duplicate_dependency_edge(self):
        self.must_reject(lambda s: s['dependencies'][0].update({'ref': 'unknown'}))
        self.must_reject(lambda s: s['dependencies'][0]['dependsOn'].append('unknown'))
        self.must_reject(lambda s: s['dependencies'][0]['dependsOn'].append('wheel'))
        self.must_reject(lambda s: s['dependencies'].append(copy.deepcopy(s['dependencies'][0])))
        self.must_reject(lambda s: s['dependencies'][0].update({'dependsOn': 'wheel'}))

    def test_flat_scope_rejects_nested_services_and_invalid_refs(self):
        self.must_reject(lambda s: s['components'][0].update({'components': [{'bom-ref': 'nested'}]}))
        self.must_reject(lambda s: s.update({'services': [{'bom-ref': 'service'}]}))
        self.must_reject(lambda s: s['components'][0].update({'bom-ref': ''}))
        self.must_reject(lambda s: s['components'][0].update({'bom-ref': ' wheel'}))
        self.must_reject(lambda s: s['components'][0].update({'bom-ref': 'wheel\x00'}))
        self.must_reject(lambda s: s['components'][0].update({'bom-ref': 'wheel\u202e'}))
        self.must_reject(lambda s: s.update({'vulnerabilities': [{'bom-ref': 'app'}]}))
        self.must_reject(lambda s: s['metadata'].update({'tools': {'components': [{'bom-ref': 'app'}]}}))
        self.must_reject(lambda s: s['components'][0].update({'licenses':[{'license':{'bom-ref':'app'}}]}))
        self.must_reject(lambda s: s['metadata'].update({'properties':[{'name':PATH_PROP,'value':'ignored'}]}))
        self.must_reject(lambda s: s['metadata']['component'].update({'type':'library'}))
        self.must_reject(lambda s: s['dependencies'][0]['dependsOn'].append('app'))

    def test_artifact_cross_binding_and_pin(self):
        porta = row('_internal/_sounddevice_data/portaudio-binaries/libportaudio64bit.dll', b'fake')
        rows = [*self.rows, porta]
        paths = [*self.paths, porta['path']]
        inv = {'entry':'TransTools.exe','file_count':len(rows),'pe_count':len(paths),
               'pe_architectures':{'x64':len(paths)}, 'portaudio':{**porta,'machine':'x64'},
               'files':[{**r, **({'machine':'x64'} if r['path'] in paths else {})} for r in rows]}
        sbom = {'bomFormat':'CycloneDX','specVersion':'1.6',
                'metadata':{'component':{'type':'application','name':'fixture','bom-ref':'app'}},
                'components':native_components(rows,paths)}
        payload=encode_ledger(rows)
        iraw=json.dumps(inv).encode(); sraw=json.dumps(sbom).encode()
        def verify(s=sraw,i=iraw,l=payload,s_sha=None,i_sha=None,l_sha=None):
            return verify_sbom_artifacts(
                s,s_sha or ledger_digest(s),l,l_sha or ledger_digest(l),
                i,i_sha or ledger_digest(i))
        result=verify()
        self.assertEqual(len(paths),result['native_paths'])
        self.assertEqual('not_assessed',result['dependency_completeness'])
        for kwargs in ({'s_sha':'0'*64},{'i_sha':'0'*64},{'l_sha':'0'*64},
                       {'s':sraw.replace(b'"bomFormat":',b'"bomFormat":"CycloneDX","bomFormat":',1)},
                       {'i':iraw.replace(b'"entry":',b'"entry":"TransTools.exe","entry":',1)}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                verify(**kwargs)
        # A self-consistent caller-supplied path list that omits an observed PE
        # must not satisfy the artifact gate bound to full independent inventory.
        bad=copy.deepcopy(sbom);bad['components'].pop()
        with self.assertRaises(ValueError):
            verify(s=json.dumps(bad).encode())
        for change in ('wrong entry','machine','file count','foreign path','portaudio'):
            altered=copy.deepcopy(inv)
            if change=='wrong entry':altered['entry']='TransToolsProbe.exe'
            elif change=='machine':altered['files'][0]['machine']='x86'
            elif change=='file count':altered['file_count']-=1
            elif change=='foreign path':altered['files'][0]['path']='other.dll'
            else:altered['portaudio']['bytes']+=1
            with self.subTest(change=change),self.assertRaises(ValueError):
                verify(i=json.dumps(altered).encode())


if __name__ == '__main__':
    unittest.main()
