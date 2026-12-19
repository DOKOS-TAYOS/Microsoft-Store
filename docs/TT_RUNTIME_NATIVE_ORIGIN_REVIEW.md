# TransTools Windows native provenance and dependency review (r151)

## r151: static native dependency diagnostic

### Inputs and scope

The repository was based on main r150 (8a145a1 docs: plan TransTools native runtime normalization (#79)). The only available prior TransTools build evidence was the text-only r147 artifact, not a reusable executable/DLL tree. A single local, windowed diagnostic freeze was therefore made from the pinned TransTools commit bf741382ab2c4202d33339acede164f1371d7e9f (tree 3d07e532fb1b644efd50df9c8ee9725e61236b06), CPython 3.12.10 x64, runtime lock SHA-256 2f5ff23549cc1ea30f2d2aee69189b4635e478700f714ee0a9ed22d429c63c7c, freezer lock SHA-256 6061fea797e9a8654b57911f7ff9ec23e5ab158e8418f158cdb5815a7ba96fb6, PyInstaller 6.22.3. Installed locked dependencies passed pip check; no lock or application source was changed.

The host was Windows 11 Home 26H2 x64, NT build 10.0.26300.10253. This is the exact host checked. No Windows 10 build 19041 test was performed, so r150's proposed 19041 floor is not validated. The earlier r149 reference comparison was not repeated. The complete sanitized static import and host-resolution record is [tt-native-dependencies-r151.json](evidence/tt-native-dependencies-r151.json); paths in that report are payload-relative.

### Frozen-tree discrepancy and validity

The local output contains 332 PE files: 328 x64, two x86 and two ARM64. It contains all six sounddevice PortAudio binaries, including the five variants intended for later pruning. This differs from r147, whose text artifact recorded 329 PE files and all were x64. No PortAudio pruning procedure was run.

The local PowerShell invocation omitted the workflow step that places preflight/TransToolsFrozen on PYTHONPATH. PyInstaller therefore recorded store_portaudio as a missing import from store_portaudio_hook.py. Since the hook calls that module at frozen startup, this output is not a valid Store build and cannot prove deterministic PortAudio selection. There was no second freeze. PyInstaller also reported that it could not resolve tbb12.dll for Numba's tbbpool.cp312-win_amd64.pyd; the locked Numba source dynamically loads tbb12.dll when its TBB backend is selected. Whether this optional backend is reached or needed by TransTools remains unverified. These warnings block using this particular freeze as final-payload evidence.

### Import consumers and current-host resolution

The read-only PE scan parsed both normal and delay imports for every native PE; it found no parse errors and no delay-import records for the target runtime families. The 43 API-set contracts have static consumers and required symbols listed individually in the JSON record. On this host, scripts/system_runtime.py's read-only imports_for results agreed with the independent PE scan, and all 43 API-set contracts resolved with every recorded imported symbol. Their host modules were kernelbase.dll (24 contracts), ucrtbase.dll (14 CRT contracts), kernel32.dll (4) and ntdll.dll (1). The app-local _internal/ucrtbase.dll had no direct PE import by that filename; the CRT API-set contracts are the consumers that resolve to the OS ucrtbase.dll here. This only proves the current host's loader and exports, not a clean Windows image or build 19041.

| Runtime family | Frozen copies / direct consumers | Required symbols in the import table | Current-host observation |
| --- | --- | --- | --- |
| UCRTBASE and 43 API sets | One app-local ucrtbase.dll (zero direct filename consumers); 43 API-set contracts | Each contract's consumer paths and symbols are in the JSON evidence. The CRT contract symbols were resolved to OS UCRT on this host. | All 43 contracts and symbols resolved on Windows 11 build 26300.10253. This is consistent with OS resolution for these contracts on the tested host; it does not validate the proposed minimum OS. Do not substitute sampled system DLL copies. |
| VCOMP140 | Two app-local copies: _internal/VCOMP140.DLL and _internal/sklearn/.libs/vcomp140.dll; 14 importing PEs | 18 distinct symbols, including _vcomp_* and omp_*; exact consumer-to-symbol mapping is in JSON. | vcomp140.dll loaded from this host's System32 and all 18 symbols resolved. The locked scikit-learn _distributor_init.py also explicitly loads its nested .libs/vcomp140.dll by absolute path. The current machine's installed runtime does not make VCOMP a guaranteed Windows component. |
| VCRUNTIME140 | One app-local copy; 183 importing PEs | 33 distinct symbols (C++ exception/type-info, memory/string and runtime symbols); full per-consumer list is in JSON. | All 33 symbols were present when a module of this name was loaded, but the module path was the local CPython 3.12 installation, not System32; the required System32-origin check failed. Do not count this as OS-provided resolution. |
| VCRUNTIME140_1 | One app-local copy; 39 importing PEs | __CxxFrameHandler4 | The current host resolved this symbol from its System32 VCRUNTIME140_1. This one-host observation does not show that a clean supported Windows image supplies it. |

The current host resolves imports, but it contains installed development/runtime components and is newer than the proposed floor. For packaging, the API sets and UCRT can be treated as OS candidates only after exact minimum-build testing. VCOMP140 and both VCRUNTIME files remain local-runtime/framework candidates until all consumers, load order, minimum OS behavior and eligible redistribution source are verified. No remove_system_copies or other deletion/substitution procedure was run.

### Dynamic loading and remaining evidence

The pinned application lazily imports sounddevice only for recording (src/audio/recorder.py). Locked sounddevice 0.5.6 first calls ctypes.util.find_library("portaudio"); if no library is found, it chooses a packaged name based on architecture and SD_ENABLE_ASIO. The Store hook is intended to override that selection, but the local freeze's missing store_portaudio import means its behavior was not exercised. The report also records scikit-learn's absolute VCOMP preloader, Numba's conditional TBB load, and the sole API-set alias found by the existing wheel source scan: SciPy's exact scipy/integrate/tests/test_quadpack.py reference to api-ms-win-crt-math-l1-1-0.dll. That test-file reference is separately reviewed by the existing helper and is not evidence that the production app dynamically loads that alias.

No app, frozen probe or microphone was run. No DLL was deleted, replaced or moved. No MSIX was generated, no app was installed, no binaries were published, and no previous provenance/hash comparison was repeated. The r151 PE inventory must not be conflated with r147's CI inventory.

### Next gate

Correct the diagnostic invocation so the Store selector module is importable through the same workflow setup, then obtain a valid frozen startup/selection result before relying on its payload inventory. Resolve whether the Numba TBB backend is part of the exercised feature set. Test the final candidate on Windows build 19041 if that remains the chosen floor, then verify every API-set/UCRT export and VCOMP/VCRUNTIME import against that image and the exact installed/eligible local runtime. Retain the r149 provenance findings and the publisher's outstanding notice and redistribution decisions; this diagnostic grants no redistribution rights.

## r149: passive Windows reference comparison

Artifact 17281542121 from Windows CI run 50420719103 was downloaded and its ZIP SHA-256 verified as `8562f4201cb9e004242bacdffedcb9974c6f127c6ad8fd35607287378d5983cd`. It is text-only; it contains the frozen inventory but not the PE bytes. Its inventory says all 329 PE files are x64. Therefore target hashes, lengths and machine type are known, while Authenticode status and embedded file versions cannot be read directly. Signature status below describes the locally checked reference at verification time. An exact byte match identifies the same signed file content, not a separate Authenticode validation of the frozen target.

| Frozen entry | Exact reference | Bytes / SHA-256 | Version / architecture / signature |
| --- | --- | --- | --- |
| `_internal/_tkinter.pyd` | Installed CPython 3.12.10 x64 `DLLs` | 68,600 / `ed2f7b2c9984032cfb046923b45bb745f6e819730c086e559777665b45e8390e` | 3.12.10 / x64 / valid, Python Software Foundation |
| `_internal/tcl86t.dll` | Same CPython installation | 1,841,896 / `b894e0c9a7d2b56f9f202de5044221cfc0938cbd9ffaca6b6793bba486e28081` | 8.6.15 / x64 / valid, Python Software Foundation |
| `_internal/tk86t.dll` | Same CPython installation | 1,590,776 / `3883976d6270c44cf43b0f4e3b925259a36c42f586680a93dfe6a3fdfb5b4939` | 8.6.15 / x64 / valid, Python Software Foundation |
| `_internal/zlib1.dll` | Same CPython installation | 148,336 / `a3a9487dd7a27be0296731513a5c1d9005bd3acf5861ccbe0aabca3984f51c4f` | 1.3.1 / x64 / valid, Python Software Foundation |
| `_internal/sklearn/.libs/vcomp140.dll` | VS Community x64 VC145 OpenMP redist, `VC/Redist/MSVC/14.52.37025/x64/Microsoft.VC145.OpenMP` | 213,864 / `294397f642d824a97de354aa625f993a97f34d729eca1bde56d5a897ae574888` | 14.52.37029.0 / x64 / valid, Microsoft Windows Software Compatibility Publisher |

These are exact hash and length matches. The same VCOMP140 bytes also occur in the local Windows system copy; that system copy is an OS reference, not the redistributable source. No exact matches were found for the 43 API-set DLLs against the x64 Windows SDK 10.0.26100.0 UCRT redist (file version 10.0.26100.9457), the SDK's older API-set references (10.0.10240.16384), or sampled Windows system/downlevel copies. Those references are x64 and signed by Microsoft; the artifact entries are x64, but their own versions and signatures are unavailable in this text-only artifact.

The remaining distinct entries also do not match the current eligible x64 redist references:

| Frozen entry | Target bytes / SHA-256 | Installed reference (x64, valid signature) |
| --- | --- | --- |
| `_internal/ucrtbase.dll` | 1,361,448 / `2e5fb14b7bf8540278f3614a12f0226e56a7cc9e64b81cbd976c6fcf2f71cbfb` | SDK UCRT redist 1,366,464, `3a4e4aa4332cc39d97c2dc3a22d0e18b8f8cdef90ec770257458c3021b608bc5`, version 10.0.26100.9457; Windows system copy 1,399,664, `451c810612d344d6727d165bf859ac11b5519cd0b771d6adbad38abea30d06a2`, version 10.0.26100.10248 |
| `_internal/VCOMP140.DLL` | 213,072 / `f96f3a14d88d8846f31f3ab38a490304ce7d6e4f70fae4304c63e59c7aea2d30` | VS Community x64 redist and system copy: 213,864, `294397f642d824a97de354aa625f993a97f34d729eca1bde56d5a897ae574888`, version 14.52.37029.0 |
| `_internal/VCRUNTIME140.dll` | 120,400 / `052ad6a20d375957e82aa6a3c441ea548d89be0981516ca7eb306e063d5027f4` | VS Community x64 redist and system copy: 176,488, `eb1ee979bf02324712346e5bdbfc59c785388bc50d18cc2688aae4b0734915a0`, version 14.52.37029.0 |
| `_internal/VCRUNTIME140_1.dll` | 49,776 / `6a99bc0128e0c7d6cbbf615fcc26909565e17d4ca3451b97f8987f9c6acbc6c8` | VS Community x64 redist and system copy: 50,544, `a14b4a42a2c6df04d6d53a8340816023d953406f7f3d94996c7cab30c414ff63`, version 14.52.37029.0 |

Both VCRUNTIME target hashes were already observed as exact matches to the official CPython 3.12.10 embeddable x64 distribution in r148; the installed current VS redist has newer, different bytes. This does not resolve redistribution eligibility for the older copies. Reference file signatures were valid and Microsoft-signed; the artifact does not expose signatures for these nonmatching target files.

### Notices, licensing and next decision

- The repository retains the CPython 3.12.10 notices, zlib `LICENSE.txt`, and Tcl/Tk 8.6.15.2 `license.terms` under `licenses/runtime/`. Python's installed `LICENSE.txt` identifies Tcl/Tk as third-party software. The zlib notice currently documents CPython's zlib source; the existing Tcl/Tk notice README flags that the Tcl/Tk-supplied `zlib1.dll` may have separate build provenance. Confirm the applicable notice/source before treating that zlib file as fully covered.
- The SDK installation includes `sdk_license.rtf` and `sdk_third_party_notices.rtf`; the VS 2026 redistribution list allows unmodified files under `VC/Redist` subject to the applicable Visual Studio license. Microsoft's [VS 2026 redistribution list](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution), [VC++ redistribution terms](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files), and [UCRT deployment guidance](https://learn.microsoft.com/en-us/cpp/porting/upgrade-your-code-to-the-universal-crt) distinguish eligible redistributables from Windows-serviced system components. A fingerprint or signature match alone does not grant rights; the publisher's license and the relevant distributable list still apply.
- Recommendation for the next implementation gate: retain the four exact CPython-origin matches subject to the notices above; establish actual need and minimum OS for API sets, then either exclude app-local duplicates and use OS API-set resolution or package an applicable SDK redistributable set under its terms. Do not use the sampled system copies as redist sources. Prefer the OS-serviced UCRT on Windows 10+; use an eligible SDK UCRT redist only if the supported OS requires it. Consolidate both VCOMP copies and update VCRUNTIME from the current x64 `VC/Redist` candidates only if the application needs app-local VC runtime files, then validate the changed frozen payload and licensing. No locks, application source, system files, or binaries were changed; no build or test was run.

## r150: proposed Windows floor and native normalization plan

### Verified facts

- The selected upstream source is TransTools `bf741382ab2c4202d33339acede164f1371d7e9f`, tree `3d07e532fb1b644efd50df9c8ee9725e61236b06`. Its `pyproject.toml` says Python `>=3.12`; the exact production lock is for Windows x64 CPython 3.12.10 and records 43 hash-pinned wheels. The separate freezer lock pins PyInstaller 6.22.3 and its tool closure. Neither requirements nor wheel tags specify a Windows build floor. CPython 3.12 and PyInstaller 6.22.3 document support for Windows 8.1+ and Windows 8+, respectively; these are interpreter/freezer claims, not validation of this native dependency closure or the MSIX model.
- The runtime uses Tk/Tcl, numerical and audio wheels (`numpy`, `scipy`, `scikit-learn`, `llvmlite`/`numba`, `sounddevice`, `soundfile`, `soxr`), cryptography, and report/output libraries. The r147 frozen inventory has 329 x64 PE files. Its text-only evidence does not include per-file imports, delay-imports, dynamic load sites, or binary APIs. The earlier reference comparisons remain the only hash evidence; they were not repeated here.
- This repository's established desktop Store packaging policy is x64 `Windows.Desktop`, `win32App`, `mediumIL`, with `runFullTrust`; `BUILD.md` uses `MinVersion=10.0.19041.0` as the floor for its tested UCRT/API-set normalization recipe. Microsoft defines `TargetDeviceFamily.MinVersion` as package applicability, not as proof that the app runs correctly there. The current Store manifest and final capability set for TransTools have not been created or reviewed.
- Windows 10 and later provide and service the UCRT as an OS component. Microsoft's UCRT deployment guidance says Windows 10/11 use the system UCRT even if the package contains an app-local copy. API-set names are loader contracts resolved through the OS API-set schema; they need not correspond to physical DLL files on disk.
- The floor `10.0.19041.0` is a technical compatibility proposal consistent with the existing Store model and repo recipe. It is not a consumer support commitment: Windows 10 Home/Pro reached end of support on 2025-10-14, and Windows 11 24H2 Home/Pro in October 2026. Public listing policy must say which currently serviced Windows editions are supported. A higher servicing-policy floor is a separate publisher decision, not a dependency-derived requirement.

### Proposed implementation, not yet applied

1. If the publisher chooses broad technical applicability, use `Windows.Desktop MinVersion="10.0.19041.0"` for the eventual x64 MSIX; set `MaxVersionTested` only to a Windows build actually exercised for that candidate. Retain the current full-trust desktop activation model unless a separate capability review changes it. This proposal does not assert support for every Windows edition/build at or above 19041.
2. For Windows 10 build 19041 and later, plan to remove the app-local `ucrtbase.dll` and the 43 API-set copies only after the actual frozen dependency graph proves they are redundant. UCRT should resolve to the serviced OS component. API-set imports should be resolved by the OS loader/schema, not by substituting sampled system DLLs. Reuse the repo's established strict pattern: inspect every PE's normal and delay imports, all nested copies, and source/runtime dynamic-load paths; reject unresolved imports/symbols, unexplained loader aliases and any `ctypes`/`LoadLibrary`/plugin path requiring the physical app-local copy. Test contract resolution and functional paths on the proposed minimum OS, because a newer build-host loader is not sufficient evidence.
3. Keep the two VCOMP140 entries separate in the analysis until every importing PE and dynamic loader is mapped to its exact file. One copy has a current VS VC145 OpenMP x64 byte match; the other does not. If OpenMP is required, prefer one consistent, unmodified x64 VCOMP140 from an eligible `VC/Redist` location only after confirming import/export compatibility for all consumers and removing duplicates only when no static or dynamic reference remains. Preserve source, hash, version and modification/RECORD provenance.
4. The current VCRUNTIME target copies match the older CPython embeddable reference, not the current installed VS redist. Determine which consumers need each CRT export and whether the app-local runtime is needed under the chosen MSIX activation/framework model. If it is needed, select a complete compatible runtime set from the current eligible x64 `VC/Redist` source (or a separately reviewed Store framework dependency); do not copy current files over old files based only on names. Verify imports, exports, architecture, signature and supported OS behavior before replacing. The applicability of VCLibs to this exact `win32App` model remains unresolved in the playbook.
5. Hold zlib provenance open. The frozen `zlib1.dll` byte-matches installed CPython, but the retained zlib notice describes CPython's zlib source and the Tcl/Tk notice record flags possible separate binary-dependency provenance. Trace the exact Windows Tcl/Tk bundle/source and applicable license text; include the applicable notices before deciding to retain the DLL.

### Checks required before changing the payload

- Reuse the pinned source/lock and existing 329-file inventory. Do not repeat wheel resolution or the completed hash-reference comparison. Produce a new path-specific frozen PE import report for normal and delay imports and resolve every import against the selected OS/runtime set. Search only the pinned source and the exact installed/locked dependency code paths for dynamic loading (`ctypes`, `LoadLibrary`, `find_library`, plugin or lazy imports) and record the precise path/name and consumer. Do not infer native use or non-use from filenames or top-level wheel licenses.
- Before excluding any DLL, distinguish references to its import name or API-set contract from dependencies on its actual app-local file. Normal, delay or supported name-based dynamic imports may remain if every required symbol resolves to the intended OS component on the declared minimum OS; any requirement for the physical app-local copy or unresolved import/load must block exclusion. Before substituting a DLL, compare consumer imports/exports and architecture, establish the exact eligible source/version/signature, inspect any hash/RECORD consequences, then run only affected focused synthetic checks plus source/frozen smoke on the minimum supported Windows build. For an audio release, microphone consent, open/cancel/close and the actual PortAudio module path remain separate functional acceptance; the existing diagnostic only imports PortAudio and opens no microphone.
- Preserve original and changed hashes, import evidence, load paths, source provenance and all notices. Reconcile results against the actual candidate, not the current text-only CI inventory; no release or MSIX follows from this planning document.

### License and publisher decisions still open

The CPython, Tcl/Tk and zlib notice files are present in the repository, but zlib's exact binary source remains unresolved. Visual Studio's published REDIST list permits only eligible, unmodified files subject to the actual Visual Studio license and valid licensee entitlement; the publisher must confirm that entitlement, the exact included files, the applicable version of terms, and any downstream obligations. SDK license/third-party notices and UCRT/API-set redistribution terms must be reviewed if any SDK files remain in the package. System-file signatures and hash matches do not create redistribution rights. No legal clearance is asserted.

References: [TransTools pinned `requirements.txt`](https://github.com/DOKOS-TAYOS/TransTools/blob/bf741382ab2c4202d33339acede164f1371d7e9f/requirements.txt), [`pyproject.toml`](https://github.com/DOKOS-TAYOS/TransTools/blob/bf741382ab2c4202d33339acede164f1371d7e9f/pyproject.toml), [Python 3.12 Windows support](https://docs.python.org/3.12/using/windows.html), [PyInstaller requirements](https://pyinstaller.org/en/v6.22.3/requirements.html), [MSIX package requirements](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/app-package-requirements?pivots=store-installer-msix), [TargetDeviceFamily manifest element](https://learn.microsoft.com/en-us/uwp/schemas/appxpackage/uapmanifestschema/element-targetdevicefamily), [UCRT deployment](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment), [Windows API sets](https://learn.microsoft.com/en-us/windows/win32/apiindex/windows-apisets), [Windows 10 Home/Pro lifecycle](https://learn.microsoft.com/en-us/lifecycle/products/windows-10-home-and-pro), [Windows 11 Home/Pro lifecycle](https://learn.microsoft.com/en-us/lifecycle/products/windows-11-home-and-pro).

## r148: original wheel and CPython reference comparison (historical)

Scope: passive byte comparison of the actual r147 diagnostic payload. This is not a production candidate, a source-completeness or redistribution determination, a signature/servicing validation, or installed acceptance. Do not copy the existing TNE conclusions to these distinct files.

## Exact inputs and method

- Microsoft-Store [PR #77](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/77) integrated as `0f859c7e40c89ac3714e4caf3f5c7f55db930efd`, exact tested head `1eab8cb9769f7038a8f170ce2558b70a564fd24b`, tree `410a0e92be15c86489065ee528b6105f0be6ec8c`, [Windows CI 50420719103](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/50420719103), job 155570070052. Six synthetic tests, source diagnostic, both ephemeral frozen builds and diagnostic probe passed. Artifact 17281542121, 245,954 bytes, SHA-256 `8562f4201cb9e004242bacdffedcb9974c6f127c6ad8fd35607287378d5983cd`. Independently downloaded and checked all ten text entries; no binaries. Real entry: 2,554 regular files, 349,485,638 bytes, 329 PE, all x64.
- R142 [wheel audit](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/50354325465), artifact 17251173662, SHA-256 `61672ed9b889ec5d8fab2c8e655a9f1ed5fd1f3f3096492f6211970a5516172f`, reused without re-resolving/installing. Comparing (SHA-256, byte length) of each r147 PE against the 43 exact runtime wheel native inventories yields 252 matches (250 distinct byte identities) and 77 unmatched. Five removed PortAudio PE variants account for the difference from r144. Exact runtime and separate freezer locks unchanged.
- The [actions/python-versions manifest](https://github.com/actions/python-versions/blob/main/versions-manifest.json) lists the [3.12.10 x64 Windows release ZIP](https://github.com/actions/python-versions/releases/tag/3.12.10-14343898437), target `5ebefacc0b2900670e434765b8e0cdf41053cee7`, asset ID 244701309, 26,672,655 bytes, locally computed SHA-256 `17e4ee587e0ecee4674040da8b248e151475ff65becae18fe0ec81f8312b5035`. It contains `setup.ps1` and `python-3.12.10-amd64.exe` (26,964,224 bytes, SHA-256 `67b5635e80ea51072b87941312d00ec8927c4db9ba18938f7ad2d27b328b95fb`), not installed DLLs. No installer executed or extracted here.
- Independently downloaded [official CPython 3.12.10 embeddable x64 ZIP](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip), locally computed SHA-256 `4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3`. Compared all members with lengths matching the remaining PE entries, using SHA-256, without running any code. 27 match exactly. The reference `LICENSE.txt` (36,874 bytes, SHA-256 `e502c6b880ff58d614901495a9009c136539cd0b1e2a2abb8fc00b934c203419`) retained alongside exact comparison records. These are byte-reference observations; signatures and complete license/third-party coverage have not been independently established.

## 27 exact official CPython-distribution reference matches

| Frozen path | Reference member | SHA-256 |
| --- | --- | --- |
| `_internal/_asyncio.pyd` | `_asyncio.pyd` | `c77de90cad749087a0c5dc5e19d78d24f6ef44e7e5ac19b8420cfc0cea62395d` |
| `_internal/_bz2.pyd` | `_bz2.pyd` | `65f610646d10d5babea080e060d244b546ec52c54012e5e937dc72dcc2e2e7bc` |
| `_internal/_ctypes.pyd` | `_ctypes.pyd` | `0e56107a891100535f2da79d85a5ae65ff1227b4765bd108f8593ac1a1110d81` |
| `_internal/_decimal.pyd` | `_decimal.pyd` | `aeacfead2befcc0768063a037bb64bd32109ae09cb144e5f571b04dd7965db9d` |
| `_internal/_elementtree.pyd` | `_elementtree.pyd` | `5009a9a53c03ef8387443b5cf6ce08e5c3a79727466a0b931c5bbca915bf89ca` |
| `_internal/_hashlib.pyd` | `_hashlib.pyd` | `03d233dbace599168eaffec823de6ed7beec8c2a4ebfe9b8a3d8e042a59af3ba` |
| `_internal/_lzma.pyd` | `_lzma.pyd` | `e3deecc1f59a3b811c608861decd84de1e8df8bafd5e2b39188861318c5a38cf` |
| `_internal/_multiprocessing.pyd` | `_multiprocessing.pyd` | `2c636df7059cb0dd7e978dd735c7c5c8ddb09cf94754cf9e232296b96c5c545a` |
| `_internal/_overlapped.pyd` | `_overlapped.pyd` | `662126ff80c3a1b4cedf74074029c12ae4743e6d3b37376e39ac70aacb7d4d3c` |
| `_internal/_queue.pyd` | `_queue.pyd` | `48e76e0ad63f6932b4a77b5819f41c1e7595636ca8d9e824f0943a14b8bb5035` |
| `_internal/_socket.pyd` | `_socket.pyd` | `3efa4636cf9e350856f6927d67a4c2564bf9bd2758a00bbf17d3aece5b60016d` |
| `_internal/_sqlite3.pyd` | `_sqlite3.pyd` | `64b51df2805c58b023a875e8ae3be7ac7f61ef664f32ca6c90f6315da47ef0bc` |
| `_internal/_ssl.pyd` | `_ssl.pyd` | `0bc527d2dbc50009f43b2ed5d5982c4f63f4b647647ffa9eda612dcda80f6040` |
| `_internal/_uuid.pyd` | `_uuid.pyd` | `acce4f281d7ffb2dec0997527faf25b1df62ad7bd3032c568ddcf65c90edc867` |
| `_internal/_wmi.pyd` | `_wmi.pyd` | `a980f1e7a29842bd946863fc2693fbeb555a9dc0f9e1630dfed9a2fcdef3ece2` |
| `_internal/_zoneinfo.pyd` | `_zoneinfo.pyd` | `76f1439cda82ab6976df6ba505c4079444703f6d44d8b0259ce59c0ff4279fb4` |
| `_internal/libcrypto-3.dll` | `libcrypto-3.dll` | `ccfffddcd3defb8d899026298af9af43bc186130f8483d77e97c93233d5f27d7` |
| `_internal/libffi-8.dll` | `libffi-8.dll` | `eff52743773eb550fcc6ce3efc37c85724502233b6b002a35496d828bd7b280a` |
| `_internal/libssl-3.dll` | `libssl-3.dll` | `007142039f04d04e0ed607bda53de095e5bc6a8a10d26ecedde94ea7d2d7eefe` |
| `_internal/pyexpat.pyd` | `pyexpat.pyd` | `d615e193d1affcdbfe504e90d3621cbdcff94bf72b79d899126534507fd6d27a` |
| `_internal/python3.dll` | `python3.dll` | `fb975a606e7fbf74f64260e3f60c3490b4f74a183c0926fd6ed1ac4c52ac7b1c` |
| `_internal/python312.dll` | `python312.dll` | `9a0e3435aaa680d868150f87ab3e388ad2eebc22f87e036155c7b4eda8cd2120` |
| `_internal/select.pyd` | `select.pyd` | `d4d7181b11db0bd22a6cd5cda6f8583d1f5c77615fd0a6ca33350619d6e0438a` |
| `_internal/sqlite3.dll` | `sqlite3.dll` | `8daa45684bf6688fca28d956b2e8942f2fa98f656675ce68e6d61dd869848a7a` |
| `_internal/unicodedata.pyd` | `unicodedata.pyd` | `208ee1cd3cbad0828433ca7246b05be2b1ff5569983d27d296c0b38888585488` |
| `_internal/VCRUNTIME140.dll` | `vcruntime140.dll` | `052ad6a20d375957e82aa6a3c441ea548d89be0981516ca7eb306e063d5027f4` |
| `_internal/VCRUNTIME140_1.dll` | `vcruntime140_1.dll` | `6a99bc0128e0c7d6cbbf615fcc26909565e17d4ca3451b97f8987f9c6acbc6c8` |

The two VCRUNTIME files match Python's packaged Microsoft runtime copies; this does not establish a separate developer's redistribution rights or current eligible REDIST/serviced origin. The OpenSSL, libffi and SQLite bytes also match the reference, not a complete source, modification or notice review.

## 50 still unmatched against these references

- 43 `api-ms-win-*.dll` API-set files (Microsoft core/UCRT names). Do not assume copies of operating-system DLLs are redistributable or that all should be bundled. Determine exact source, eligible redist reference and actual runtime necessity for the app's supported Windows targets.
- `_tkinter.pyd`, `tcl86t.dll`, `tk86t.dll`, `zlib1.dll`: not in the embeddable reference. Obtain exact installed CPython 3.12.10 x64 reference paths and hashes and retain applicable Tcl/Tk/zlib notices, source provenance and servicing assessment.
- `ucrtbase.dll`, `VCOMP140.DLL`: compare actual bytes to applicable installed SDK/Visual Studio eligible redistribution reference, not just system copies or names.
- `TransTools.exe`: generated by the exact locked freezer, not a runtime-wheel member. Preserve future private candidate's actual executable and build/bootloader provenance and notices; do not claim independent byte reproducibility from the diagnostic.

**r149 gate result:** passive Windows reference comparison is recorded above. Next decide supported OS/runtime requirements and the applicable app-local versus OS-serviced components, close the zlib source/notice and publisher-license eligibility questions, then test only a resulting payload change. Remaining audio/OpenBLAS source/relink/terms and notices, actual private candidate, prerequisite/GUI/microphone/installed acceptance and separate publication gates stay open.

Private text-only evidence `tt-r148-native-origin-evidence.zip`, 16,092 bytes, SHA-256 `858d3e1426055af0d458b0fba1703f2416dff72b11255a8511624c55bb9e48a8`, contains reference metadata, every matched/unmatched path and exact hash, and the original CPython license text. The r147 text artifact was retained separately; no reference binaries added to the repository.
