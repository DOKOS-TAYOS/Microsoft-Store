# TransTools r168 — material identity and current-host provider postflight

**Scope:** independent passive postflight of run 50906830201's retained success text artifact, compared to the actual r167 partial app and existing material and OS-provider ledgers. Reverified ZIP digests, CRCs and unique member names: r168 3,086,399 bytes / `6b354a19c8f55aa88825aa4728d0cc1cd5e54805b8f9a1c249e41ffdffad5cf9` (71 members); r167 2,816,779 bytes / `60c755c855fdeb003de1e7e54822c15fe0977c270821bb730c15a4117dd742f0` (62 members). No binary was loaded/executed or rebuilt, no repo operation, no final packaging/installation.

## Fresh identity and import review

Both actual r168 app and probe have 2,507 files / 282 x64 PE, with exactly two changed candidate DLLs versus their own normalized baselines and no path additions/removals. Independently mapped every graph row's PE path, size, hash, and architecture to its inventory record.

The r168 app and r167 partial combined app have the same 2,507 paths and **2,502 exact unchanged file rows, 279/282 exact unchanged PE rows**. The five same-size digest differences:

- Fresh libsndfile: 483,328 bytes, SHA-256 `6a1d97438ff48191134b9238eef703fddf892fd9e62c4a758d1983b9f8fa3237`.
- Fresh LP64 OpenBLAS: 20,262,912 bytes, SHA-256 `545df4a7f53c74abac9968550a4076b5f7122b76131afce4f9c0de21f86a2619`.
- Fresh `TransTools.exe`, SHA-256 `7ded406cb704f474e38593967a6a21f2843c1eaa47de56956314701f2e8f877a`.
- `_internal/base_library.zip` and NumPy `RECORD`, both changed digest without size drift. The same three non-replacement changes occur in the normalized app/probe baselines (their own executable names/digests).

Therefore 279/280 non-replaced PE identities match across runs; do not claim the executable/freeze is byte-reproducible, or r167 combined probe existence. Every **per-consumer normal and delay import descriptor** in r168 app matches r167 partial combined app exactly, despite the new file identities. The actual app graph (not probe) preserves full normal/delay union and consumer rosters.

| Exact distinct DLL/symbol pairs | r168 baseline app | r168 combined app | r168 baseline probe | r168 combined probe |
|---|---:|---:|---:|---:|
| Normal | 4,866 | 4,863 | 4,862 | 4,859 |
| Delay | 7 | 7 | 7 | 7 |
| Normal or delay, deduplicated | 4,869 | 4,866 | 4,865 | 4,862 |

No additions; exactly three normal/combined pair removals: `api-ms-win-crt-string-l1-1-0.dll!_memccpy` and `shlwapi.dll!PathIsRelativeW` / `PathIsUNCW`. The latter two remove SHLWAPI from the app import-name roster. Probe and application differ by four pairs; do not substitute the probe for the app's complete requirements.

## Exact material transfer

The source commit/tree, installed environment text, complete actual `TransTools-archive.txt` listing, tool wheel inventory/lock, selected CRT reference signatures/identities and normalized UCRT stage records are byte-identical across r167/r168. New executable digest does not establish exact internal archived byte equivalence. All 110 original wheel notice identities retain identical separate-file coverage: 28 expected-path, 4 elsewhere-only, 78 no matching separate file; all 19 selected tooling notice candidates still have no exact standalone match. The earlier exact app/CPython-source notices retain the same status, and 25 exact CPython embed-PE references, both OpenSSL version chains' unchanged PE identities, cryptography's SBOMs and _rust.pyd, the six selected CRT aliases, PortAudio, ILP64 and SoXR retained PEs match at exact paths/digests. Pillow's five exact retained wheel PEs still match, its original combined notice and generic SBOM still have no exact separate match, and the passive compiled feature flags transfer to the unchanged _imaging PE by digest (libimagequant=False, mozjpeg=False, XCB=False, libjpeg-turbo=True, zlib-ng=True). This is material-reference transfer, not closure or approval of notices.

LP64 source inputs, toolchain text, compiler/archive text, effective command, full link map and map review are byte-identical across r167/r168. Libsndfile source patch/toolchain/config/map-review texts match exactly; the full raw link maps differ on **only the timestamp line** (same 4,514 decoded lines and size otherwise). Both new DLL output digests differ; preserve each fresh output's identity and relevant new gate evidence rather than reusing old binaries or claiming reproducibility.

## Current-host provider scope improved; OS floor still pending

All 57 imported DLL name classifications and per-kind symbol/consumer path roster hashes in the r167 static OS-provider report reverify against r168 actual app. The one packaged-provider identity update is the intentionally substituted LP64 DLL, not a new provider path. App's normal+delay deduplicated pair classes: 3,573 packaged-basename-observed pairs (15 names), 1,201 existing resolver candidate pairs (30 names), 71 additional unreviewed system-candidate pairs (11 names), and 21 optional TBB pairs (1 exact recorded consumer). Remain separate from installed activation/dynamic/optional load verification.

r168 stage records now contain the actual 592 targeted checks (448 distinct current-host System32 contract/symbol pairs, 144 selected CRT export pairs) and all recorded direct replacement-DLL imports (libsndfile 75, LP64 153). Independent set comparison finds direct checks cover 188 unique System32 pairs: 75 extra over the targeted roster. The eight direct selected-redist pairs already lie in the 144 targeted redist set. Consequently the **523 distinct current-host System32 pairs** explicitly covered by either check roster leave **749 of 1,272 non-TBB external app pairs** outside those particular reports, not necessarily unused or never naturally exercised. For the probe the equivalent gap is 745/1,268. This corrects the earlier targeted-only gap 824/1,272 using new exact scope rather than treating all imports as resolved. The 21 optional TBB pairs still need product-specific scope/behavior; prior comctl32 activation context/ordinal and other provider-review concerns remain.

Record host version [10,0,26100], not selected proposed 19041. The retained successful combined comparison reports both loaded fresh exact replacement DLLs and retained ILP64/PortAudio at the expected staged probe path/byte identities; independently matched reported loaded modules against each probe inventory. Numeric comparison passed per retained result. Probe explicitly reports no installation, no real microphone opening, and no parallel Numba backend initialization. **Current-host diagnostic success is not minimum-Windows, actual installed-app/device acceptance, source/notice review, MSIX, or Store certification/publishing.** Rebind static/provider/notice ledgers to any actual final candidate.

Evidence: `tt-r168-material-provider-transfer.json` includes exact changed entries and artifact/graph digests, prior material-reconciliation checks, source evidence identities and timestamp drift, 523 checked and 749 remaining external app pair rosters, and retained runtime identities. Reproduction: run the adjacent `audit_material_provider_transfer.py` from the intact working scratch evidence; it reads and checks text-only ZIPs and prior ledgers, does not execute Windows code.
