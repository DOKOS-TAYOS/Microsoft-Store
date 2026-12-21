"""Combined synthetic frozen probe for native runtime replacement identities.

Run once in each independently staged frozen tree. The expected report is produced
by the same-run staging workflow from measured staged bytes; this probe never
searches for alternate DLLs or accepts a host fallback.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from hashlib import sha256
from io import BytesIO
import json
import importlib
import os
from pathlib import Path
import sys
import tempfile
import wave


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def module_inventory() -> list[Path]:
    """Return exact loaded module paths, using Windows' process module table."""
    require(os.name == "nt", "Windows required")
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.GetCurrentProcess.argtypes = []
    k.GetCurrentProcess.restype = wintypes.HANDLE
    k.K32EnumProcessModules.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.HMODULE),
                                         wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    k.K32EnumProcessModules.restype = wintypes.BOOL
    k.GetModuleFileNameW.argtypes = [wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]
    k.GetModuleFileNameW.restype = wintypes.DWORD
    capacity = 512
    for _ in range(5):
        handles = (wintypes.HMODULE * capacity)()
        needed = wintypes.DWORD()
        require(bool(k.K32EnumProcessModules(k.GetCurrentProcess(), handles, ctypes.sizeof(handles),
                                               ctypes.byref(needed))), "Module enumeration failed")
        if needed.value <= ctypes.sizeof(handles):
            require(needed.value % ctypes.sizeof(wintypes.HMODULE) == 0, "Invalid module table")
            result = []
            for handle in handles[:needed.value // ctypes.sizeof(wintypes.HMODULE)]:
                buf = ctypes.create_unicode_buffer(32768)
                n = k.GetModuleFileNameW(handle, buf, len(buf))
                require(0 < n < len(buf), "Loaded module path unavailable")
                result.append(Path(buf.value).resolve(strict=True))
            return result
        capacity = needed.value // ctypes.sizeof(wintypes.HMODULE) + 32
    raise RuntimeError("Module inventory did not stabilize")


def expected_rows(document: dict, root: Path) -> dict[str, dict]:
    # Windows temporary directories can have a short-name/junction alias.
    # Canonicalize both sides, then still fail closed on an escaped file.
    root = root.resolve(strict=True)
    require(set(document) == {"modules"} and isinstance(document["modules"], dict),
            "Expected report must contain only a modules object")
    required = {"libsndfile", "openblas_lp64", "openblas_ilp64", "portaudio"}
    require(set(document["modules"]) == required, "Expected report module set differs")
    rows = {}
    for key, value in document["modules"].items():
        require(set(value) == {"path", "sha256", "bytes"}, f"Invalid expected fields: {key}")
        rel = Path(value["path"])
        require(not rel.is_absolute() and ".." not in rel.parts, f"Unsafe relative module path: {key}")
        path = (root / rel).resolve(strict=True)
        require(path.is_relative_to(root), f"Expected module escapes frozen root: {key}")
        require(len(value["sha256"]) == 64 and all(c in "0123456789abcdef" for c in value["sha256"]),
                f"Invalid digest: {key}")
        require(path.stat().st_size == value["bytes"] and sha256(path.read_bytes()).hexdigest() == value["sha256"],
                f"Staged file identity differs from expected report: {key}")
        rows[key] = {"path": rel.as_posix(), "sha256": value["sha256"], "bytes": value["bytes"]}
    return rows


def verify_loaded(expected: dict[str, dict], loaded: list[Path], root: Path) -> dict:
    root = root.resolve(strict=True)
    result = {}
    # Match exact expected paths, then reject same-name competing images (especially libsndfile).
    for key, identity in expected.items():
        wanted = (root / identity["path"]).resolve(strict=True)
        matches = [p for p in loaded if p == wanted]
        require(len(matches) == 1, f"Expected module not loaded exactly once: {key}")
        actual = matches[0]
        require(sha256(actual.read_bytes()).hexdigest() == identity["sha256"],
                f"Loaded bytes changed: {key}")
        same_name = [p for p in loaded if p.name.lower() == wanted.name.lower()]
        require(same_name == [wanted], f"Competing module or fallback loaded: {key}")
        result[key] = {**identity, "loaded": True}
    # Refuse renamed/fallback libsndfile images and alternate LP64/ILP64 OpenBLAS
    # providers, even where a basename-only exact-path check would miss them.
    sf_images = [p for p in loaded if p.name.lower().startswith(("libsndfile", "sndfile"))]
    sf_wanted = (root / expected["libsndfile"]["path"]).resolve(strict=True)
    require(sf_images == [sf_wanted], "Unexpected competing libsndfile image or fallback")
    blas_images = [p for p in loaded if p.name.lower().startswith(("libscipy_openblas", "libopenblas"))]
    blas_wanted = {(root / expected[key]["path"]).resolve(strict=True)
                   for key in ("openblas_lp64", "openblas_ilp64")}
    require(set(blas_images) == blas_wanted and len(blas_images) == 2,
            "Unexpected competing LP64/ILP64 OpenBLAS image")
    return result


def pcm_summary(payload: bytes, rate: int, frames: int) -> dict:
    with wave.open(BytesIO(payload), "rb") as wav:
        meta = (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes())
        require(meta == (1, 2, rate, frames) and wav.getcomptype() == "NONE", "Unexpected PCM WAV")
        pcm = wav.readframes(frames)
        require(len(pcm) == frames * 2 and not wav.readframes(1), "Incomplete WAV PCM")
    return {"channels": 1, "sample_width": 2, "sample_rate": rate, "frames": frames,
            "pcm_bytes": len(pcm), "pcm_sha256": sha256(pcm).hexdigest(),
            "container_bytes": len(payload), "container_sha256": sha256(payload).hexdigest()}


# Fixture-specific r157 observations. These are exact checks for three synthetic
# fixtures, not a tolerance model for arbitrary input or recordings.
PCM_GOLDEN = {
    "silence": {
        "baseline": ("ad7facb2586fc6e966c004d7d1d16b024f5805ff7cb47c7a85dabd8b48892ca7",
                     "5463fcecbaa6a887d2c0ba76b0f93396a42af8f5da96195db08ce7e193739b6b"),
        "candidate": ("ad7facb2586fc6e966c004d7d1d16b024f5805ff7cb47c7a85dabd8b48892ca7",
                      "5463fcecbaa6a887d2c0ba76b0f93396a42af8f5da96195db08ce7e193739b6b")},
    "pcm_boundary": {
        "baseline": ("4017b149efbbb7bb5678a0bb52ca3299d9633ade9f24a65b38a71a4992643bb8",
                     "95fd7a68197cb81e6a0bc59cfcecb03eec5c3a7b43224db98cc8563f00cbe00c"),
        "candidate": ("6c5692089359794089ed5687c6b3b9d4c4f301f134b6121f6dd8d48a42767ca7",
                      "23dbf45a97b15b378732571f9669db255bd0a570b115e6d06fad2bd86c9cbfa4")},
    "tone": {
        "baseline": ("d2900463d8a22d4d79c4eb0458c364c965c98e4999a43ad44281a9d5d67ebdbc",
                     "3558b00e8ed88e89d5fe8e8616ed0065a911cb4d431595df8c0156f3cf80a5d6"),
        "candidate": ("38f8b8f570c51d90e3fe7411d1d7f253a6d7bf3d3bf9283ab60192c9a2c79073",
                      "4ce8722b009fe5c623f335f955d4616808c3237f02185f46fce610eaa3102689")},
}


def native_exercise() -> dict:
    """Exercise actual SciPy LP64/NumPy ILP64 paths and the CFFI libsndfile loader."""
    import numpy as np
    import scipy.linalg as la
    from scipy.linalg import blas, lapack
    import soundfile as sf

    # These are real SciPy BLAS/LAPACK calls, not direct DLL symbol probes.
    dgemm = blas.dgemm(1.0, np.array([[2., 0.], [0., 4.]]), np.eye(2))
    require(np.array_equal(dgemm, [[2., 0.], [0., 4.]]), "SciPy BLAS dgemm mismatch")
    lu, piv, solution, info = lapack.dgesv(
        np.array([[2., 0.], [0., 4.]]), np.array([[4.], [12.]]))
    require(info == 0 and np.array_equal(solution[:, 0], [2., 3.]), "SciPy LAPACK dgesv mismatch")
    sol = la.solve(np.array([[2., 0.], [0., 4.]]), np.array([4., 12.]))
    require(np.array_equal(sol, [2., 3.]), "SciPy solve mismatch")
    # NumPy's ILP64-backed linalg consumer is exercised with exact tiny inputs.
    singular = np.linalg.svd(np.diag(np.array([2., 4.])), compute_uv=False)
    require(np.array_equal(singular, [4., 2.]), "NumPy ILP64 SVD mismatch")
    stream = BytesIO()
    samples = np.array([-.5, 0., .5], dtype=np.float64)
    sf.write(stream, samples, 22050, format="WAV", subtype="PCM_16")
    require(np.array_equal(sf.read(BytesIO(stream.getvalue()), dtype="int16")[0], [-16384, 0, 16384]),
            "libsndfile WAV roundtrip mismatch")
    # Resolve actual CFFI function address to the loaded image, including a renamed DLL.
    address = int(sf._ffi.cast("uintptr_t", sf._ffi.addressof(sf._snd, "sf_version_string")))
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = wintypes.HMODULE()
    k.GetModuleHandleExW.argtypes = [wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(wintypes.HMODULE)]
    k.GetModuleHandleExW.restype = wintypes.BOOL
    k.GetModuleFileNameW.argtypes = [wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]
    k.GetModuleFileNameW.restype = wintypes.DWORD
    require(bool(k.GetModuleHandleExW(0x4 | 0x2, address, ctypes.byref(handle))),
            "Cannot resolve libsndfile function owner")
    buf = ctypes.create_unicode_buffer(32768)
    n = k.GetModuleFileNameW(handle, buf, len(buf))
    require(0 < n < len(buf), "Cannot read libsndfile module path")
    sf_path = Path(buf.value).resolve(strict=True)
    return {"scipy_blas_dgemm": dgemm.tolist(), "scipy_lapack_dgesv": sol.tolist(),
            "numpy_ilp64_svd": singular.tolist(), "soundfile_roundtrip_int16": [-16384, 0, 16384],
            "libsndfile_function_path": sf_path}


def _encode_saved_audio(samples, rate: int) -> str:
    """Use the established application writer with a patched synthetic destination."""
    from frontend.ui_dialogs import recording_dialog
    result = recording_dialog._save_audio(samples, rate, True)
    require(bool(result), "Enabled synthetic WAV write did not create a file")
    require(not recording_dialog._save_audio(samples, rate, False), "Disabled synthetic write did not skip")
    return result


def run(report_path: Path, expected_path: Path) -> dict:
    role = os.environ.get("TT_COMBINED_NATIVE_MODE")
    require(role in {"baseline", "candidate"}, "TT_COMBINED_NATIVE_MODE must be baseline or candidate")
    require(getattr(sys, "frozen", False), "Combined native probe is frozen-process diagnostic only")
    root = Path(sys.executable).resolve().parent
    expected = expected_rows(json.loads(expected_path.read_text(encoding="utf-8")), root)
    # Reuse the established protected and PortAudio smoke unchanged; it never opens a device.
    from probe import smoke
    with tempfile.TemporaryDirectory(prefix="tt-combined-") as temp:
        os.environ["TT_CRT_PROBE_MODE"] = "ucrt-pruned"
        prior = smoke(Path(temp).resolve())
        exercise = native_exercise()
        require(exercise["libsndfile_function_path"] ==
                (root / expected["libsndfile"]["path"]).resolve(),
                "CFFI function resolved to a different libsndfile path")
        # Fixture-specific WAV output from the established application encoder.
        import numpy as np
        from unittest.mock import patch
        from frontend.ui_dialogs.recording_dialog import _encode_wav
        t = np.arange(44100 * 2, dtype=np.float64) / 44100
        tone = (0.18 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
        fixtures = {"silence": (np.zeros(2048, dtype=np.float32), 44100),
                    "pcm_boundary": (np.array([-1, -32767/32768, -.5, -1/32768, -1/65536, 0,
                                                   1/65536, 1/32768, .5, 32767/32768, 1], dtype=np.float32), 22050),
                    "tone": (tone, 44100)}
        wavs = {}
        for name, (samples, rate) in fixtures.items():
            memory = _encode_wav(samples, rate)
            directory = Path(temp) / f"wav-{name}"
            directory.mkdir()
            with patch("frontend.ui_dialogs.recording_dialog.get_audio_dir", return_value=directory):
                filename = _encode_saved_audio(samples, rate)
            file_path = Path(filename).resolve(strict=True)
            require(file_path.parent == directory.resolve() and file_path.suffix.lower() == ".wav",
                    "Unexpected synthetic WAV write path")
            file_summary = pcm_summary(file_path.read_bytes(), rate, len(samples))
            memory_summary = pcm_summary(memory, rate, len(samples))
            require(memory_summary["pcm_sha256"] == file_summary["pcm_sha256"],
                    f"Memory/file PCM routes differ: {name}")
            wavs[name] = {**memory_summary, "file": file_summary}
        for name, summary in wavs.items():
            expected_pcm, expected_container = PCM_GOLDEN[name][role]
            require((summary["pcm_sha256"], summary["container_sha256"]) ==
                    (expected_pcm, expected_container), f"Fixture-specific WAV quantizer drift: {role}/{name}/memory")
            require((summary["file"]["pcm_sha256"], summary["file"]["container_sha256"]) ==
                    (expected_pcm, expected_container), f"Fixture-specific WAV quantizer drift: {role}/{name}/file")
        # Re-run the existing CRT probe after the additional native exercises.
        from crt_runtime_probe import run as crt_run
        prior["crt_probe"] = crt_run("ucrt-pruned")
        # PortAudio and the remaining protected smoke modules are now loaded.
        from numba.np.ufunc import parallel as numba_parallel
        require(not numba_parallel._is_initialized, "Unexpected final Numba parallel backend")
        loaded = module_inventory()
        verified = verify_loaded(expected, loaded, root)
    # Normalize the original absolute path field to the exact staged relative path.
    prior["portaudio_path"] = expected["portaudio"]["path"]
    result = dict(prior)
    result["combined_native"] = {"role": role, "modules": verified,
                                 "synthetic": {"scipy_blas_dgemm": exercise["scipy_blas_dgemm"],
                                               "scipy_lapack_dgesv": exercise["scipy_lapack_dgesv"],
                                               "numpy_ilp64_svd": exercise["numpy_ilp64_svd"],
                                               "soundfile_roundtrip_int16": exercise["soundfile_roundtrip_int16"],
                                               "wav_fixtures": wavs},
                                 "microphone_opened": False, "installed_app": False}
    with report_path.open("x", encoding="utf-8", newline="\n") as out:
        json.dump(result, out, indent=2, allow_nan=False)
        out.write("\n")
    return result


def dispatch(argv: list[str] | None = None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) == 1:
        # Preserve the frozen original probe entry interface verbatim for prior stages.
        importlib.import_module("probe").main()
        return
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--expected-report", required=True, type=Path)
    args = parser.parse_args(argv)
    run(args.report.resolve(), args.expected_report.resolve())


def main() -> None:
    dispatch()


if __name__ == "__main__":
    main()
