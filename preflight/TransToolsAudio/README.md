# TransTools libsndfile source diagnostic

This diagnostic implements the proposed r156 codec-reduction experiment without selecting or replacing a release library. It is intentionally separate from the existing frozen preflight and Store package recipes.

- Source: exact libsndfile commit `9d22c2a71d06a2d23c6c2e1bf55a4b806368f25a`, tree `d213b17aa36d1396a8b014fea2916536f08b7acb`. Build from a Git archive, not checkout-dependent line endings. This is a proposed serviced-source candidate, not an asserted security fix for every advisory.
- One hosted Windows 2025 x64 job: require CMake 4.5.0, VS 2026/v145 from the installed 14.52 family, SDK 10.0.26100.0, and CPython 3.12.10 x64. Discover and explicitly select the exact installed toolset patch before configuring; record actual tool hashes and versions. The floating hosted image is not an immutable toolchain or minimum Windows version validation.
- Disable external codec features and package discovery; static tests and the candidate shared DLL both use the same flags and dynamic Release CRT. Confirm generated configuration and compiler selection. Run upstream CTest in the static configuration, and retain actual shared-library link map and PE import/delay-import/export evidence. Static map name checks are not complete source licensing or binary safety proof.
- Reacquire the existing hash-locked runtime, install offline into two disposable environments, and check both original DLL copies before staging only the new DLL in one environment. The original verified wheel and lock are unchanged. PE inspection uses only the existing exact pefile tool-lock entry in a separate env.
- Run the actual legacy and protected WAV writers in fresh processes on finite mono PCM fixtures. Verify the module holding SoundFile's CFFI function address and all matching named loaded modules, not just a reported version or a file existing on disk. Compare each report against the exact owner-reviewed original/candidate PCM and canonical WAV reference on the three synthetic fixtures, including shape/rate; report all observed changes, reject any difference beyond the reviewed model, and require unchanged synthetic pYIN/RMS. Independently run the existing protected source workflow (DPAPI, persistence/reopen and four export formats) in a third process with the candidate DLL's loaded-module path and hash verified again.
- Only allowlisted text evidence is uploaded. No executables, DLLs, wheel files, recordings, profiles, MSIX, installation, real device capture, GUI acceptance or production packaging. Do not select the resulting DLL for distribution until actual diagnostic results, security, linkage, corresponding source/relink/notice, CRT redistribution and Store terms are reviewed. Existing minimum-OS and real installed/device acceptance gates remain.

## Hosted runner correction

Initial [run 50795209115](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/50795209115), code commit `a3df92f3bcb74e33660aa701d5f32f9645ba0759`, passed the 12 helper tests on Windows and stopped before compiling because the actual image was `windows-2025-vs2026`, version `20261213.340.1`, with CMake 4.5.0, not the generic Windows 2025 manifest's 3.31.6. No candidate or artifact was produced. The exact [observed image manifest](https://github.com/actions/runner-images/blob/win25-vs2026/20261213.340/images/windows/Windows2025-VS2026-Readme.md) lists Visual Studio 2026 18.13.12503.80 and SDK 10.0.26100.0; [CMake 4.5 supports generator VS 18 2026/v145](https://cmake.org/cmake/help/v4.5/generator/Visual%20Studio%2018%202026.html). The correction selects that observed toolchain family, retains the actual installed toolset patch/hash check and records runner-selection evidence even on early guard failure. Trigger only the new scoped diagnostic; no duplicate source compilation occurred.

## Reviewed quantizer gate and replay (r158)

The subsequent [run 50795648986](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/50795648986) completed all native and protected-source checks but failed its original bit-identical PCM comparison. The exact artifact and explanation are in the [r157 evidence](../../docs/TT_AUDIO_NATIVE_SOURCE_REVIEW.md#r157-hosted-libsndfile-build-strict-pcm-gate-and-scoped-postflight). The owner explicitly approved the observed upstream quantizer change for this scoped synthetic comparison only.

`pcm_reference.py` now independently regenerates the reviewed original and candidate sample bytes with Python standard-library float32 scaling/rounding and exact canonical PCM WAVE header construction. Both models must reproduce the independently observed r157 golden PCM and full-container hashes; the modeled delta can only be 0 or +1 PCM16 LSB in these exact inputs. The gate checks every observed field/hash in both file and memory routes, the exact original/candidate format sets, original native identity, locked versions, protected process/candidate identity, and identical numerical analysis across all three processes. It does **not** accept arbitrary hash differences or a general one-LSB tolerance; an unrelated container change must fail.

Replay with the three JSON reports selected from the verified original text-only ZIP (no DLL execution or rebuild):

```sh
python preflight/TransToolsAudio/wave_diagnostic.py compare baseline-wave.json candidate-wave.json protected-source.json reviewed-comparison.json
```

Local r158 replay against the original ZIP passed with no unexpected differences; all 19 portable helper tests passed. This is postflight validation of the new comparison logic, not a new successful Windows build or a retrospective change to the original failed run. No additional native compilation is necessary merely to replay the existing exact reports. Before integration, validate the revised comparison in the first complete hosted run of the final code, since the original strict end-to-end check failed. Do not repeat equivalent native builds merely to recheck the retained evidence.

## Portable helper tests

```sh
python -m unittest discover -s preflight/TransToolsAudio -p 'test_*.py' -v
```

These synthetic tests exercise comparison failures, PCM integrity, loaded-path and hash gate logic, static PE-report decisions, CMake configuration and link-map rejection logic. They do not execute Win32 APIs or build/load either DLL. The path-scoped GitHub Actions workflow is the Windows diagnostic.
