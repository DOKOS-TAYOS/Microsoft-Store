"""Portable tests for the pure identity and WAV report logic."""
from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("combined_probe", HERE / "combined_probe.py")
combined_probe = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(combined_probe)


class CombinedProbeTests(unittest.TestCase):
    def test_expected_rows_binds_path_size_and_digest(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            modules = {}
            loaded = []
            for key, name in (("libsndfile", "libsndfile_x.dll"),
                              ("openblas_lp64", "libscipy_openblas_lp64.dll"),
                              ("openblas_ilp64", "libscipy_openblas64_.dll"),
                              ("portaudio", "libportaudio64bit.dll")):
                path = root / "_internal" / name
                path.parent.mkdir(parents=True, exist_ok=True)
                body = (key + " pinned bytes").encode()
                path.write_bytes(body)
                modules[key] = {"path": path.relative_to(root).as_posix(),
                                "sha256": hashlib.sha256(body).hexdigest(), "bytes": len(body)}
                loaded.append(path.resolve())
            expected = combined_probe.expected_rows({"modules": modules}, root)
            # A lexical root alias must not cause a false rejection (as on Windows
            # where tempfile may return a short path while resolve returns long names).
            alias = root / "_internal" / ".."
            self.assertEqual(combined_probe.expected_rows({"modules": modules}, alias), expected)
            verified = combined_probe.verify_loaded(expected, loaded, root)
            self.assertTrue(all(row["loaded"] for row in verified.values()))
            self.assertEqual(verified["libsndfile"]["sha256"], modules["libsndfile"]["sha256"])

    def test_rejects_hash_drift_and_path_escape(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            modules = {key: {"path": f"_internal/{key}.dll", "sha256": "0" * 64, "bytes": 1}
                       for key in ("libsndfile", "openblas_lp64", "openblas_ilp64", "portaudio")}
            (root / "_internal").mkdir()
            (root / "_internal/libsndfile.dll").write_bytes(b"x")
            with self.assertRaises(RuntimeError):
                combined_probe.expected_rows({"modules": modules}, root)
            modules["libsndfile"]["path"] = "../escape.dll"
            with self.assertRaises(RuntimeError):
                combined_probe.expected_rows({"modules": modules}, root)

    def test_rejects_competing_same_name_loaded_module(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "libsndfile_x.dll"
            path.write_bytes(b"pinned")
            identity = {"libsndfile": {"path": "libsndfile_x.dll", "sha256": hashlib.sha256(b"pinned").hexdigest(),
                                       "bytes": 6}}
            with self.assertRaises(RuntimeError):
                combined_probe.verify_loaded(identity, [path.resolve(), root / "elsewhere" / "libsndfile_x.dll"], root)

    def test_original_single_report_cli_delegates_to_probe(self):
        calls = []
        fake_probe = SimpleNamespace(main=lambda: calls.append("called"))
        with patch.dict(sys.modules, {"probe": fake_probe}):
            combined_probe.dispatch(["prior-report.json"])
        self.assertEqual(calls, ["called"])

    def test_pcm_summary_is_exact_and_fixture_scoped(self):
        import wave
        from io import BytesIO
        raw = BytesIO()
        with wave.open(raw, "wb") as writer:
            writer.setnchannels(1)
            writer.setsampwidth(2)
            writer.setframerate(22050)
            writer.writeframes(b"\x00\x80\x00\x00\x00\x7f")
        result = combined_probe.pcm_summary(raw.getvalue(), 22050, 3)
        self.assertEqual(result["pcm_sha256"], hashlib.sha256(b"\x00\x80\x00\x00\x00\x7f").hexdigest())
        self.assertEqual((result["frames"], result["sample_rate"], result["pcm_bytes"]), (3, 22050, 6))
        with self.assertRaises(RuntimeError):
            combined_probe.pcm_summary(raw.getvalue(), 44100, 3)


if __name__ == "__main__":
    unittest.main()
