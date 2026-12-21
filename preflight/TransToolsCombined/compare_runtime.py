"""Fail-closed paired comparison of the normalized and combined synthetic probes."""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import sys

from combined_probe import PCM_GOLDEN

REPLACED = {'libsndfile', 'openblas_lp64'}
UNCHANGED = {'openblas_ilp64', 'portaudio'}
MODULES = REPLACED | UNCHANGED
PRIOR_FIELDS = {'mode', 'resource_git_blobs', 'tcl_version', 'portaudio_name',
                'portaudio_path', 'portaudio_sha256', 'loaded_portaudio_modules',
                'microphone_opened', 'numba_parallel_backend_initialized',
                'numba_threading_backend', 'synthetic_pitch_hz', 'synthetic_rms',
                'exports', 'dpapi_same_user_reopen', 'installed_app', 'crt_probe'}


def require(ok: bool, message: str) -> None:
    if not ok:
        raise ValueError(message)


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8'))


def check_crt(report: dict, validator, api_rows, ucrt_rows) -> None:
    require(report['mode'] == 'ucrt-pruned' and report['real_microphone_opened'] is False,
            'Unexpected CRT probe scope')
    rows = report['loaded_runtime_modules']
    validator(rows)
    ucrt = ucrt_rows(rows)
    require(len(ucrt) == 1 and ucrt[0][:2] == ('System32', 'ucrtbase.dll'),
            'Expected sole System32 UCRT')
    require(all(row[1] == 'System32' for row in api_rows(rows)), 'Unexpected API-set location')


def compare(base: dict, candidate: dict, baseline_expected: dict, candidate_expected: dict,
            *, validator, api_rows, ucrt_rows) -> dict:
    reports = {'baseline': base, 'candidate': candidate}
    expectations = {'baseline': baseline_expected, 'candidate': candidate_expected}
    for role, report in reports.items():
        require(set(report) == PRIOR_FIELDS | {'combined_native'}, 'Unexpected report schema')
        native = report['combined_native']
        require(native['role'] == role and report['mode'] == 'frozen-diagnostic', 'Unexpected role/mode')
        for field in ('microphone_opened', 'installed_app'):
            require(report[field] is False and native[field] is False, 'Unexpected scope')
        require(report['dpapi_same_user_reopen'] is True and
                report['numba_parallel_backend_initialized'] is False and
                report['numba_threading_backend'] is None, 'DPAPI or Numba invariant changed')
        require(report['exports'] == ['csv', 'xlsx', 'pdf', 'png'], 'Export coverage changed')
        expected = expectations[role]
        require(set(expected) == {'modules'} and set(expected['modules']) == MODULES and
                set(native['modules']) == MODULES, 'Module roster mismatch')
        for key in MODULES:
            require(native['modules'][key] == {**expected['modules'][key], 'loaded': True},
                    f'{role}/{key}: actual load differs from staged identity')
        port = expected['modules']['portaudio']
        rel = PurePosixPath(port['path'])
        require(report['portaudio_path'] == port['path'] and
                report['portaudio_name'] == rel.name and report['portaudio_sha256'] == port['sha256'] and
                report['loaded_portaudio_modules'] == [rel.name], 'Prior PortAudio identity differs')
        check_crt(report['crt_probe'], validator, api_rows, ucrt_rows)
        synth = native['synthetic']
        require(synth['scipy_blas_dgemm'] == [[2., 0.], [0., 4.]] and
                synth['scipy_lapack_dgesv'] == [2., 3.] and synth['numpy_ilp64_svd'] == [4., 2.] and
                synth['soundfile_roundtrip_int16'] == [-16384, 0, 16384], 'Numeric native exercise differs')
        require(set(synth['wav_fixtures']) == set(PCM_GOLDEN), 'Unexpected WAV fixture roster')
        for name, row in synth['wav_fixtures'].items():
            memory = {k:v for k,v in row.items() if k != 'file'}
            require(memory == row['file'], f'{role}/{name}: WAV memory/file result differs')
            require((memory['pcm_sha256'], memory['container_sha256']) == PCM_GOLDEN[name][role],
                    f'{role}/{name}: WAV digest differs from reviewed fixture')
            require(memory['channels'] == 1 and memory['sample_width'] == 2 and memory['pcm_bytes'] == 2 * memory['frames'],
                    'Unexpected PCM format')
    modules_a = base['combined_native']['modules']
    modules_b = candidate['combined_native']['modules']
    for key in MODULES:
        require(modules_a[key]['path'] == modules_b[key]['path'], 'Unexpected module path change')
        require((modules_a[key]['sha256'] != modules_b[key]['sha256']) == (key in REPLACED),
                f'Unexpected identity transition: {key}')
        if key in UNCHANGED:
            require(modules_a[key] == modules_b[key], 'Unchanged module drift')
    ignore = {'combined_native'}
    require({k:v for k,v in base.items() if k not in ignore} ==
            {k:v for k,v in candidate.items() if k not in ignore},
            'Prior frozen smoke/CRT results changed (normalized relative PortAudio path)')
    a, b = [reports[role]['combined_native']['synthetic'] for role in reports]
    require({k:v for k,v in a.items() if k != 'wav_fixtures'} ==
            {k:v for k,v in b.items() if k != 'wav_fixtures'}, 'Native numeric results changed')
    for name in PCM_GOLDEN:
        exclude = {'pcm_sha256', 'container_sha256', 'file'}
        require({k:v for k,v in a['wav_fixtures'][name].items() if k not in exclude} ==
                {k:v for k,v in b['wav_fixtures'][name].items() if k not in exclude},
                f'{name}: WAV metadata or length changed')
    return {'passed': True, 'same_prior_smoke_and_crt_with_normalized_path': True,
            'both_loaded_modules_match_fresh_staged_bytes': True,
            'replaced_modules': sorted(REPLACED), 'unchanged_modules': sorted(UNCHANGED),
            'baseline_modules': modules_a, 'candidate_modules': modules_b,
            'numeric_exact': True, 'wav_fixture_specific_reviewed_digests': True,
            'scope': 'Synthetic frozen probe on current host only; no actual app entry launch, microphone, installation, minimum-Windows, licensing or production release acceptance.'}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('baseline', 'candidate', 'output'):
        p.add_argument(arg, type=Path)
    args = p.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'TransToolsFrozen'))
    from crt_runtime_probe import validate_candidate_modules, api_rows, ucrt_rows
    evidence = args.output.resolve().parent
    result = compare(read(args.baseline), read(args.candidate),
                     read(evidence / 'combined-expected-baseline.json'),
                     read(evidence / 'combined-expected-candidate.json'),
                     validator=validate_candidate_modules, api_rows=api_rows, ucrt_rows=ucrt_rows)
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')


if __name__ == '__main__':
    main()
