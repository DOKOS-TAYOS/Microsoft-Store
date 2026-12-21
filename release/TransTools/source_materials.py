"""Dormant private material retention verifier (not a legal/compliance gate).

The caller supplies separately reviewed manifest and final frozen-ledger digests.
No candidate generation, packaging, source offer, or installation is performed.
Use only in a closed non-concurrent private workspace.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Any

from final_file_ledger import (
    MAX_FILES, MAX_LEDGER_BYTES, SHA256, canonical_rows, capture_tree, encode_ledger,
    ledger_digest, relative_path, safe_stat, unique_json,
)

SCHEMA = 'tt-private-source-materials-v1'
MATERIAL_KINDS = {
    'source_archive', 'source_manifest', 'source_file', 'patch',
    'build_recipe', 'build_configuration', 'build_input', 'build_evidence',
    'toolchain_reference', 'relink_material', 'review_record',
}
DISPOSITIONS = {'reviewed', 'unresolved', 'unsupported'}
DECISION_ID = re.compile(r'[a-z0-9][a-z0-9._:-]{0,255}\Z')


def _digest(value: Any, label: str) -> str:
    if type(value) is not str or not SHA256.fullmatch(value):
        raise ValueError(f'Invalid {label} SHA-256')
    return value


def _decision_id(value: Any) -> str:
    if type(value) is not str or not DECISION_ID.fullmatch(value):
        raise ValueError('Invalid decision ID')
    return value


def _reference(value: Any) -> str:
    if (type(value) is not str or not value or value.strip() != value
            or len(value) > 2048 or unicodedata.normalize('NFC', value) != value
            or any(unicodedata.category(c).startswith('C') for c in value)):
        raise ValueError('Invalid explicit review reference')
    return value


def _disposition(value: Any) -> str:
    if type(value) is not str or value not in DISPOSITIONS:
        raise ValueError('Invalid decision disposition')
    return value


def canonical_manifest(value: Any) -> dict[str, Any]:
    """Strict schema; every retained file has explicit decision attribution.

    This is a closure manifest, not an automatic determination of which source,
    records or relink inputs a publisher is obligated to retain/distribute.
    """
    if (type(value) is not dict or set(value) != {
        'schema', 'candidate_ledger_sha256', 'decisions', 'materials'
    } or value['schema'] != SCHEMA):
        raise ValueError('Invalid source material manifest schema')
    candidate = _digest(value['candidate_ledger_sha256'], 'candidate ledger')
    decisions, materials = value['decisions'], value['materials']
    if (type(decisions) is not list or not 1 <= len(decisions) <= MAX_FILES
            or type(materials) is not list or not 1 <= len(materials) <= MAX_FILES):
        raise ValueError('Invalid material/decision count')

    decision_rows = {}
    for row in decisions:
        if type(row) is not dict or set(row) != {
            'decision_id', 'disposition', 'review_ref', 'record_path'
        }:
            raise ValueError('Invalid decision schema')
        did = _decision_id(row['decision_id'])
        if did in decision_rows:
            raise ValueError('Duplicate decision ID')
        decision_rows[did] = {
            'decision_id': did,
            'disposition': _disposition(row['disposition']),
            'review_ref': _reference(row['review_ref']),
            'record_path': relative_path(row['record_path']),
        }

    material_rows = []
    file_rows = []
    non_record_decisions = set()
    record_decisions = {}
    for row in materials:
        if type(row) is not dict or set(row) != {
            'path', 'bytes', 'sha256', 'kind', 'decision_ids'
        }:
            raise ValueError('Invalid material row schema')
        kind = row['kind']
        if type(kind) is not str or kind not in MATERIAL_KINDS:
            raise ValueError('Invalid material kind')
        path = relative_path(row['path'])
        file_row = {k: row[k] for k in ('path', 'bytes', 'sha256')}
        file_rows.append(file_row)
        ids = row['decision_ids']
        if type(ids) is not list or not 1 <= len(ids) <= len(decision_rows):
            raise ValueError('Material requires explicit decision attribution')
        normalized = [_decision_id(did) for did in ids]
        if len(set(normalized)) != len(normalized) or not set(normalized) <= set(decision_rows):
            raise ValueError('Duplicate or unknown material decision ID')
        if kind == 'review_record':
            if type(row['bytes']) is not int or row['bytes'] <= 0:
                raise ValueError('Review record must contain material')
            record_decisions[path] = set(normalized)
        else:
            if type(row['bytes']) is not int or row['bytes'] <= 0:
                raise ValueError('Archive/recipe/evidence material must be nonempty')
            non_record_decisions.update(normalized)
        material_rows.append({**file_row, 'kind': kind, 'decision_ids': sorted(normalized)})

    # Includes exact Windows-safe paths, leaf/ancestor case collision checks,
    # size/hash validation and duplicate detection, shared with the payload ledger.
    canonical_rows(file_rows)
    expected_records: dict[str, set[str]] = {}
    for did, row in decision_rows.items():
        expected_records.setdefault(row['record_path'], set()).add(did)
    if expected_records != record_decisions:
        raise ValueError('Each decision needs its exact retained review-record attribution')
    if non_record_decisions != set(decision_rows):
        raise ValueError('Each decision must relate to retained non-record material')
    return {
        'schema': SCHEMA, 'candidate_ledger_sha256': candidate,
        'decisions': sorted(decision_rows.values(), key=lambda row: row['decision_id']),
        'materials': sorted(material_rows, key=lambda row: row['path']),
    }


def encode_manifest(value: Any) -> bytes:
    raw = (json.dumps(canonical_manifest(value), sort_keys=True, ensure_ascii=False,
                      separators=(',', ':'), allow_nan=False) + '\n').encode('utf-8')
    if len(raw) > MAX_LEDGER_BYTES:
        raise ValueError('Source material manifest exceeds bounds')
    return raw


def read_manifest(raw: bytes, trusted_sha256: str) -> dict[str, Any]:
    trusted = _digest(trusted_sha256, 'trusted manifest')
    if type(raw) is not bytes or len(raw) > MAX_LEDGER_BYTES or ledger_digest(raw) != trusted:
        raise ValueError('Source material manifest identity differs or exceeds bounds')
    value = json.loads(raw.decode('utf-8'), object_pairs_hook=unique_json)
    result = canonical_manifest(value)
    if raw != encode_manifest(result):
        raise ValueError('Source material manifest is not canonical')
    return result


def _directory_paths(root: Path) -> set[str]:
    root = Path(root).absolute()
    result: set[str] = set()
    # capture_tree already verifies ancestor paths and rejects links/reparse
    # points. Check again while walking to reject undeclared empty directories.
    def fail(error: OSError) -> None:
        raise error

    for directory, names, files in os.walk(root, followlinks=False, onerror=fail):
        current = Path(directory)
        safe_stat(current, directory=True)
        for name in names:
            child = current / name
            safe_stat(child, directory=True)
            result.add(relative_path(child.relative_to(root).as_posix()))
        for name in files:
            safe_stat(current / name, directory=False)
    return result


def _expected_directories(rows: list[dict[str, Any]]) -> set[str]:
    result = set()
    for row in rows:
        parts = row['path'].split('/')
        result.update('/'.join(parts[:i]) for i in range(1, len(parts)))
    return result


def verify_source_materials(root: Path, manifest_raw: bytes, trusted_manifest_sha256: str,
                            expected_candidate_sha256: str) -> dict[str, Any]:
    """Verify exact retained private material roster against reviewed pins.

    `expected_candidate_sha256` is the canonical frozen file-ledger SHA-256,
    independently verified by the caller against the actual candidate, not an
    MSIX hash or a value inferred from this manifest. Reviewed dispositions and
    references are evidence fields only; this gate cannot authenticate the
    reviewer, determine correctness/legal sufficiency or publish materials.
    The caller must enforce separate private/app roots (see helper below).
    """
    manifest = read_manifest(manifest_raw, trusted_manifest_sha256)
    if manifest['candidate_ledger_sha256'] != _digest(expected_candidate_sha256, 'expected candidate ledger'):
        raise ValueError('Source retention manifest is bound to another candidate')
    blockers = [d['decision_id'] for d in manifest['decisions'] if d['disposition'] != 'reviewed']
    if blockers:
        raise ValueError('Unresolved/unsupported source decisions: ' + ', '.join(blockers))
    expected = canonical_rows([
        {k: row[k] for k in ('path', 'bytes', 'sha256')} for row in manifest['materials']
    ])
    if capture_tree(root) != expected or _directory_paths(root) != _expected_directories(expected):
        raise ValueError('Actual private material tree differs from the exact reviewed roster')
    return {
        'source_material_manifest_sha256': trusted_manifest_sha256,
        'candidate_ledger_sha256': expected_candidate_sha256,
        'material_count': len(expected),
        'reviewed_decision_ids': [row['decision_id'] for row in manifest['decisions']],
        'private_materials_only': True,
        'scope': 'Exact private material retention and reference binding only; no legal or release approval.',
    }


def _root_chain(path: Path) -> tuple[Path, ...]:
    path = Path(path)
    if '..' in path.parts:
        raise ValueError('Root path contains parent traversal')
    path = path.absolute()
    chain = (path, *path.parents)
    for ancestor in reversed(chain):
        safe_stat(ancestor, directory=True)
    return chain


def verify_private_payload_separation(private_root: Path, payload_root: Path) -> None:
    """Require disjoint existing roots, including same-file/ancestor aliases.

    Call with the real private-material and app-candidate roots before either is
    traversed by a release preparation pipeline. Root separation is not a
    content scan: the independently verified payload ledger still must exclude
    private paths and inappropriate copied bytes. Do not copy private files
    into app staging; actual notice delivery is a separate reviewed input.
    """
    private, payload = _root_chain(private_root), _root_chain(payload_root)
    if (any(os.path.samefile(private[0], parent) for parent in payload)
            or any(os.path.samefile(payload[0], parent) for parent in private)):
        raise ValueError('Private source materials and app payload roots overlap')


def verify_no_private_material_in_payload(manifest: Any, verified_payload_rows: Any) -> None:
    """Reject exact private bytes copied anywhere in the pinned app ledger.

    Call only after both physical trees and independently trusted digests have
    been verified. This is an exact byte-identity overlap check, not an archive,
    transformed-content or privacy scan. Public notice-delivery files belong
    in the separate notice gate, not in this private-only material roster.
    """
    reviewed = canonical_manifest(manifest)
    payload = canonical_rows(verified_payload_rows)
    if ledger_digest(encode_ledger(payload)) != reviewed['candidate_ledger_sha256']:
        raise ValueError('Payload ledger differs from source material candidate binding')
    identities = {(row['bytes'], row['sha256']) for row in reviewed['materials']}
    overlap = [row['path'] for row in payload if (row['bytes'], row['sha256']) in identities]
    if overlap:
        raise ValueError('Private material bytes appear in app payload: ' + ', '.join(overlap[:10]))
