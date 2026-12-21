"""Synthetic Windows source/frozen diagnostic, not the Store entry or installed acceptance.

Uses the actual protected runtime with injected consent in a disposable process-local
LOCALAPPDATA. No real records, microphone recording, network, or installer.
"""
from __future__ import annotations

import ctypes
from ctypes import wintypes
from datetime import date
import hashlib
from io import BytesIO
import json
import math
import os
from pathlib import Path
import sys
import tempfile
import wave
import traceback


RESOURCE_BLOBS = {
    "contacts.json": "50d8dd8936285acd1f940934adf6f46ecdf29c10",
    "en.json": "c7344ceb58e50a3fc28d2c7b7f24dce54ce3295a",
    "es.json": "c5702ed5427248f67001eea267d3975ac3280360",
    "TransTools_logo.png": "62e570d9fda25bbe0c31aaa06b561d4a39c4fda2",
}
PORTAUDIO = "libportaudio64bit.dll"
PORTAUDIO_SHA = "ec080194f01e4095c7fb43dbd7ed05af922c5b34295056a9ff56782741d65481"
PORTAUDIO_VARIANTS = (
    "libportaudio32bit-asio.dll",
    "libportaudio32bit.dll",
    "libportaudio64bit-asio.dll",
    PORTAUDIO,
    "libportaudioarm64-asio.dll",
    "libportaudioarm64.dll",
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def resource_blob(path: Path) -> str:
    raw = path.read_bytes()
    return hashlib.sha1(f"blob {len(raw)}\0".encode("ascii") + raw).hexdigest()


def loaded_module_path(name: str, *, optional: bool = False) -> Path | None:
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
    kernel.GetModuleHandleW.restype = wintypes.HMODULE
    kernel.GetModuleFileNameW.argtypes = [wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]
    kernel.GetModuleFileNameW.restype = wintypes.DWORD
    handle = kernel.GetModuleHandleW(name)
    if not handle and optional:
        return None
    require(bool(handle), f"Expected loaded module missing: {name}")
    buffer = ctypes.create_unicode_buffer(32768)
    length = kernel.GetModuleFileNameW(handle, buffer, len(buffer))
    require(0 < length < len(buffer), "Could not inspect loaded module path")
    return Path(buffer.value)


def smoke(root: Path) -> dict:
    # Process-local only. Configure caches before imports; never point them at a user profile.
    os.environ["LOCALAPPDATA"] = str(root)
    os.environ["MPLCONFIGDIR"] = str(root / "matplotlib-cache")
    os.environ["NUMBA_CACHE_DIR"] = str(root / "numba-cache")
    from store_portaudio import bundled_portaudio_path, install_store_portaudio

    install_store_portaudio()
    import tkinter as tk
    import numpy as np
    from PIL import Image
    import i18n
    import store_main
    from audio import analyze_audio
    from audio.recorder import _load_sounddevice
    from config.protected_preferences import ProtectedPreferences
    from config.runtime_preferences import get_active_protected_preferences
    from core.active_profile_crypto import WindowsUserKeyProtector
    from core.protected_readable_export import export_readable, review_readable_export
    from frontend import ui_main_menu
    from frontend.ui_dialogs.recording_dialog import _encode_wav
    from store_main import LaunchOutcome, launch_store

    paths = store_main._windows_paths()
    require(paths.root == root / "TransToolsStore", "Unexpected protected profile path")
    logo = Path(ui_main_menu.__file__).resolve().parents[2] / "images" / "TransTools_logo.png"
    resources = [paths.contacts, i18n._LOCALES_DIR / "en.json", i18n._LOCALES_DIR / "es.json", logo]
    for path in resources:
        require(resource_blob(path) == RESOURCE_BLOBS[path.name], f"Resource hash mismatch: {path.name}")
    with Image.open(logo) as image:
        image.verify()
    require(bool(i18n._load_locale("en")) and bool(i18n._load_locale("es")), "Missing locale")
    # Tcl initialization without opening a window. A native Tk dialog is tested separately.
    tcl_version = str(tk.Tcl().eval("info patchlevel"))
    print("Resource hashes, locales, image and Tcl checked", flush=True)
    sounddevice = _load_sounddevice()  # import/PortAudio initialization only; never call rec() or open a stream
    portaudio = loaded_module_path(PORTAUDIO)
    require(portaudio is not None, "Missing PortAudio module")
    bundled_portaudio = bundled_portaudio_path()
    require(portaudio.resolve() == bundled_portaudio, "Loaded PortAudio path is not the bundled wheel member")
    require(Path(sounddevice._libname).resolve() == bundled_portaudio,
            "sounddevice selected a different PortAudio path")
    require(hashlib.sha256(portaudio.read_bytes()).hexdigest() == PORTAUDIO_SHA,
            "Unexpected PortAudio bytes: do not infer native provenance from import success")
    loaded_portaudio = [name for name in PORTAUDIO_VARIANTS if loaded_module_path(name, optional=True) is not None]
    require(loaded_portaudio == [PORTAUDIO], f"Unexpected loaded PortAudio modules: {loaded_portaudio}")
    print("Exact x64 non-ASIO PortAudio imported; no microphone opened", flush=True)

    t = np.arange(44100 * 2, dtype=np.float64) / 44100
    samples = (0.18 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    analysis = analyze_audio(samples, 44100)
    require(math.isfinite(analysis.pitch_mean_hz) and abs(analysis.pitch_mean_hz - 220) <= 8,
            "Synthetic pitch outside tolerance")
    require(math.isfinite(analysis.energy_rms) and analysis.energy_rms > 0, "Invalid synthetic RMS")
    from numba.np.ufunc import parallel as numba_parallel
    numba_threading_backend = (
        numba_parallel.threading_layer() if numba_parallel._is_initialized else None
    )
    wav = _encode_wav(samples, 44100)
    with wave.open(BytesIO(wav), "rb") as reader:
        require((reader.getnchannels(), reader.getsampwidth(), reader.getframerate(), reader.getnframes())
                == (1, 2, 44100, len(samples)), "Unexpected synthetic PCM WAV")
    print("Synthetic 44.1 kHz resample, pYIN, RMS and PCM WAV checked", flush=True)

    protector = WindowsUserKeyProtector()
    require(launch_store(paths, protector, confirm=lambda *_: False,
                         run=lambda *_: require(False, "Cancelled launch ran the service")) is LaunchOutcome.CANCELLED,
            "Cancel launch failed")
    require(not paths.root.exists(), "Cancelled launch created protected root")
    events, references, formats = [], [], []
    test_date = date(2026, 3, 2)

    def confirm(action, slot):
        events.append(action)
        return True

    def run(service, preferences):
        try:
            require(service.uses_protected_storage and service.needs_onboarding(), "Unexpected service profile")
            require(bool(service.get_contacts().get("national")), "Contacts not loaded")
            service.complete_onboarding(first_name="Synthetic diagnostic")
            reference = service.add_protected_recording(target_date=test_date, audio_wav=wav, analysis=analysis)
            references.append(reference)
            require(service.repository.read_recording(reference) == wav, "Encrypted WAV roundtrip failed")
            require(len(service.list_voice_records(include_sensitive=True)) == 1, "Missing synthetic voice record")
            for fmt, signature in (("csv", None), ("xlsx", b"PK"), ("pdf", b"%PDF-"), ("png", b"\x89PNG\r\n\x1a\n")):
                dest = root / f"synthetic.{fmt}"
                plan = review_readable_export(service, destination=dest, format=fmt,
                                              date_from=test_date, date_to=test_date)
                export_readable(service, plan, confirmed=True)
                payload = dest.read_bytes()
                require(bool(payload) and (signature is None or payload.startswith(signature)), f"Invalid {fmt} export")
                if fmt == "csv":
                    require(b"voice_samples" in payload and b"pitch_mean_hz" not in payload,
                            "CSV privacy summary mismatch")
                formats.append(fmt)
            preferences.save(preferences.load(), ProtectedPreferences(language="en"))
        except BaseException:
            traceback.print_exc()  # exclusively synthetic diagnostic, CI log, not a user-facing error
            raise

    require(launch_store(paths, protector, confirm=confirm, run=run) is LaunchOutcome.COMPLETED,
            "Native DPAPI protected launch failed")
    require(events == ["create", "select"] and len(references) == 1, "Unexpected consent or audio reference")
    require(get_active_protected_preferences() is None, "Session preferences did not close")
    require(not list(paths.root.rglob("*.wav")), "Plaintext WAV persisted in protected root")

    def reopen(service, preferences):
        try:
            require(not service.needs_onboarding(), "Synthetic onboarding not retained")
            require(preferences.load().preferences.language == "en", "Protected preference not retained")
            require(service.repository.read_recording(references[0]) == wav, "DPAPI reopen lost audio")
            require(len(service.list_voice_records(include_sensitive=True)) == 1, "DPAPI reopen lost record")
        except BaseException:
            traceback.print_exc()
            raise

    def no_consent(*_):
        raise RuntimeError("Unexpected consent on reopen")

    require(launch_store(paths, WindowsUserKeyProtector(), confirm=no_consent, run=reopen) is LaunchOutcome.COMPLETED,
            "Protected reopen with a fresh DPAPI instance failed")
    print("Native DPAPI, protected recording, reopen and CSV/XLSX/PDF/PNG checked", flush=True)
    result = {"mode": "frozen-diagnostic" if getattr(sys, "frozen", False) else "source-diagnostic",
            "resource_git_blobs": RESOURCE_BLOBS, "tcl_version": tcl_version,
            "portaudio_name": PORTAUDIO, "portaudio_path": str(portaudio.resolve()),
            "portaudio_sha256": PORTAUDIO_SHA, "loaded_portaudio_modules": loaded_portaudio,
            "microphone_opened": False,
            "numba_parallel_backend_initialized": numba_parallel._is_initialized,
            "numba_threading_backend": numba_threading_backend,
            "synthetic_pitch_hz": float(analysis.pitch_mean_hz), "synthetic_rms": float(analysis.energy_rms),
            "exports": formats, "dpapi_same_user_reopen": True, "installed_app": False}
    mode = os.environ.get("TT_CRT_PROBE_MODE")
    if mode:
        from crt_runtime_probe import run as crt_probe
        result["crt_probe"] = crt_probe(mode)
    return result


def main() -> None:
    require(os.name == "nt", "Windows required")
    require(len(sys.argv) == 2, "Supply one text report output path")
    output = Path(sys.argv[1]).resolve()
    with tempfile.TemporaryDirectory(prefix="tt-synthetic-") as temp:
        result = smoke(Path(temp).resolve())
    with output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
