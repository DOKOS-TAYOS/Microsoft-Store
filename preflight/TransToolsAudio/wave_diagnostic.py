"""Compare the actual PCM WAV routes with isolated original/candidate SoundFile DLLs.

Windows source diagnostic only. No device recording, real profile, installation,
freezing, or production replacement. Reports contain only synthetic measurements.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import hashlib
from importlib.metadata import version
from io import BytesIO
import json
import math
import os
from pathlib import Path
import sys
import sysconfig
import tempfile
from unittest.mock import patch
import wave

from pcm_reference import reviewed_pcm_reference

BASELINE_SHA = "22518c16f9d13eda5ae5adf999c4740d7d16cc2d6b178b36dd4ac2f759a38559"
DLL_NAME = "libsndfile_x64.dll"
REMOVED_FORMATS = frozenset({"FLAC", "OGG", "MP3"})
LOCKED_VERSIONS = {"soundfile": "0.14.0", "numpy": "2.5.5", "librosa": "1.0.1"}
BASELINE_FORMATS = frozenset({
    "AIFF", "AU", "AVR", "CAF", "FLAC", "HTK", "IRCAM", "MAT4", "MAT5",
    "MP3", "MPC2K", "NIST", "OGG", "PAF", "PVF", "RAW", "RF64", "SD2",
    "SDS", "SVX", "VOC", "W64", "WAV", "WAVEX", "WVE", "XI",
})


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def write_json(path: Path, data: dict) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, indent=2, sort_keys=True, allow_nan=False)
        stream.write("\n")


def pcm_summary(data: bytes, sample_rate: int, frames: int) -> dict:
    """Check complete mono PCM_16 and retain only metadata and digests."""
    with wave.open(BytesIO(data), "rb") as reader:
        metadata = (
            reader.getnchannels(),
            reader.getsampwidth(),
            reader.getframerate(),
            reader.getnframes(),
        )
        require(metadata == (1, 2, sample_rate, frames), f"Unexpected WAV metadata: {metadata}")
        require(reader.getcomptype() == "NONE", "Expected uncompressed PCM")
        pcm = reader.readframes(frames)
        require(len(pcm) == frames * 2 and not reader.readframes(1), "Incomplete PCM frames")
    return {
        "channels": 1,
        "sample_width": 2,
        "sample_rate": sample_rate,
        "frames": frames,
        "pcm_bytes": len(pcm),
        "pcm_sha256": sha256(pcm),
        "container_bytes": len(data),
        "container_sha256": sha256(data),
    }


def module_path(kernel, handle) -> Path:
    buffer = ctypes.create_unicode_buffer(32768)
    length = kernel.GetModuleFileNameW(handle, buffer, len(buffer))
    require(0 < length < len(buffer), "Cannot inspect loaded Windows module")
    return Path(buffer.value).resolve(strict=True)


def loaded_soundfile_paths(sf) -> tuple[Path, set[Path]]:
    """Identify the module containing CFFI's real function, not a filename guess."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetModuleHandleExW.argtypes = [wintypes.DWORD, ctypes.c_void_p, ctypes.POINTER(wintypes.HMODULE)]
    kernel.GetModuleHandleExW.restype = wintypes.BOOL
    kernel.GetModuleFileNameW.argtypes = [wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]
    kernel.GetModuleFileNameW.restype = wintypes.DWORD
    kernel.GetCurrentProcess.argtypes = []
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    kernel.K32EnumProcessModules.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(wintypes.HMODULE), wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)
    ]
    kernel.K32EnumProcessModules.restype = wintypes.BOOL
    # FROM_ADDRESS | UNCHANGED_REFCOUNT; no preloading or reference-count change.
    address = int(sf._ffi.cast("uintptr_t", sf._ffi.addressof(sf._snd, "sf_version_string")))
    handle = wintypes.HMODULE()
    require(bool(kernel.GetModuleHandleExW(0x00000004 | 0x00000002, address, ctypes.byref(handle))),
            "Cannot resolve CFFI's actual libsndfile module")
    actual = module_path(kernel, handle)

    # Refuse competing libsndfile-named images. The function-address check also
    # catches fallback to a DLL with an unexpected name.
    capacity = 256
    for _ in range(5):
        handles = (wintypes.HMODULE * capacity)()
        needed = wintypes.DWORD()
        require(bool(kernel.K32EnumProcessModules(kernel.GetCurrentProcess(), handles,
                                                  ctypes.sizeof(handles), ctypes.byref(needed))),
                "Cannot enumerate loaded process modules")
        if needed.value <= ctypes.sizeof(handles):
            require(needed.value % ctypes.sizeof(wintypes.HMODULE) == 0, "Invalid module inventory")
            count = needed.value // ctypes.sizeof(wintypes.HMODULE)
            paths = [module_path(kernel, item) for item in handles[:count]]
            return actual, {p for p in paths if p.suffix.lower() == ".dll"
                            and p.name.lower().startswith(("libsndfile", "sndfile"))}
        capacity = needed.value // ctypes.sizeof(wintypes.HMODULE) + 32
    raise RuntimeError("Module inventory remained unstable")


def verify_loaded(sf, expected: Path, expected_sha: str) -> dict:
    actual, matching = loaded_soundfile_paths(sf)
    require(actual == expected, "SoundFile loaded a different DLL (including fallback)")
    require(matching == {expected}, "Unexpected competing libsndfile module")
    require(sha256(actual.read_bytes()) == expected_sha, "Loaded DLL digest mismatch")
    return {
        "relative_path": f"_soundfile_data/{DLL_NAME}",
        "actual_path_verified": True,
        "competing_named_modules": 0,
        "sha256": expected_sha,
        "libsndfile_version": sf.__libsndfile_version__,
    }


def packaged_dll(role: str, expected_sha: str) -> tuple[Path, Path]:
    require(os.name == "nt" and sys.version_info[:3] == (3, 12, 10)
            and ctypes.sizeof(ctypes.c_void_p) == 8, "Requires exact Windows CPython 3.12.10 x64")
    require(sys.prefix != sys.base_prefix, "Use a disposable virtual environment")
    require(role != "baseline" or expected_sha == BASELINE_SHA, "Original baseline digest is fixed")
    require(role != "candidate" or expected_sha != BASELINE_SHA, "Candidate must be distinct from baseline")
    site = Path(sysconfig.get_path("purelib")).resolve(strict=True)
    expected = (site / "_soundfile_data" / DLL_NAME).resolve(strict=True)
    require(expected.parent == site / "_soundfile_data", "Unexpected packaged DLL location")
    require(sha256(expected.read_bytes()) == expected_sha, "Pre-import packaged DLL digest mismatch")

    return site, expected


def configure_synthetic_root(root: Path) -> None:
    os.environ["LOCALAPPDATA"] = str(root / "local")
    os.environ["APPDATA"] = str(root / "roaming")
    os.environ["MPLCONFIGDIR"] = str(root / "matplotlib")
    os.environ["NUMBA_CACHE_DIR"] = str(root / "numba")


def probe(source: Path, frozen_preflight: Path, role: str, expected_sha: str) -> dict:
    site, expected = packaged_dll(role, expected_sha)

    with tempfile.TemporaryDirectory(prefix="tt-wave-diagnostic-") as temp:
        root = Path(temp).resolve()
        configure_synthetic_root(root)
        sys.path.insert(0, str(source / "src"))
        sys.path.insert(0, str(frozen_preflight))
        import soundfile as sf
        import numpy as np
        from audio import analyze_audio
        from frontend.ui_dialogs import recording_dialog

        require(Path(sf.__file__).resolve().parent == site, "Unexpected SoundFile wrapper origin")
        expected_versions = LOCKED_VERSIONS
        require({name: version(name) for name in expected_versions} == expected_versions,
                "Unexpected locked runtime version")
        dll = verify_loaded(sf, expected, expected_sha)
        formats = sf.available_formats()
        require(sf.check_format("WAV", "PCM_16"), "WAV/PCM_16 missing")
        if role == "candidate":
            require(not (REMOVED_FORMATS & formats.keys()), "Candidate still exposes an external codec format")
        t = np.arange(44100 * 2, dtype=np.float64) / 44100
        tone = (0.18 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
        fixtures = {
            "silence": (np.zeros(2048, dtype=np.float32), 44100),
            "pcm_boundary": (np.array([-1, -32767/32768, -.5, -1/32768, -1/65536, 0,
                                       1/65536, 1/32768, .5, 32767/32768, 1], dtype=np.float32), 22050),
            "tone": (tone, 44100),
        }
        summaries = {}
        for label, (samples, rate) in fixtures.items():
            dest = root / label
            dest.mkdir()
            memory = recording_dialog._encode_wav(samples, rate)
            with patch.object(recording_dialog, "get_audio_dir", return_value=dest):
                filename = recording_dialog._save_audio(samples, rate, True)
                require(not recording_dialog._save_audio(samples, rate, False), "Disabled write did not skip")
            path = Path(filename).resolve(strict=True)
            require(path.parent == dest and path.suffix.lower() == ".wav", "Unexpected legacy write path")
            summaries[label] = {
                "memory": pcm_summary(memory, rate, len(samples)),
                "file": pcm_summary(path.read_bytes(), rate, len(samples)),
            }
            require(summaries[label]["memory"]["pcm_sha256"] == summaries[label]["file"]["pcm_sha256"],
                    f"PCM routes differ within {role}: {label}")

        analysis = analyze_audio(tone, 44100)
        pitch = float(analysis.pitch_mean_hz)
        rms = float(analysis.energy_rms)
        require(math.isfinite(pitch) and abs(pitch - 220) <= 8 and math.isfinite(rms) and rms > 0,
                "Synthetic pitch/RMS outside existing acceptance")
    require(verify_loaded(sf, expected, expected_sha) == dll, "Native selection changed during probe")
    return {
        "role": role, "dll": dll, "versions": expected_versions,
        "available_formats": sorted(formats), "fixtures": summaries,
        "tone_pitch_hz": pitch, "tone_rms": rms,
        "microphone_opened": False, "installed": False,
    }

def protected_probe(source: Path, frozen_preflight: Path, expected_sha: str) -> dict:
    """A fresh process deliberately reuses the established protected smoke."""
    site, expected = packaged_dll("candidate", expected_sha)
    with tempfile.TemporaryDirectory(prefix="tt-protected-diagnostic-") as temp:
        root = Path(temp).resolve()
        configure_synthetic_root(root)
        sys.path.insert(0, str(source / "src"))
        sys.path.insert(0, str(frozen_preflight))
        import soundfile as sf
        from probe import smoke
        require(Path(sf.__file__).resolve().parent == site, "Unexpected SoundFile wrapper origin")
        dll = verify_loaded(sf, expected, expected_sha)
        result = smoke(root)
        require(verify_loaded(sf, expected, expected_sha) == dll, "Native selection changed during protected probe")
        # No absolute host paths in the retained report.
        result.pop("portaudio_path", None)
        require(result.get("dpapi_same_user_reopen") is True
                and result.get("microphone_opened") is False
                and set(result.get("exports", [])) == {"csv", "xlsx", "pdf", "png"},
                "Candidate protected smoke evidence incomplete")
        return {"dll": dll, "protected_source_probe": result}


def compare(baseline: dict, candidate: dict, protected: dict) -> dict:
    require(baseline["role"] == "baseline" and candidate["role"] == "candidate", "Wrong report roles")
    require(baseline["dll"]["sha256"] == BASELINE_SHA
            and candidate["dll"]["sha256"] != BASELINE_SHA, "Wrong original or candidate identity")
    for report in (baseline, candidate):
        dll = report["dll"]
        require(dll["actual_path_verified"] is True and dll["competing_named_modules"] == 0
                and dll["relative_path"] == f"_soundfile_data/{DLL_NAME}"
                and dll["libsndfile_version"] == "1.2.2"
                and len(dll["sha256"]) == 64 and all(c in "0123456789abcdef" for c in dll["sha256"]),
                "Unverified module origin or identity")
        require(report["microphone_opened"] is False and report["installed"] is False,
                "Unexpected device or installed scope")
    require(baseline["versions"] == candidate["versions"] == LOCKED_VERSIONS, "Python runtime changed")
    require(protected["dll"] == candidate["dll"], "Protected process did not use candidate DLL")
    smoke = protected["protected_source_probe"]
    require(smoke.get("mode") == "source-diagnostic"
            and smoke.get("dpapi_same_user_reopen") is True and smoke.get("microphone_opened") is False
            and smoke.get("installed_app") is False and set(smoke.get("exports", [])) == {"csv", "xlsx", "pdf", "png"},
            "Missing protected workflow evidence")
    baseline_formats = set(baseline["available_formats"])
    candidate_formats = set(candidate["available_formats"])
    require(baseline_formats == BASELINE_FORMATS
            and candidate_formats == BASELINE_FORMATS - REMOVED_FORMATS,
            "Formats differ beyond the reviewed external codec reduction")
    reference = reviewed_pcm_reference()
    require(set(baseline["fixtures"]) == set(candidate["fixtures"]) == set(reference),
            "Missing or unexpected fixture")
    fields = ("channels", "sample_width", "sample_rate", "frames", "pcm_bytes", "pcm_sha256")
    changed_pcm, changed_container, unexpected = [], [], []
    for label, model in sorted(reference.items()):
        for report in (baseline, candidate):
            require(set(report["fixtures"][label]) == {"memory", "file"}, "Unexpected fixture routes")
        for route in ("memory", "file"):
            before, after = baseline["fixtures"][label][route], candidate["fixtures"][label][route]
            if any(before.get(field) != after.get(field) for field in fields):
                changed_pcm.append(f"{label}/{route}")
            if (before.get("container_sha256"), before.get("container_bytes")) != (
                    after.get("container_sha256"), after.get("container_bytes")):
                changed_container.append(f"{label}/{route}")
            for role, observed in (("baseline", before), ("candidate", after)):
                expected = model[role]
                for field in sorted(set(observed) | set(expected)):
                    if field not in observed or field not in expected or observed[field] != expected[field]:
                        unexpected.append(f"{role}/{label}/{route}/{field}")

    require(all(math.isfinite(report[key]) for report in (baseline, candidate)
                for key in ("tone_pitch_hz", "tone_rms")), "Nonfinite analysis result")
    require(all(abs(report["tone_pitch_hz"] - 220) <= 8 and report["tone_rms"] > 0
                for report in (baseline, candidate)), "Analysis outside prior bounds")
    analysis_match = (baseline["tone_pitch_hz"], baseline["tone_rms"]) == (
        candidate["tone_pitch_hz"], candidate["tone_rms"]) == (
        smoke.get("synthetic_pitch_hz"), smoke.get("synthetic_rms"))
    # Not a blanket one-LSB tolerance: every PCM and complete WAV digest must
    # agree with its specific, independently r157-anchored quantizer model.
    return {
        "matched_pcm": not changed_pcm, "changed_pcm": changed_pcm,
        "changed_containers": changed_container,
        "reviewed_model_match": not unexpected,
        "unexpected_differences": unexpected,
        "reviewed_pcm_reference": reference,
        "removed_formats": sorted(baseline_formats - candidate_formats),
        "added_formats": sorted(candidate_formats - baseline_formats),
        "analysis_exact_match": analysis_match,
        "pass": not unexpected and analysis_match,
        "note": "Only the owner-reviewed r157 quantizer change is accepted for these exact synthetic fixtures; no general tolerance or production approval.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("probe")
    run.add_argument("role", choices=["baseline", "candidate"])
    run.add_argument("sha256")
    run.add_argument("source", type=Path)
    run.add_argument("frozen_preflight", type=Path)
    run.add_argument("report", type=Path)
    protected = sub.add_parser("protected-probe")
    protected.add_argument("sha256")
    protected.add_argument("source", type=Path)
    protected.add_argument("frozen_preflight", type=Path)
    protected.add_argument("report", type=Path)
    compare_cmd = sub.add_parser("compare")
    compare_cmd.add_argument("baseline", type=Path)
    compare_cmd.add_argument("candidate", type=Path)
    compare_cmd.add_argument("protected", type=Path)
    compare_cmd.add_argument("report", type=Path)
    args = parser.parse_args()
    if args.command in ("probe", "protected-probe"):
        require(len(args.sha256) == 64 and all(c in "0123456789abcdef" for c in args.sha256),
                "Require a lowercase SHA-256")
        if args.command == "probe":
            summary = probe(args.source.resolve(strict=True), args.frozen_preflight.resolve(strict=True),
                            args.role, args.sha256)
        else:
            summary = protected_probe(args.source.resolve(strict=True), args.frozen_preflight.resolve(strict=True),
                                      args.sha256)
    else:
        summary = compare(read_json(args.baseline), read_json(args.candidate), read_json(args.protected))
    write_json(args.report.resolve(), summary)
    require(summary.get("pass", True), "PCM or numerical comparison failed")


if __name__ == "__main__":
    main()
