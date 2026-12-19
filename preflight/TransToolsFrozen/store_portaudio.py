"""Store-only deterministic selection of the reviewed Windows PortAudio DLL."""

from __future__ import annotations

import ctypes.util
import hashlib
import sys
from importlib import import_module
from importlib.abc import Loader, MetaPathFinder
from importlib.machinery import ModuleSpec
from pathlib import Path
from types import ModuleType
from typing import Any

PORTAUDIO_NAME = "libportaudio64bit.dll"
PORTAUDIO_SHA256 = "ec080194f01e4095c7fb43dbd7ed05af922c5b34295056a9ff56782741d65481"


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def bundled_portaudio_path() -> Path:
    """Resolve and verify the one PortAudio DLL allowed by the Store build."""
    package = import_module("_sounddevice_data")
    candidates = [
        Path(package_path) / "portaudio-binaries" / PORTAUDIO_NAME
        for package_path in package.__path__
    ]
    candidates = [
        candidate.resolve() for candidate in candidates if candidate.is_file()
    ]
    if len(candidates) != 1:
        raise ImportError(
            f"Expected one bundled {PORTAUDIO_NAME}, found {len(candidates)}"
        )

    library = candidates[0]
    if sha256(library) != PORTAUDIO_SHA256:
        raise ImportError(
            "Bundled PortAudio does not match the reviewed sounddevice 0.5.6 DLL"
        )

    if getattr(sys, "frozen", False):
        bundle_root = Path(getattr(sys, "_MEIPASS", "")).resolve()
        try:
            library.relative_to(bundle_root)
        except ValueError as exc:
            raise ImportError(
                "Bundled PortAudio resolved outside the frozen Store application"
            ) from exc
    return library


class _SoundDeviceLoader(Loader):
    def __init__(
        self, loader: Loader, library: Path, finder: _SoundDeviceFinder
    ) -> None:
        self._loader = loader
        self._library = library
        self._finder = finder

    def create_module(self, spec: ModuleSpec) -> ModuleType | None:
        create = getattr(self._loader, "create_module", None)
        return create(spec) if create is not None else None

    def exec_module(self, module: ModuleType) -> None:
        original_find_library = ctypes.util.find_library

        def find_library(name: str) -> str | None:
            # sounddevice tries this portable name before its SD_ENABLE_ASIO fallback.
            # Returning the absolute wheel path avoids both external lookup and ASIO selection.
            if name == "portaudio":
                return str(self._library)
            if name in (r"bin\libportaudio-2.dll", "lib/libportaudio.dylib"):
                return None
            return original_find_library(name)

        ctypes.util.find_library = find_library
        try:
            self._loader.exec_module(module)
        finally:
            ctypes.util.find_library = original_find_library

        selected = getattr(module, "_libname", None)
        if not isinstance(selected, str) or Path(selected).resolve() != self._library:
            raise ImportError(
                "sounddevice did not select the reviewed bundled PortAudio DLL"
            )
        # A failed import can be retried by the recording worker. Keep the
        # selector installed until a verified import completes successfully.
        self._finder.remove()

    def __getattr__(self, name: str) -> Any:
        return getattr(self._loader, name)


class _SoundDeviceFinder(MetaPathFinder):
    def __init__(self) -> None:
        self._searching = False

    def remove(self) -> None:
        if self in sys.meta_path:
            sys.meta_path.remove(self)

    def find_spec(
        self,
        fullname: str,
        path: list[str] | None = None,
        target: ModuleType | None = None,
    ) -> ModuleSpec | None:
        if fullname != "sounddevice":
            return None
        if self._searching:
            raise ImportError("Recursive Store sounddevice resolution")

        self._searching = True
        try:
            library = bundled_portaudio_path()
            for finder in tuple(sys.meta_path):
                if finder is self:
                    continue
                find_spec = getattr(finder, "find_spec", None)
                if find_spec is None:
                    continue
                spec = find_spec(fullname, path, target)
                if spec is not None:
                    if spec.loader is None:
                        raise ImportError("sounddevice has no executable module loader")
                    spec.loader = _SoundDeviceLoader(spec.loader, library, self)
                    return spec
        finally:
            self._searching = False
        raise ModuleNotFoundError("Could not locate the bundled sounddevice module")


def install_store_portaudio() -> None:
    """Install the one-import override used only by the Store frozen build."""
    if "sounddevice" in sys.modules:
        raise RuntimeError(
            "sounddevice was imported before the Store PortAudio selector"
        )
    if any(isinstance(finder, _SoundDeviceFinder) for finder in sys.meta_path):
        return
    sys.meta_path.insert(0, _SoundDeviceFinder())
