"""Synthetic portable tests only; no actual product/candidate/approval pins."""
import copy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

from final_file_ledger import capture_tree, encode_ledger, ledger_digest
from source_materials import (
    SCHEMA, encode_manifest, read_manifest, verify_source_materials,
    verify_private_payload_separation, verify_no_private_material_in_payload,
)


def row(path, data, kind, ids):
    return {'path': path, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
            'kind': kind, 'decision_ids': ids}


class SourceMaterialsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        base = Path(self.temp.name)
        self.private = base / 'private'; self.private.mkdir()
        self.payload = base / 'app'; self.payload.mkdir()
        (self.payload / 'app.exe').write_bytes(b'synthetic app bytes only')
        self.payload_rows = capture_tree(self.payload)
        self.candidate = ledger_digest(encode_ledger(self.payload_rows))
        self.files = {
            'source/libsndfile.tar': b'synthetic archival source bytes only',
            'source/mat4.patch': b'synthetic reviewed patch',
            'review/source.txt': b'synthetic recorded technical decision',
        }
        for p, data in self.files.items():
            dest = self.private / p; dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(data)
        self.plan = {
            'schema': SCHEMA, 'candidate_ledger_sha256': self.candidate,
            'decisions': [{'decision_id': 'libsndfile-source', 'disposition': 'reviewed',
                           'review_ref': 'synthetic-review#source-retention', 'record_path': 'review/source.txt'}],
            'materials': [row(path, data, kind, ['libsndfile-source']) for (path, data), kind in
                          zip(self.files.items(), ['source_archive', 'patch', 'review_record'])],
        }

    def tearDown(self):
        self.temp.cleanup()

    def verify(self, plan=None, candidate=None, digest=None):
        raw = encode_manifest(self.plan if plan is None else plan)
        return verify_source_materials(self.private, raw, digest or ledger_digest(raw),
                                       candidate or self.candidate)

    def test_exact_manifest_and_private_root(self):
        outcome = self.verify()
        self.assertEqual(outcome['material_count'], 3)
        self.assertEqual(outcome['candidate_ledger_sha256'], self.candidate)
        self.assertEqual(outcome['reviewed_decision_ids'], ['libsndfile-source'])
        self.assertIn('no legal or release approval', outcome['scope'])
        verify_private_payload_separation(self.private, self.payload)
        verify_no_private_material_in_payload(self.plan, self.payload_rows)

    def test_manifest_order_canonical(self):
        altered=copy.deepcopy(self.plan); altered['materials'].reverse()
        self.assertEqual(encode_manifest(altered), encode_manifest(self.plan))

    def test_wrong_trusted_manifest_digest(self):
        with self.assertRaisesRegex(ValueError, 'manifest identity'):
            self.verify(digest='0'*64)

    def test_candidate_binding(self):
        with self.assertRaisesRegex(ValueError, 'another candidate'):
            self.verify(candidate='0'*64)
        with self.assertRaisesRegex(ValueError, 'expected candidate ledger SHA-256'):
            self.verify(candidate='malformed')

    def test_unresolved_or_unsupported_decision_stops_gate(self):
        for status in ('unresolved','unsupported'):
            altered=copy.deepcopy(self.plan); altered['decisions'][0]['disposition']=status
            with self.subTest(status=status),self.assertRaisesRegex(ValueError,'Unresolved/unsupported'):
                self.verify(plan=altered)

    def test_missing_or_unreferenced_decision_record(self):
        altered=copy.deepcopy(self.plan); altered['decisions'][0]['record_path']='review/absent.txt'
        with self.assertRaisesRegex(ValueError,'review-record attribution'):
            encode_manifest(altered)
        altered=copy.deepcopy(self.plan); altered['materials'][-1]['kind']='build_evidence'
        with self.assertRaisesRegex(ValueError,'review-record attribution'):
            encode_manifest(altered)

    def test_review_record_without_material_rejected(self):
        altered=copy.deepcopy(self.plan); altered['materials']=altered['materials'][-1:]
        with self.assertRaisesRegex(ValueError,'non-record material'):
            encode_manifest(altered)

    def test_unknown_and_duplicate_decision_ids(self):
        altered=copy.deepcopy(self.plan); altered['materials'][0]['decision_ids']=['unknown']
        with self.assertRaisesRegex(ValueError,'unknown material decision ID'):
            encode_manifest(altered)
        altered=copy.deepcopy(self.plan); altered['decisions']+=altered['decisions']
        with self.assertRaisesRegex(ValueError,'Duplicate decision ID'):
            encode_manifest(altered)

    def test_malformed_reference_and_kind(self):
        for ref in ('', ' ', 'x\n', 'x\x00'):
            altered=copy.deepcopy(self.plan);altered['decisions'][0]['review_ref']=ref
            with self.subTest(ref=ref),self.assertRaisesRegex(ValueError,'review reference'):
                encode_manifest(altered)
        altered=copy.deepcopy(self.plan); altered['materials'][0]['kind']='legal_approval'
        with self.assertRaisesRegex(ValueError,'material kind'):
            encode_manifest(altered)

    def test_two_decisions_can_share_explicit_record(self):
        plan=copy.deepcopy(self.plan);plan['decisions'].append({'decision_id':'patch-record','disposition':'reviewed','review_ref':'synthetic#patch','record_path':'review/source.txt'});plan['materials'][1]['decision_ids'].append('patch-record');plan['materials'][2]['decision_ids'].append('patch-record')
        self.assertEqual(self.verify(plan=plan)['reviewed_decision_ids'],['libsndfile-source','patch-record'])
        plan['materials'][2]['decision_ids'].pop()
        with self.assertRaisesRegex(ValueError,'review-record attribution'):
            encode_manifest(plan)

    def test_extra_missing_changed_file_and_empty_directory(self):
        extra=self.private/'extra.txt';extra.write_bytes(b'not in reviewed manifest')
        with self.assertRaisesRegex(ValueError,'exact reviewed roster'):self.verify()
        extra.unlink();empty=self.private/'extra-empty';empty.mkdir()
        with self.assertRaisesRegex(ValueError,'Unrepresented empty directory'):self.verify()
        empty.rmdir();changed=self.private/'source/mat4.patch';changed.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'exact reviewed roster'):self.verify()
        changed.unlink()
        with self.assertRaisesRegex(ValueError,'exact reviewed roster'):self.verify()

    def test_decision_record_actual_bytes_are_pinned(self):
        (self.private/'review/source.txt').write_bytes(b'new self-asserted approval')
        with self.assertRaisesRegex(ValueError,'exact reviewed roster'):self.verify()

    def test_empty_material_rejected(self):
        altered=copy.deepcopy(self.plan);altered['materials'][0]['bytes']=0
        with self.assertRaisesRegex(ValueError,'nonempty'):encode_manifest(altered)

    def test_path_unsafe_duplicate_and_case_alias(self):
        for bad in ('../escape', 'source\\path', '/abs', 'source/CON.txt', 'source//a'):
            altered=copy.deepcopy(self.plan);altered['materials'][0]['path']=bad
            with self.subTest(path=bad),self.assertRaises(ValueError):encode_manifest(altered)
        for bad in ('source/libsndfile.tar','Source/libsndfile.tar','source/LIBSNDFILE.tar','source/mat4.patch/file'):
            altered=copy.deepcopy(self.plan);r=copy.deepcopy(altered['materials'][0]);r['path']=bad;altered['materials'].append(r)
            with self.subTest(path=bad),self.assertRaises(ValueError):encode_manifest(altered)

    def test_noncanonical_and_duplicate_json_key_rejected(self):
        raw=json.dumps(self.plan,indent=2).encode()
        with self.assertRaisesRegex(ValueError,'not canonical'):read_manifest(raw,ledger_digest(raw))
        raw=encode_manifest(self.plan).replace(b'"schema":',b'"schema":"duplicate","schema":',1)
        with self.assertRaisesRegex(ValueError,'Duplicate JSON key'):read_manifest(raw,ledger_digest(raw))

    def test_symlink_and_hardlink_rejected(self):
        p=self.private/'link'
        try:p.symlink_to(self.payload/'app.exe')
        except (OSError,NotImplementedError):self.skipTest('No symlink support')
        with self.assertRaises(ValueError):self.verify()
        p.unlink()
        try:os.link(self.private/'source/mat4.patch',p)
        except (OSError,NotImplementedError):self.skipTest('No hardlink support')
        with self.assertRaises(ValueError):self.verify()

    def test_physical_payload_roots_overlap(self):
        nested=self.private/'nested';nested.mkdir()
        with self.assertRaisesRegex(ValueError,'roots overlap'):verify_private_payload_separation(self.private,nested)
        with self.assertRaisesRegex(ValueError,'roots overlap'):verify_private_payload_separation(nested,self.private)
        with self.assertRaisesRegex(ValueError,'roots overlap'):verify_private_payload_separation(self.private,self.private)

    def test_linked_root_rejected(self):
        linked=self.private.parent/'alias'
        try:linked.symlink_to(self.payload, target_is_directory=True)
        except (OSError,NotImplementedError):self.skipTest('No symlink support')
        with self.assertRaises(ValueError):verify_private_payload_separation(self.private,linked)

    def test_payload_copied_private_bytes_even_under_new_name(self):
        target=self.payload/'renamed.dat';target.write_bytes(self.files['source/libsndfile.tar'])
        rows=capture_tree(self.payload);plan=copy.deepcopy(self.plan);plan['candidate_ledger_sha256']=ledger_digest(encode_ledger(rows))
        with self.assertRaisesRegex(ValueError,'Private material bytes appear'):
            verify_no_private_material_in_payload(plan,rows)
        with self.assertRaisesRegex(ValueError,'Payload ledger differs'):
            verify_no_private_material_in_payload(self.plan,rows)


if __name__ == '__main__':
    unittest.main()
