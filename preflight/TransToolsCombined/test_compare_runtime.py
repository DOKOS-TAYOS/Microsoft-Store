"""Portable fail-closed tests for the paired report gate."""
import unittest

from combined_probe import PCM_GOLDEN
from compare_runtime import compare
from stage_candidates import MODULE_PATHS


def sample_pair():
    reports, expected = {}, {}
    for role, tag in [('baseline', 'a'), ('candidate', 'b')]:
        rows = {name: {'path': path, 'bytes': 1, 'sha256': (tag if name in {'libsndfile', 'openblas_lp64'} else 'c')*64}
                for name, path in MODULE_PATHS.items()}
        expected[role] = {'modules': rows}
        wavs = {}
        for name, shapes in {'silence': (2048,44100), 'tone': (88200,44100), 'pcm_boundary': (11,22050)}.items():
            frames, rate = shapes; pcm, container = PCM_GOLDEN[name][role]
            wavs[name] = dict(channels=1,sample_width=2,sample_rate=rate,frames=frames,
                              pcm_bytes=2*frames,container_bytes=44+2*frames,
                              pcm_sha256=pcm,container_sha256=container)
            wavs[name]["file"] = dict(wavs[name])
        reports[role] = dict(mode='frozen-diagnostic',resource_git_blobs={},tcl_version='8.6',
            portaudio_name='libportaudio64bit.dll',
            portaudio_path=rows['portaudio']['path'],
            portaudio_sha256=rows['portaudio']['sha256'],loaded_portaudio_modules=['libportaudio64bit.dll'],
            microphone_opened=False,numba_parallel_backend_initialized=False,numba_threading_backend=None,
            synthetic_pitch_hz=220.,synthetic_rms=.1,exports=['csv','xlsx','pdf','png'],
            dpapi_same_user_reopen=True,installed_app=False,
            crt_probe=dict(mode='ucrt-pruned',real_microphone_opened=False,loaded_runtime_modules=[['System32','ucrtbase.dll','d'*64]]),
            combined_native=dict(role=role,modules={k:{**v,'loaded':True} for k,v in rows.items()},
                synthetic=dict(scipy_blas_dgemm=[[2.,0.],[0.,4.]],scipy_lapack_dgesv=[2.,3.],
                               numpy_ilp64_svd=[4.,2.],soundfile_roundtrip_int16=[-16384,0,16384],wav_fixtures=wavs),
                microphone_opened=False,installed_app=False))
    return reports['baseline'], reports['candidate'], expected['baseline'], expected['candidate']


def verify(*args):
    return compare(*args, validator=lambda rows: None, api_rows=lambda rows: [], ucrt_rows=lambda rows: [tuple(r) for r in rows])


class PairedReportTests(unittest.TestCase):
    def test_exact_reviewed_pair(self):
        self.assertTrue(verify(*sample_pair())['passed'])

    def test_loaded_digest_mismatch(self):
        a,b,ea,eb=sample_pair();b['combined_native']['modules']['libsndfile']['sha256']='x'*64
        with self.assertRaisesRegex(ValueError,'actual load'):
            verify(a,b,ea,eb)

    def test_unchanged_module_drift(self):
        a,b,ea,eb=sample_pair();eb['modules']['openblas_ilp64']['sha256']='d'*64
        b['combined_native']['modules']['openblas_ilp64']['sha256']='d'*64
        with self.assertRaisesRegex(ValueError,'identity transition'):
            verify(a,b,ea,eb)

    def test_wav_difference_not_implicitly_tolerated(self):
        a,b,ea,eb=sample_pair();b['combined_native']['synthetic']['wav_fixtures']['tone']['pcm_sha256']='x'*64
        b['combined_native']['synthetic']['wav_fixtures']['tone']['file']['pcm_sha256']='x'*64
        with self.assertRaisesRegex(ValueError,'reviewed fixture'):
            verify(a,b,ea,eb)

    def test_prior_numeric_diff(self):
        a,b,ea,eb=sample_pair();b['synthetic_pitch_hz']+=.01
        with self.assertRaisesRegex(ValueError,'Prior frozen'):
            verify(a,b,ea,eb)

    def test_ucrt_local_rejected(self):
        a,b,ea,eb=sample_pair();b['crt_probe']['loaded_runtime_modules'][0][0]='payload'
        with self.assertRaisesRegex(ValueError,'sole System32'):
            verify(a,b,ea,eb)

    def test_real_microphone_rejected(self):
        a,b,ea,eb=sample_pair();b['microphone_opened']=True
        with self.assertRaisesRegex(ValueError,'scope'):
            verify(a,b,ea,eb)


if __name__ == '__main__':
    unittest.main()
