"""Focused tests for Store-only, external-library-resistant PortAudio selection."""

from __future__ import annotations

import ctypes.util
import hashlib
import importlib
import json
import os
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import inspect_freeze
import store_portaudio


class StorePortAudioSelectionTests(unittest.TestCase):
    def _import_sounddevice(self, asio_enabled: bool) -> tuple[Path, bool, str | None]:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        package_root = root / "_sounddevice_data"
        library_dir = package_root / "portaudio-binaries"
        library_dir.mkdir(parents=True)
        library = library_dir / store_portaudio.PORTAUDIO_NAME
        library.write_bytes(b"synthetic reviewed-library fixture")
        expected_digest = hashlib.sha256(library.read_bytes()).hexdigest()

        package = types.ModuleType("_sounddevice_data")
        package.__path__ = [str(package_root)]  # type: ignore[attr-defined]
        existing_package = sys.modules.get("_sounddevice_data")
        sys.modules["_sounddevice_data"] = package
        self.addCleanup(self._restore_module, "_sounddevice_data", existing_package)

        source = (
            "import os\n"
            "from ctypes.util import find_library as _find_library\n"
            "_libname = _find_library('portaudio')\n"
            "_asio_was_present = 'SD_ENABLE_ASIO' in os.environ\n"
            "_external_lookup = _find_library(r'bin\\libportaudio-2.dll')\n"
            "_other_portaudio_lookup = _find_library('lib/libportaudio.dylib')\n"
            "_unrelated_lookup = _find_library('unrelated-probe')\n"
        )
        (root / "sounddevice.py").write_text(source, encoding="utf-8")
        sys.path.insert(0, str(root))
        self.addCleanup(self._remove_path, str(root))
        previous_environment = os.environ.get("SD_ENABLE_ASIO")
        if asio_enabled:
            os.environ["SD_ENABLE_ASIO"] = "1"
        else:
            os.environ.pop("SD_ENABLE_ASIO", None)
        self.addCleanup(self._restore_environment, previous_environment)

        previous_sounddevice = sys.modules.pop("sounddevice", None)
        self.addCleanup(self._restore_module, "sounddevice", previous_sounddevice)
        external_lookup = Mock(return_value="C:/external/portaudio.dll")
        original_finder = ctypes.util.find_library
        with (
            patch.object(store_portaudio, "PORTAUDIO_SHA256", expected_digest),
            patch.object(ctypes.util, "find_library", external_lookup),
        ):
            store_portaudio.install_store_portaudio()
            module = importlib.import_module("sounddevice")
            self.assertIs(ctypes.util.find_library, external_lookup)
            external_lookup.assert_called_once_with("unrelated-probe")
            self.assertIsNone(module._other_portaudio_lookup)
            self.assertEqual(module._unrelated_lookup, "C:/external/portaudio.dll")
        self.assertIs(ctypes.util.find_library, original_finder)
        self.assertIsNotNone(original_finder)
        if asio_enabled:
            self.assertEqual(os.environ.get("SD_ENABLE_ASIO"), "1")
        else:
            self.assertNotIn("SD_ENABLE_ASIO", os.environ)
        return Path(module._libname), module._asio_was_present, module._external_lookup

    def test_selects_bundled_x64_dll_when_asio_is_absent(self) -> None:
        selected, asio_was_present, external_lookup = self._import_sounddevice(
            asio_enabled=False
        )
        self.assertEqual(selected.name, store_portaudio.PORTAUDIO_NAME)
        self.assertEqual(selected.parent.name, "portaudio-binaries")
        self.assertFalse(asio_was_present)
        self.assertIsNone(external_lookup)

    def test_selects_bundled_x64_dll_when_asio_is_present(self) -> None:
        selected, asio_was_present, external_lookup = self._import_sounddevice(
            asio_enabled=True
        )
        self.assertEqual(selected.name, store_portaudio.PORTAUDIO_NAME)
        self.assertEqual(selected.parent.name, "portaudio-binaries")
        self.assertTrue(asio_was_present)
        self.assertIsNone(external_lookup)

    def test_failed_import_retry_cannot_bypass_store_selector(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            package_root = root / "_sounddevice_data"
            library = (
                package_root / "portaudio-binaries" / store_portaudio.PORTAUDIO_NAME
            )
            library.parent.mkdir(parents=True)
            library.write_bytes(b"reviewed DLL fixture")
            package = types.ModuleType("_sounddevice_data")
            package.__path__ = [str(package_root)]  # type: ignore[attr-defined]
            source = root / "sounddevice.py"
            source.write_text(
                "from ctypes.util import find_library as _find_library\n"
                "from pathlib import Path\n"
                "_libname = _find_library('portaudio')\n"
                "if not Path(__file__).with_suffix('.ready').is_file():\n"
                "    raise ImportError('synthetic first load failure')\n"
                "if not Path(__file__).with_suffix('.valid').is_file():\n"
                "    _libname = 'C:/unexpected/portaudio.dll'\n",
                encoding="utf-8",
            )
            old_module = sys.modules.pop("sounddevice", None)
            self.addCleanup(self._restore_module, "sounddevice", old_module)
            old_package = sys.modules.get("_sounddevice_data")
            sys.modules["_sounddevice_data"] = package
            self.addCleanup(self._restore_module, "_sounddevice_data", old_package)
            sys.path.insert(0, str(root))
            self.addCleanup(self._remove_path, str(root))
            external_lookup = Mock(return_value="C:/external/portaudio.dll")
            with (
                patch.object(
                    store_portaudio,
                    "PORTAUDIO_SHA256",
                    hashlib.sha256(library.read_bytes()).hexdigest(),
                ),
                patch.object(ctypes.util, "find_library", external_lookup),
            ):
                store_portaudio.install_store_portaudio()
                try:
                    with self.assertRaisesRegex(
                        ImportError, "synthetic first load failure"
                    ):
                        importlib.import_module("sounddevice")
                    self.assertIs(ctypes.util.find_library, external_lookup)
                    source.with_suffix(".ready").touch()
                    with self.assertRaisesRegex(
                        ImportError, "did not select the reviewed bundled PortAudio DLL"
                    ):
                        importlib.import_module("sounddevice")
                    self.assertIs(ctypes.util.find_library, external_lookup)
                    source.with_suffix(".valid").touch()
                    imported = importlib.import_module("sounddevice")
                    self.assertEqual(
                        Path(imported._libname).resolve(), library.resolve()
                    )
                    self.assertEqual(external_lookup.call_count, 0)
                    self.assertIs(ctypes.util.find_library, external_lookup)
                finally:
                    for finder in tuple(sys.meta_path):
                        if isinstance(finder, store_portaudio._SoundDeviceFinder):
                            finder.remove()

    def test_rejects_sounddevice_imported_before_store_selector(self) -> None:
        previous = sys.modules.get("sounddevice")
        sys.modules["sounddevice"] = types.ModuleType("sounddevice")
        self.addCleanup(self._restore_module, "sounddevice", previous)
        with self.assertRaisesRegex(
            RuntimeError, "before the Store PortAudio selector"
        ):
            store_portaudio.install_store_portaudio()

    def test_prunes_every_non_target_portaudio_library(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            directory = (
                root
                / "TransTools"
                / "_internal"
                / "_sounddevice_data"
                / "portaudio-binaries"
            )
            directory.mkdir(parents=True)
            selected = directory / inspect_freeze.PORTAUDIO_NAME
            selected.write_bytes(self._pe_image(0x8664))
            expected_digest = hashlib.sha256(selected.read_bytes()).hexdigest()
            for name in inspect_freeze.PORTAUDIO_VARIANTS - {
                inspect_freeze.PORTAUDIO_NAME
            }:
                (directory / name).write_bytes(b"synthetic unused PortAudio variant")
            (directory / "libportaudio.dylib").write_bytes(
                b"synthetic non-Windows PortAudio"
            )
            report = root / "portaudio.json"

            with patch.object(inspect_freeze, "PORTAUDIO_SHA256", expected_digest):
                inspect_freeze.prune_portaudio(root, report)

            remaining = sorted(path.name for path in directory.glob("libportaudio*"))
            self.assertEqual(remaining, [inspect_freeze.PORTAUDIO_NAME])
            self.assertEqual(
                len(json.loads(report.read_text(encoding="utf-8"))["removed"]), 6
            )

    def test_inventory_rejects_non_x64_pe_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "TransTools"
            portaudio_dir = (
                root / "_internal" / "_sounddevice_data" / "portaudio-binaries"
            )
            portaudio_dir.mkdir(parents=True)
            selected = portaudio_dir / inspect_freeze.PORTAUDIO_NAME
            selected.write_bytes(self._pe_image(0x8664))
            expected_digest = hashlib.sha256(selected.read_bytes()).hexdigest()
            self._write_file(root / "TransTools.exe", self._pe_image(0x8664))
            self._write_file(
                root / "_internal" / "unexpected.dat", self._pe_image(0x014C)
            )
            self._write_file(root / "images" / "TransTools_logo.png", b"synthetic logo")
            self._write_file(root / "_internal" / "data" / "contacts.json", b"{}")
            self._write_file(root / "_internal" / "locales" / "en.json", b"{}")
            self._write_file(root / "_internal" / "locales" / "es.json", b"{}")

            with (
                patch.object(inspect_freeze, "PORTAUDIO_SHA256", expected_digest),
                self.assertRaisesRegex(ValueError, "Non-x64 PE files remain"),
            ):
                inspect_freeze.inventory(
                    root, "TransTools.exe", root.parent / "inventory.json"
                )

    @staticmethod
    def _write_file(path: Path, content: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    @staticmethod
    def _pe_image(machine: int) -> bytes:
        header = bytearray(256)
        header[:2] = b"MZ"
        header[60:64] = (64).to_bytes(4, "little")
        header[64:68] = b"PE\0\0"
        header[68:70] = machine.to_bytes(2, "little")
        return bytes(header)

    @staticmethod
    def _remove_path(path: str) -> None:
        if path in sys.path:
            sys.path.remove(path)

    @staticmethod
    def _restore_environment(previous: str | None) -> None:
        if previous is None:
            os.environ.pop("SD_ENABLE_ASIO", None)
        else:
            os.environ["SD_ENABLE_ASIO"] = previous

    @staticmethod
    def _restore_module(name: str, previous: types.ModuleType | None) -> None:
        if previous is None:
            sys.modules.pop(name, None)
        else:
            sys.modules[name] = previous


if __name__ == "__main__":
    unittest.main()
