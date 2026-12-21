"""Portable synthetic tests of gates; Windows native APIs/build remain CI-only."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import wave

from native_audit import OFF_FLAGS, OPTIONAL_PACKAGES, compare_pe, verify_config, verify_map
from pcm_reference import GOLDEN, historical_pcm, nearest_pcm, reviewed_pcm_reference
from wave_diagnostic import (
    BASELINE_FORMATS, BASELINE_SHA, LOCKED_VERSIONS, REMOVED_FORMATS,
    compare, pcm_summary, sha256, verify_loaded,
)


def wav_bytes(pcm: bytes, rate: int = 44100) -> bytes:
    stream = BytesIO()
    with wave.open(stream, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(rate)
        writer.writeframes(pcm)
    return stream.getvalue()


def reports():
    reference = reviewed_pcm_reference()
    baseline = {
        "role": "baseline",
        "dll": {"sha256": BASELINE_SHA, "actual_path_verified": True, "competing_named_modules": 0,
                "relative_path": "_soundfile_data/libsndfile_x64.dll", "libsndfile_version": "1.2.2"},
        "versions": deepcopy(LOCKED_VERSIONS),
        "available_formats": sorted(BASELINE_FORMATS),
        "fixtures": {name: {route: deepcopy(model["baseline"]) for route in ("memory", "file")}
                     for name, model in reference.items()},
        "tone_pitch_hz": 220.0, "tone_rms": 0.12, "microphone_opened": False, "installed": False,
    }
    candidate = deepcopy(baseline)
    candidate["role"] = "candidate"
    candidate["dll"]["sha256"] = "a" * 64
    candidate["available_formats"] = sorted(BASELINE_FORMATS - REMOVED_FORMATS)
    candidate["fixtures"] = {name: {route: deepcopy(model["candidate"]) for route in ("memory", "file")}
                             for name, model in reference.items()}
    protected = {
        "dll": deepcopy(candidate["dll"]),
        "protected_source_probe": {"dpapi_same_user_reopen": True, "microphone_opened": False,
                                   "installed_app": False, "exports": ["csv", "xlsx", "pdf", "png"],
                                   "mode": "source-diagnostic", "synthetic_pitch_hz": 220.0,
                                   "synthetic_rms": 0.12}
    }
    return baseline, candidate, protected


class WaveTests(unittest.TestCase):
    def test_exact_pcm_summary(self):
        data = b"\x00\x00\xff\x7f"
        result = pcm_summary(wav_bytes(data), 44100, 2)
        self.assertEqual(result["pcm_sha256"], sha256(data))
        self.assertEqual(result["pcm_bytes"], 4)

    def test_truncated_or_wrong_rate_fails(self):
        data = wav_bytes(b"\x00\x00" * 5)
        with self.assertRaises(RuntimeError):
            pcm_summary(data[:-2], 44100, 5)
        with self.assertRaises(RuntimeError):
            pcm_summary(data, 22050, 5)

    def test_exact_reviewed_reference(self):
        reference = reviewed_pcm_reference()
        for name, model in reference.items():
            self.assertEqual(tuple((model[role]["pcm_sha256"], model[role]["container_sha256"])
                                   for role in ("baseline", "candidate")), GOLDEN[name])
        self.assertEqual(reference["silence"]["changed_samples"], 0)
        self.assertEqual(reference["pcm_boundary"]["changed_samples"], 1)
        self.assertEqual(reference["tone"]["changed_samples"], 44080)
        self.assertEqual(reference["tone"]["max_delta_lsb"], 1)
        self.assertEqual(historical_pcm(-1/65536), -1)
        self.assertEqual(nearest_pcm(-1/65536), 0)

    def test_reviewed_candidate(self):
        result = compare(*reports())
        self.assertTrue(result["pass"])
        self.assertTrue(result["reviewed_model_match"])
        self.assertFalse(result["matched_pcm"])
        self.assertEqual(result["changed_pcm"], ["pcm_boundary/memory", "pcm_boundary/file",
                                                 "tone/memory", "tone/file"])
        self.assertEqual(result["changed_containers"], result["changed_pcm"])
        self.assertEqual(result["removed_formats"], ["FLAC", "MP3", "OGG"])

    def test_container_difference_beyond_model_fails(self):
        a,b,c = reports()
        b["fixtures"]["tone"]["file"]["container_sha256"] = "b" * 64
        result = compare(a,b,c)
        self.assertFalse(result["pass"])
        self.assertIn("candidate/tone/file/container_sha256", result["unexpected_differences"])

    def test_pcm_or_numeric_mismatch_fails(self):
        a,b,c = reports()
        b["fixtures"]["silence"]["memory"]["pcm_sha256"] = "b" * 64
        self.assertFalse(compare(a,b,c)["pass"])
        a,b,c = reports()
        b["tone_pitch_hz"] = 220.01
        self.assertFalse(compare(a,b,c)["pass"])

    def test_original_digest_in_candidate_does_not_pass_for_changed_fixture(self):
        a,b,c = reports()
        b["fixtures"]["tone"]["file"] = deepcopy(a["fixtures"]["tone"]["file"])
        self.assertFalse(compare(a,b,c)["pass"])

    def test_both_arms_wrong_metadata_fail(self):
        a,b,c = reports()
        a["fixtures"]["silence"]["memory"]["sample_rate"] = 22050
        b["fixtures"]["silence"]["memory"]["sample_rate"] = 22050
        result = compare(a,b,c)
        self.assertFalse(result["pass"])
        self.assertIn("baseline/silence/memory/sample_rate", result["unexpected_differences"])

    def test_original_wrong_pcm_fails(self):
        a,b,c = reports()
        a["fixtures"]["tone"]["memory"]["pcm_sha256"] = "b" * 64
        self.assertFalse(compare(a,b,c)["pass"])

    def test_protected_analysis_mismatch_fails(self):
        a,b,c = reports()
        c["protected_source_probe"]["synthetic_rms"] = .121
        self.assertFalse(compare(a,b,c)["pass"])

    def test_wrong_library_or_missing_protected_evidence_fails(self):
        a,b,c = reports()
        b["dll"]["actual_path_verified"] = False
        with self.assertRaises(RuntimeError):
            compare(a,b,c)
        a,b,c = reports()
        c["dll"]["sha256"] = BASELINE_SHA
        with self.assertRaises(RuntimeError):
            compare(a,b,c)

    def test_external_codec_or_unapproved_format_change_fails(self):
        a,b,c = reports()
        b["available_formats"].append("MP3")
        with self.assertRaises(RuntimeError):
            compare(a,b,c)
        a,b,c = reports()
        b["available_formats"].remove("AIFF")
        with self.assertRaises(RuntimeError):
            compare(a,b,c)
        a,b,c = reports()
        b["available_formats"].append("UNKNOWN")
        with self.assertRaises(RuntimeError):
            compare(a,b,c)

    def test_changed_runtime_versions_fail_even_if_both_arms_match(self):
        a,b,c = reports()
        a["versions"]["numpy"] = b["versions"]["numpy"] = "2.3.5"
        with self.assertRaises(RuntimeError):
            compare(a,b,c)

    def test_missing_route_fails(self):
        a,b,c = reports()
        b["fixtures"]["tone"].pop("memory")
        with self.assertRaises(RuntimeError):
            compare(a,b,c)

    def test_real_path_and_hash_gate_including_competitor(self):
        with tempfile.TemporaryDirectory() as d:
            target = Path(d) / "libsndfile_x64.dll"
            target.write_bytes(b"synthetic identity, not PE")
            sf = type("FakeSF", (), {"__libsndfile_version__": "1.2.2"})()
            expected = sha256(target.read_bytes())
            with patch("wave_diagnostic.loaded_soundfile_paths", return_value=(target, {target})):
                self.assertEqual(verify_loaded(sf,target,expected)["sha256"], expected)
                with self.assertRaises(RuntimeError):
                    verify_loaded(sf,target,"f"*64)
            competitor = Path(d) / "libsndfile.dll"
            with patch("wave_diagnostic.loaded_soundfile_paths", return_value=(target, {target,competitor})):
                with self.assertRaises(RuntimeError):
                    verify_loaded(sf,target,expected)
            with patch("wave_diagnostic.loaded_soundfile_paths", return_value=(competitor, {competitor})):
                with self.assertRaises(RuntimeError):
                    verify_loaded(sf,target,expected)


class NativeTests(unittest.TestCase):
    def pe_pair(self):
        a = {"sha256": BASELINE_SHA, "named_exports": ["sf_version_string","sf_open_virtual","sf_close"],
             "imports": [], "delay_imports": []}
        b = deepcopy(a)
        b["sha256"] = "a"*64
        b["imports"] = [{"dll":"kernel32.dll"}, {"dll":"api-ms-win-crt-runtime-l1-1-0.dll"}]
        return a,b

    def test_missing_export_or_unexpected_delay_import(self):
        a,b = self.pe_pair()
        self.assertTrue(compare_pe(a,b)["pass"])
        b["named_exports"].remove("sf_close")
        self.assertEqual(compare_pe(a,b)["missing_sf_exports"], ["sf_close"])
        b["delay_imports"].append({"dll":"libmpg123.dll"})
        self.assertEqual(compare_pe(a,b)["unexpected_candidate_imports"], ["libmpg123.dll"])

    def test_map_rejects_external_static_library_not_internal_object(self):
        text = "Publics by Value Rva+Base Lib:Object\n 0001:0000 symbol 12345678 f sndfile:flac.obj\n"
        self.assertEqual(verify_map(text)["object_entries"], 1)
        with self.assertRaises(RuntimeError):
            verify_map(text+" 0001:0001 symbol 12345679 f libFLAC.lib:stream.obj\n")
        with self.assertRaises(RuntimeError):
            verify_map(text+" 0001:0001 symbol 12345679 f libFLAC:stream.obj\n")

    def config_fixture(self, shared=True):
        vals = {name:"OFF" for name in OFF_FLAGS}
        vals.update({f"CMAKE_DISABLE_FIND_PACKAGE_{name}":"TRUE" for name in OPTIONAL_PACKAGES})
        vals.update({"BUILD_SHARED_LIBS":"ON" if shared else "OFF",
                     "BUILD_TESTING":"OFF" if shared else "ON",
                     "CMAKE_MSVC_RUNTIME_LIBRARY":"MultiThreadedDLL","CMAKE_POLICY_DEFAULT_CMP0091":"NEW",
                     "CMAKE_GENERATOR":"Visual Studio 18 2026",
                     "CMAKE_GENERATOR_PLATFORM":"x64,version=10.0.26100.0",
                     "CMAKE_GENERATOR_TOOLSET":"v145,host=x64,version=14.52.37029"})
        cache = "\n".join(f"{key}:STRING={value}" for key,value in vals.items())
        config = "#define HAVE_EXTERNAL_XIPH_LIBS 0\n#define HAVE_MPEG 0\n"
        project = """<Project xmlns="http://schemas.microsoft.com/developer/msbuild/2003">
<ItemDefinitionGroup Condition="'$(Configuration)|$(Platform)'=='Release|x64'">
<ClCompile><RuntimeLibrary>MultiThreadedDLL</RuntimeLibrary></ClCompile>
<Link><GenerateMapFile>true</GenerateMapFile><AdditionalDependencies>kernel32.lib;%(AdditionalDependencies)</AdditionalDependencies></Link>
</ItemDefinitionGroup></Project>"""
        return cache,config,project

    def test_config_checks_shared_and_static(self):
        for shared in (True,False):
            self.assertEqual(verify_config(*self.config_fixture(shared),shared)["shared"],shared)

    def test_config_rejects_effective_codec_or_static_crt(self):
        cache, config, project = self.config_fixture()
        with self.assertRaises(RuntimeError):
            verify_config(cache,config.replace("HAVE_MPEG 0","HAVE_MPEG 1"),project,True)
        with self.assertRaises(RuntimeError):
            verify_config(cache,config,project.replace("MultiThreadedDLL","MultiThreaded"),True)
        with self.assertRaises(RuntimeError):
            verify_config(cache,config,project.replace("kernel32.lib","kernel32.lib;libmp3lame.lib"),True)
        with self.assertRaises(RuntimeError):
            verify_config(cache+"\nCMAKE_TOOLCHAIN_FILE:FILEPATH=vcpkg.cmake",config,project,True)


if __name__ == "__main__":
    unittest.main()
