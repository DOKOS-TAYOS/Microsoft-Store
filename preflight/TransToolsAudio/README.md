# TransTools libsndfile source diagnostic

This diagnostic implements the proposed r156 codec-reduction experiment without selecting or replacing a release library. It is intentionally separate from the existing frozen preflight and Store package recipes.

- Source: exact libsndfile commit `9d22c2a71d06a2d23c6c2e1bf55a4b806368f25a`, tree `d213b17aa36d1396a8b014fea2916536f08b7acb`. Build from a Git archive, not checkout-dependent line endings. This is a proposed serviced-source candidate, not an asserted security fix for every advisory.
- One hosted Windows 2025 x64 job: require CMake 3.31.6, VS 2022/v143 from the installed 14.44 family, SDK 10.0.26100.0, and CPython 3.12.10 x64. Discover and explicitly select the exact installed toolset patch before configuring; record actual tool hashes and versions. The floating hosted image is not an immutable toolchain or minimum Windows version validation.
- Disable external codec features and package discovery; static tests and the candidate shared DLL both use the same flags and dynamic Release CRT. Confirm generated configuration and compiler selection. Run upstream CTest in the static configuration, and retain actual shared-library link map and PE import/delay-import/export evidence. Static map name checks are not complete source licensing or binary safety proof.
- Reacquire the existing hash-locked runtime, install offline into two disposable environments, and check both original DLL copies before staging only the new DLL in one environment. The original verified wheel and lock are unchanged. PE inspection uses only the existing exact pefile tool-lock entry in a separate env.
- Run the actual legacy and protected WAV writers in fresh processes on finite mono PCM fixtures. Verify the module holding SoundFile's CFFI function address and all matching named loaded modules, not just a reported version or a file existing on disk. Compare PCM frame digests and shape/rate, report container-only differences, and require unchanged synthetic pYIN/RMS. Independently run the existing protected source workflow (DPAPI, persistence/reopen and four export formats) in a third process with the candidate DLL's loaded-module path and hash verified again.
- Only allowlisted text evidence is uploaded. No executables, DLLs, wheel files, recordings, profiles, MSIX, installation, real device capture, GUI acceptance or production packaging. Do not select the resulting DLL for distribution until actual diagnostic results, security, linkage, corresponding source/relink/notice, CRT redistribution and Store terms are reviewed. Existing minimum-OS and real installed/device acceptance gates remain.

## Portable helper tests

```sh
python -m unittest discover -s preflight/TransToolsAudio -p 'test_*.py' -v
```

These synthetic tests exercise comparison failures, PCM integrity, loaded-path and hash gate logic, static PE-report decisions, CMake configuration and link-map rejection logic. They do not execute Win32 APIs or build/load either DLL. The path-scoped GitHub Actions workflow is the Windows diagnostic.
