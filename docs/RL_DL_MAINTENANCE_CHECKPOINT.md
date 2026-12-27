# RegressionLab and DifferentialLab — maintenance checkpoint

Scope: only the two currently published editions, their original repositories and future Store updates. This is a supplement to the [central security maintenance ledger](SECURITY_MAINTENANCE.md) and [release status](RELEASE_STATUS.md). Do not apply these conclusions to other apps. No build or publication authorization.

## Current-state summary — 2026-12-27 (worker correction)

- **RegressionLab 1.2.0.0:** private installed candidate passed representative non-exact fit, prediction, PNG export and owner-confirmed normal exit; original unsigned MSIX remains the candidate. No rebuild or re-stage. Source release is independently prepared, with the upstream Pillow source dependency advisory kept visible. Actual localized Additional license terms, recipient agreement and native linked-component rights assessment remain distribution gates; no submission or publish authorization.
- **DifferentialLab 1.1.0.0 historical candidate:** installed GUI opened, but its spawned worker failed to read/execute packaged `python314.dll` (`ACCESS DENIED`). Preserve that candidate and reports as historical evidence, not for submission or new stage. Exact historical recipe/verifier remains at `e2c3ce860d12d63dbd668f114ea04187d900fb8b`; historical unsigned MSIX SHA-256 `8479d7c4081a82c97e9b89bd9a54aa454ccae98c024f7c4ef19f22833295f352`, entry EXE `ed3941f3b3544a199d72445ebd291f206b5ec7b8bca044588d7360a588ee335a`. Review those bytes only against the historical pin; never generate a new manifest for that entry.
- **Corrected Store-only recipe:** canonical DL remains `f75c04a6196cb587ba916f584a365a4b1bea9c96`. The [validated preview](https://github.com/DOKOS-TAYOS/Microsoft-Store/commit/80d58182e02298f07d9ec13d51fe7763b5c23297) introduces a hidden `CalculationWorker` app entry with broker-mediated activation, verified local pipe peer PIDs and handle-based cancellation. Source/unpackaged `spawn` unchanged. The precise OS cause is still not established. Windows source verification initially 103/104 PASS (notice path diagnostic discrepancy), then all 13 manifest tests PASS after the anchored-path correction; actual named-pipe test PASS for both PIDs, 42 synthetic pack tests PASS, one real symlink fixture SKIP (WinError 1314; actual Linux symlink and simulated Windows reparse attribute checks passed). Ruff, format, Pyright and exact materialization passed. Neither actual broker activation nor installed cancellation is yet demonstrated. No numerical or dependency changes. The integrated recipe and pack gate now reflect this source-validated correction; historic hashes are evidence only, not a way to reuse the previous DL EXE.
- **New CI:** package-free source/manifest and synthetic pack checks on relevant PR/main changes, no app build, SDK, signing, upload or publishing. Existing source preparation and security monitoring remain separate.
- **Version decision and next gate:** the owner approved Store-only 1.1.1.0 while canonical DL and its UI version remain 1.1.0. This avoids the known same-version different-bytes conflict (0x80073CFB); it is not proof of an installed upgrade. The adapted builder selects the reviewed identity override, validates the manifest version, and refuses downgrade values. Historical notice-only recovery stays locked to the old 1.1.0.0 recipe. Obtain explicit new authorization for one fresh DL freeze only, using the exact reviewed corrected adapter and new private checkout/venv/attempt record. Never reuse the first candidate's raw or final hash. Follow read-only preflight, actual native and exclusion checks; independently authorize stage/pack and installed test. Keep RL unchanged. Source and Store release decisions remain separately gated. No publication or construction authorized by this document.

### 2026-12-26 — RegressionLab source hardening and package-free preparation

- [RegressionLab #50](https://github.com/DOKOS-TAYOS/RegressionLab/pull/50), head `b436fb4d07aef96d85744b10551514c50a9c1bfa`, tree `50f37bb1ded491fab3d18f019c4c04925648675c`: isolated temporary upload and plot handling in the standalone Streamlit edition, result/preview bytes retained in session instead of server file paths, replacement uploads identified by content and file type rather than filename, and user-facing hosted/local privacy distinction in README. Local Python 3.12.16: 318 tests PASS including 10 new focused real CSV/TXT/XLSX, XML rejection, upload state and PNG/JPG/PDF cases; Ruff lint and formatting PASS. [New source CI](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/51865751551) and [security audit](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/51865751559) were in progress. Previous head `39f1edf...` CI passed all four Linux/Windows jobs; the prior audit failed on Pillow 13.0.0. Neither result is evidence of new-head CI clearance. Keep hosted logs, actual retention, resource limits, deployment and privacy/terms independent of Store; temporary directory cleanup is not a guarantee of erasure or crash recovery. Do not equate the README change with full hosted compliance.
- Applied the unchanged historical RegressionLab Store patch to the exact new source head in a disposable local source checkout: clean patch application. 52 source-only Store adapter/Streamlit tests PASS, two real Windows DPAPI tests skipped on Linux (manifest structure tests use synthetic fixtures). The existing recipe explicitly excludes `streamlit` and `streamlit_app` from its freeze. This is **compatibility evidence only**: historical package identity, source blob checks and runtime notices must not be reused as approval for a new candidate. No production pin, dependency lock, version bump, freeze, wheel or MSIX changed or constructed.
- Added `rl` and `dl` selections to the existing [passive Pillow implementation-presence verifier](../preflight/PillowApplicability/README.md), bound to the exact historical recipe executable names `RegressionLab.exe` and `DifferentialLab.exe`; 11 synthetic tests PASS. It is an optional future exact-payload check, not a build trigger, candidate authorization, source audit waiver or repeat inspection requirement for unchanged installed releases. Prefer official fixed wheel if available and keep the affected-version source finding visible.
- Central surveillance offline inventory validation (9 snapshots/6 apps) and all 8 monitor tests PASS; 8 routing tests and 16 managed workflow routes validated. No scheduled run returned for Store main `5cd1440abcd6664a35bcf2ffd351b605c905fe1f` at review; verify actual next scheduled run/notification and fresh source main CodeQL results after integration. The security settings confirmed by the owner are not a declaration of zero alerts.
- DifferentialLab [#39](https://github.com/DOKOS-TAYOS/DifferentialLab/pull/39) remains in separate source validation with the Windows operator. Do not change its working branch during that inspection. Exact candidate wheel and notice/native closure, actual source GUI/DPAPI checks, rights and current listing/privacy review remain release gates. Retain the already-published RegressionLab 1.1.5.0 and DifferentialLab 1.0.2.0 without a rebuild. No publishing or other application-track changes in this checkpoint.

### 2026-12-26 — Windows evidence and proposed desktop inputs

- Exact source heads unchanged: [RegressionLab #50](https://github.com/DOKOS-TAYOS/RegressionLab/pull/50) `b436fb4d07aef96d85744b10551514c50a9c1bfa`; [DifferentialLab #39](https://github.com/DOKOS-TAYOS/DifferentialLab/pull/39) `de81fd03448d8e37866adffb07cfa9e533c15f95`. Both functional CI runs completed successfully ([RL](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/51865751551), [DL](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51865002514)); the separate [RL audit](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/51865751559) and [DL audit](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51865002512) remain failed on the known Pillow 13.0.0 advisory according to the reviewed logs. The non-applicability decision for the two previously inspected installed releases does not cover the full source distribution or a new candidate. Recheck availability of an official compatible fixed wheel before selecting any new locks.
- **Owner-relayed Windows report for DL at the exact head above:** conventional CPython 3.14.11 x64, 102 focused automated tests PASS; all 125 default solver cases finished with finite results without solver failure within 30 seconds, slowest Oregonator 10.46 s solving / 12.44 s including process startup. All 12 PDE 2D defaults at 100 × 100 took 0.72–0.80 s. Metrics selectable in the GUI were omitted in the exhaustive timing pass; this is not universal accuracy certification. Riccati and Laplace 2D surface/polar views visually passed on the inspected Windows display. Lorenz, N-body conserved quantities/diagnostics and resizing/DPI remain unobserved, as do real Cancel and window X, child cleanup, reattempt and exit. Existing automated cancellation tests passed; the owner accepted the four-panel N-body phase-space arrangement, so do not redesign it solely because of its nominal figsize. Test only outstanding interaction/layout and representative metrics; repeat covered numerical cases only for changed mathematical inputs. No frozen/installed-new-package or cryptographic-signature validation.
- Previous isolated Linux source probes (not remotely integrated): historical DL adapter required contextual conflict resolution against new source in CHANGELOG and env.py; retained new validation and Store DPAPI behavior. Combined source-only probe: 155 tests passed, two Windows DPAPI tests skipped; Ruff passed. Historical RL adapter plus a desktop-only diagnostic environment without Streamlit, PyArrow, requests or certifi: 351 tests passed, two Windows DPAPI tests skipped (web-specific test files excluded). These are diagnostic results, not exact Windows wheel closure proofs or authorization to change canonical web packaging. The original source heads remain unchanged.
- DL typing follow-up: previous local preview demonstrated that CI's configured .venv path was missing on the hosted runner, preventing full dependency typing; with an explicit interpreter, the Matplotlib animation callback returning None conflicted with its Artist iterable type. A local preview returning an empty tuple with blit=False, explicit PYRIGHT interpreter selection and removing fixed venv settings passed 15 animation tests and Pyright. Preview files were not retained after workspace maintenance; reconstruct and verify a focused source fix before publishing, do not invalidate Luna's exact-head results unnecessarily. No observed calculation failure.
- The [proposed desktop input roots](../preflight/RLDLInputs/README.md) are derived from exact canonical pyproject.toml blobs; not a lock or release recipe. Exclude RL's web dependency and web entry point only in the future Store adaptation, retain canonical source/web operation. Keep build-tool roots separate from production dependencies and identify actual shipped modules and native libraries afterwards. Prior CPython 3.12.10 / Tcl 8.6.15 notices and the historical Store workflow must not silently be reused for a 3.14 candidate.
- Today's remote PR review: the three drafts remain open and mergeable. No scheduled run returned for Store main `5cd1440abcd6664a35bcf2ffd351b605c905fe1f`; actual first scheduled run and notification delivery remain pending. No new MSIX, freeze, upload, distribution, or other application-track changes. RegressionLab Windows validation is in progress with the operator.

### 2026-12-26 — RegressionLab Windows validation and end-to-end gates

- **Owner-relayed local Windows report:** source head `b436fb4d07aef96d85744b10551514c50a9c1bfa`, historical Store recipe at main `5cd1440abcd6664a35bcf2ffd351b605c905fe1f`, patch SHA-256 `19c0832c26d72c9d5b53a746e3f76324739340d479f82c7f50c9bfaa0d173206`. Conventional CPython 3.14.11 x64, Streamlit 1.69.0. Both previously skipped Windows Store adapter tests passed (2.63 s): frozen settings survive fresh app import, and real DPAPI round trip/restart/corruption. Patch apply/check passed in an isolated checkout. Desktop source v1.1.4 startup, synthetic CSV/XLSX input, linear fit y=2x+3 including uncertainties, PNG export (24,976 bytes) PASS. Normal exit was not verified because automation lost focus to a file selector; process remained open, not a confirmed application exit defect. No need to rerun broad source tests. No MSIX or installed Store change.
- Streamlit loopback smoke: same-name new CSV loaded the new dataset, but the earlier result remained visible until explicitly refitting; refit y=3x+5 and PNG download PASS. Server stopped. This is a confirmed same-session stale-result risk, distinct from a cross-session leak. The existing `src/streamlit_app/sections/modes.py` shares session results without binding to actual primary upload(s) and mode. An isolated local preview binds results to mode and ordered upload identities (name, type, content hash), clears obsolete results/loop metadata on replacement/removal/mode change or a new main fitting attempt, preserves deliberate loop history for unchanged primary uploads, and adds focused tests. Reproduced original and checked preview with dependency-free interface doubles: same-name replacement, same-file rerun, failed refit, removal across five modes, and multiple-order change PASS. Syntax/diff checks passed; no actual Streamlit/pytest/Ruff suite in this environment. A patch is retained in the private handoff; review and validate with real repository tests before integration. No canonical remote source edits.
- Official [Pillow advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) reviewed again: affected <=13.0.0, currently no published patched version in the advisory; [PyPI release history](https://pypi.org/project/Pillow/) shows 13.0.0 latest observed. Treat any anticipated 13.1 release as provisional until official fixed version and conventional CP314 x64 wheel are verified. No waiver or rebuild from this alone. Store main's commit-specific schedule/dispatch/push query returned no runs; does not establish disabled status. First actual scheduled run and notification delivery still unverified. If necessary run only the lightweight security surveillance workflow from main; never dispatch Store candidate for this purpose.
- DL exact-head outstanding visual/Cancel checks are being run by the operator. RL previously skipped DPAPI checks now covered; DL Store adaptation's two Windows-only DPAPI tests still require a matching source adapter. No change to either source PR during this inspection.

### 2026-12-26 — focused Windows validation, source corrections and scheduled surveillance

- RL: operator-relayed Luna report at exact #50 base `b436fb4d07aef96d85744b10551514c50a9c1bfa` plus `RL-streamlit-result-context-preview.patch` (SHA-256 `3da40d422428e0edc4a9ca654329ad7f1352880893a754614693594b283c604d`): 15 focused tests, Ruff, pip check and actual localhost upload replacement with identical filename, stale output cleared before refit, new PNG download, removal/mode change clearing and intended loop history preserved. Exact two validated files subsequently committed to the draft PR head `49b751ea304409cb49e8ee1e3a1e8c9c761328a1`; [new functional CI](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/51944751886) passed Linux 3.12/3.14/3.15, Windows 3.14 and summary. [Audit](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/51944751869) found one vulnerability, Pillow 13.0.0 (CVE-2026-137940), with no fix version returned by pip-audit. Do not waive it or treat current installed-package non-applicability as new source/candidate clearance. Earlier desktop normal exit remains visually unverified; defer to final installed acceptance. No server deployed.
- DL: operator-relayed Windows report at `de81fd03448d8e37866adffb07cfa9e533c15f95`: normal-size Lorenz header/6 series and button heights PASS, real Cancel (standard)/X (advanced) returned to menu within a second, reattempt and visible metrics PASS, normal exit and no remaining processes/temp directories PASS. Narrow/DPI visual evidence and precise PID termination immediately after each action not independently verified. Source checks show cancellation log follows non-alive worker and cleanup; earlier Windows test verifies a noncooperative worker termination and no active child. Repeat frozen spawn/termination checks at private candidate acceptance.
- DL 3D selection was not merely operator automation: all three curated planar N-body presets reset the UI to 2D via their returned state. Local, unpushed `DL-nbody-dimension-pyright-preview.patch` SHA-256 `f1a6dc1bd8b99d60a2635b82c8e0495241519f0630b46ff2be625f4193204a13` pads curated positions/velocities with zero z when 3D is selected, preserving physical inputs and 2D. Actual-method diagnostic with Tcl variables reproduced all three resets pre-fix and verified dimension roundtrip post-fix; short 2D/3D simulations matched XY/energy within tolerance and phase-space/diagnostic figures drew 4/5 axes on Agg. Includes pending callback typing and explicit CI interpreter correction; targeted exact Windows tests/Ruff/Pyright and real N-body 3D visual acceptance still required before pushing. No package rebuilding.
- [Scheduled Store surveillance run](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/51942758214) on main `5cd1440abcd6664a35bcf2ffd351b605c905fe1f`: offline validation passed, OSV completed for 105 unique version pairs, NVD not scheduled for this run (14 registered CPEs), version matches for Pillow and historical build-only pip, fixed-release watch saw no compatible named Windows wheel tags for Pillow 13.1.0; exit 1 is the intended review signal, not an OSV transport failure. Confirm owner notification receipt; native cadence and alert coverage remain separately tracked. No product rebuild, no changes to other apps.

### 2026-12-26 — CP314 package-free preflight and version-neutral Store adapter drafts

- Exact current draft heads: RL #50 `49b751ea304409cb49e8ee1e3a1e8c9c761328a1`; DL #39 `de81fd03448d8e37866adffb07cfa9e533c15f95` (operator still validating local N-body fix). Only this checkpoint is changed remotely: the active Store candidate workflow automatically builds on PR changes in `apps/**`, `scripts/**`, or `licenses/runtime/**`; no change there, no dispatch, no freeze, source wheel construction, MSIX, installation, merge or publication. Existing public identities/releases are untouched.
- Downloaded **official wheels only**, no installation of the app runtime: conventional CPython 3.14.11 Windows x64, 19 RL desktop runtime wheels, 14 DL runtime wheels, 9 independently classified tool wheels, 27 unique bytesets (shared `packaging==26.4` overlaps tooling/runtime; DL closure is a subset of RL). The target-specific dependency graph and Requires-Python, tags, non-yanked PyPI filename/size/SHA-256 and exact installed-wheel candidates were verified; no free-threaded or sdist input. `pip download` target followed by independent marker evaluation for Windows CP314. Diagnostic locks SHA-256 RL `b56a5bcf85122a098a527b75dc10bac0683211f04d4a9f1e10b691be42d1c989`, DL `54cc9ef72de7189d62fd45232c7379bd8f76a5759ae180c43c9e83d70d11ed98`, tools `071e94a06114d7e722b728c71c9704a6ebc26cd8ac9196facba660e537f649cf`. Private checkpoint 08 retains exact records and notices, not wheel binaries. The roots retain the earlier canonical pyproject blob; unchanged by RL web-only patch. These are **not production locks**; no Windows pip check or final-payload determination.
- Passive inspection identified 200/154 AMD64 PE members and 173/128 archive members (RL/DL); static archives, build-only payloads and notice candidates are not proof of final inclusion. 72/46 runtime wheel notice candidates and 74 tool notice candidates retained. RL desktop graph omits Streamlit, PyArrow, requests and certifi; do not remove these from upstream web support. NumPy/SciPy wheel notices identify OpenBLAS, LAPACK and GCC runtime exception material; NumPy and RL pandas carry hashed MSVC aliases. Actual CRT, loader alias resolution, exact OpenBLAS/compiler versions and underlying rights remain release-specific. Some font/native notices are outside dist-info (Matplotlib STIX/DejaVu and SciPy); new local notice collector covers these, rejects absolute/traversal/outside paths and conflicting copies.
- OSV completed 27 exact version pairs: only Pillow 13.0.0 matched GHSA-rr9w-vmjp-9cg9. [Canonical advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9) still lists no patched version, and PyPI latest observed 13.0.0; diagnostic locks are blocked for new build pending remediation/review, not an audit waiver. 10 exact CPE queries against the official installer reference completed, 25 matches across CPython/OpenSSL/SQLite/XZ (including historical mappings); not confirmed applicable, prioritize actual SQLite and XZ inclusion/ranges/upstream advisories, including [CVE-2026-119371](https://nvd.nist.gov/vuln/detail/CVE-2026-119371) and [CVE-2026-34743](https://nvd.nist.gov/vuln/detail/CVE-2026-34743). Zero matches for other selected CPEs do not establish completeness. No new proposed surveillance snapshots until final input selection; central monitoring remains active for existing reference records.
- [Official CPython 3.14.11 conventional Windows x64 installer](https://www.python.org/downloads/release/python-31411/) SHA-256 `6151191bc5710e215e92edd214056313415330105e563c8028b78054539dabae`; official [installer SBOM](https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe.spdx.json) downloaded, SHA-256 `a44861a76619a099eb5bd66c19adc30ec0ffac14edd92dbba17756768bf964f6`. Official references include Tcl/Tk 9.0.5.0 (script patchlevel 9.0.5), OpenSSL 3.5.10, Expat 2.11.0, zlib-ng 2.2.5, SQLite 3.50.4.0, XZ 5.2.5, zstd 1.6.0; 13 named dependency source archives downloaded and SHA-256 verified against SBOM, 52 verbatim notice candidates with per-member mapping/hashes. SQLite source archive has no separate LICENSE candidate; [upstream core public-domain statement](https://www.sqlite.org/copyright.html) is relevant reference, not blanket clearance for all included scripts/extensions. Actual Windows installer and native files not examined here; retain actual provenance/PE/notice version and use this reference only for verified matching content. Do not copy old CP312/Tcl8.6/zlib notices, or assume all installer components are shipped.
- Version-neutral source adapter previews: restored new DL configuration validation while integrating DPAPI read/write; RL desktop `pyproject.toml` removes Streamlit runtime and web console entry point, retains Streamlit in development extra for full source tests. Preserve canonical scientific source and source release metadata; previous Store version/changelog bump not repeated and guard rejects version <= existing public version. DL already calls `multiprocessing.freeze_support()` before GUI; actual frozen spawn remains acceptance. Historical build scripts still enforce CPython 3.12 and old runtime-notice scheme: intentionally not yet activated for CP314. New notice candidate coverage includes package-data paths. Local sparse source files fetched at exact heads, Git blob hashes checked; reapply to clean sparse snapshots, every adapted expected blob and changed path set verification PASS: RL 30 paths, patch SHA-256 `ab5a292caccfa44059511d0cb64fcc6594f24eed98e6a22b775d25a5c592f065`; DL 19 paths, patch SHA-256 `4dcda5e79ae5838ef50f546d45a097be8ea40659f5ccfd798ccac4cf542f4f66`. CPython 3.12.16 local: 12 focused manifest/notice structural synthetic tests per app PASS (one artwork test per app deliberately deselected because no binary asset in sparse checkout); Ruff 0.16.10 lint/format targeted scripts/tests/env PASS, compile and diff PASS. No full checkout tests, Windows DPAPI for new DL draft, or final packaging claims. Regenerate source.json/patch after final source heads and version selection, especially DL local fix; do not use preview as active recipe.
- Read-only `inspect_cp314_runtime.py` provided privately (SHA-256 `2fe2ee2a9ffc02f81ce46c26751bc5999910799cd459091ffc3d70cfca1ba0f2`): gathers runtime module versions, machine/hashes of installed DLL/PYD/EXE, Tcl/Tk exact script markers and installed notice refs without app invocation/build. Synthetic inventory/unsupported-host refusal PASS; Windows execution pending, one shared runtime inspection sufficient for both apps. Follow with exact CP314 notice handling and native redistribution review. WACK, release identity/version choice, final scientific/frozen functionality, no-network/privacy, legal and public publication gates remain distinct.

### 2026-12-26 — DifferentialLab exact Windows fix and refreshed version-neutral adapter

- Owner-relayed Luna report: Windows CPython 3.14.11 x64, Tk 9.0, base `de81fd03448d8e37866adffb07cfa9e533c15f95` plus exact patch SHA-256 `f1a6dc1bd8b99d60a2635b82c8e0495241519f0630b46ff2be625f4193204a13`. 30 tests passed (10.55 s), Ruff 230 files/lint/format, Pyright zero findings, pip check and git diff check PASS. Actual Figure-eight preset preserved the 3D selection on reapplication, padded zero z/v_z, returned to 2D; 3D solve PASS. Four phase-space panels and five conserved-quantity/diagnostic axes appeared, separate scales, MathText momentum legends, no observed clipping. Normal exit and no checkout-associated processes. Window maximized; nonplanar example and narrow/other DPI not checked. Actionlint not available on Windows; local checksum-verified actionlint 1.7.12 passed the six-file patch's workflow subsequently.
- Published exactly the six validated files to draft [DL #39](https://github.com/DOKOS-TAYOS/DifferentialLab/pull/39), head `13cae397465bbafa1bba4dfed28a1640ae9a3027`; verified six original and six resulting Git blob SHAs, one-commit comparison, non-forced branch advance and draft status. New [functional CI](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51947047033) queued and [security audit](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51947047094) in progress at review. Existing 125-default and earlier cancellation evidence remains relevant (no mathematical inputs or cancellation implementation changed here). Do not waive Pillow, merge or require a repeat of already approved visual checks without a material change. RL head unchanged.
- Private checkpoint 09: refreshed DL source adapter to `13cae397465bbafa1bba4dfed28a1640ae9a3027` (19 paths, `source.patch` SHA-256 `4bf20550bc56f1ae11d05f03a11938037235c79e14291707646412001886ba46`, `source.json` SHA-256 `3ba4892b9fa943cb882603573f53e488c51ed1da9c7f3aaec3bcf063aa760e93`). Only adapted pyproject postimage changed to preserve the new Pyright configuration; all other 18 resulting Git blobs unchanged. The project metadata and dependency roots are unchanged, so previous diagnostic lock evidence retained byte-for-byte, still blocked for approval. Clean sparse reapplication, all 19 resulting hashes, compile/diff, 12 focused structural tests (one artwork deselected) and targeted Ruff PASS. This is not a full checkout or new Windows DPAPI test. Runtime inspector remains the same and Windows report pending. No new release version selected; historical CP312 guard remains; no changes to active Store recipe or any package construction, signing, submission or release.

### 2026-12-26 — installed runtime reference and remote recovery inputs

- DL #39 exact head `13cae397465bbafa1bba4dfed28a1640ae9a3027` [functional CI](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51947047033) completed successfully; [audit](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51947047094) found only Pillow 13.0.0 (CVE-2026-137940) in both Python 3.12 and 3.14. RL unchanged. Source functionality and security clearance remain distinct. No waiver.
- Owner-relayed broad Windows runtime reference: original inspection script hash verified by operator, exited 1 on missing loose script markers. CPython 3.14.11 conventional x64, OpenSSL 3.5.10, Expat 2.11.0, SQLite 3.50.4, zlib API 1.3.1.zlib-ng and zlib-ng 2.2.5, Tcl runtime 9.0.5/Tk header 9.0 and reported Tcl/Tk DLL PE version 9.0.5. The PE zlib resource 1.4 is not its API/library version. XZ SBOM 5.2.5 and `_lzma.pyd` present but actual linked XZ version not independently proven; original installer hash/Authenti­code not verified on this host. Reported original JSON hash retained privately by owner; no independent byte validation or final-payload assertion.
- Upstream exact [CPython 3.14.11 _tkinter.c](https://github.com/python/cpython/blob/v3.14.11/Modules/_tkinter.c), [PyInstaller 6.22.3 Tcl/Tk hook](https://github.com/pyinstaller/pyinstaller/blob/v6.22.3/PyInstaller/utils/hooks/tcl_tk.py), and official Tcl/Tk 9.0.5 core script markers reviewed: the modern Windows layout can embed library ZIPs in DLLs. Missing loose scripts therefore do not establish an installation defect. New focused inspector under `preflight/RLDLInputs/` examines embedded/companion ZIPs or loose markers, hashes relevant bytes, checks prior DLL hashes when old private JSON supplied; no GUI/extraction. Seven synthetic tests PASS. Repeat only this targeted Windows check. Do not strip or rewrite the embedded DLLs.
- Durable recovery under [preflight/RLDLInputs](../preflight/RLDLInputs/README.md): exact version-neutral draft adapters, diagnostic locks, wheel inventories/member hash metadata, public installer SBOM and native source/notice provenance, and verification code. No private installed JSON, private binary artifacts or personal paths. Added upstream notice reference restoration using exact recorded artifact/member hashes with path/size/duplicate/overwrite guards; five fixture tests and all 52 prior notice file hash/member checks PASS. Ruff and syntax PASS. The reference material is not a final notice bundle; no source archive reacquisition performed this round. Historical guards and active app recipes unchanged. All new paths are outside candidate workflow triggers, no other project changed. Use the remote checkpoint instead of requiring manual ZIP download to resume.

### 2026-12-26 — Tcl/Tk reference confirmed, native review and notice preview

- Owner-relayed targeted Windows report: original tool SHA-256 `525a4a71690367c1d054f06c14275fe1578758c3c2a4d04b6a95936d5d8aba1a`. Both DLLs and companion ZIPs are readable; the same Tcl/Tk DLL hashes as the first report, Tcl zipfs loaded, Tcl patchlevel and both core scripts declare 9.0.5. Both copies of each core script and notice have identical SHA-256. Exit 1 was a checker defect (CRLF and two byte-identical copies); not a runtime failure. The reported original JSON remains private, not independently byte-hashed here.
- Independently converted the official exact Tcl/Tk 9.0.5 upstream script and notice reference bytes from LF to CRLF in memory: all four computed size/SHA-256 pairs exactly match the owner-reported script/notice pairs. Public expected hashes and source links are recorded in `runtime-notice-plan.json`; no private host inventory uploaded. Fixed the checker to accept CRLF and identical repeated marker hashes while rejecting genuinely divergent content and incorrect versions. Local exact upstream markers and 9 synthetic inspector tests PASS. No repeated Windows inspection required.
- [Native reference review](../preflight/RLDLInputs/NATIVE_REFERENCE_REVIEW.md) triages all 25 original NVD hits: 9 are other named products, one old Expat issue fixed in 2.1.0; remaining conditional SQLite/XZ cases retain exact-payload/feature/reachability review. NVD normalized SQLite 3.50.4/Tcl 9.0.5 query confirmed unchanged 14/0 matches. For SQLite 3.50.4, upstream specifies fixes in versions 3.52.0, 3.53.2 and 3.54.0; CPython Windows project enables FTS4/5 and R-Tree. Evaluate SQLite exclusion if it is only an optional collected dependency; no blind removal. CPython's XZ linkage is static and normal wrapper stream decoder uses index hashing instead of the affected paired index APIs, a source-level indication only; exact version/provider and reachability still require final payload. Pillow advisory still lists no fixed release; PyPI latest reviewed 13.0.0. No suppression.
- [Runtime notice plan](../preflight/RLDLInputs/runtime-notice-plan.json) maps five matching reference components (Tcl, Tk, OpenSSL, Expat, zlib-ng) to staged verbatim notice paths; additional runtime, CPython LICENSE, optional native libraries, Tcl extensions, actual CRT and rights explicitly remain. New `stage_runtime_notice_preview.py` stages only the five verified upstream notices and records NOT_APPROVED_FOR_BUILD. Successful local run against previously verified reference bytes; 5 new synthetic tests plus 5 restoration and 9 inspector tests PASS, Ruff PASS. This is a package-free reference stage, not the complete release license closure. Prefer reviewing MSIX VCLibs Desktop framework and the actual x64 provider/alias requirements; unresolved entitlement for app-local binaries remains a gate.
- No active recipe, manifest, current published inventory, dependency lock, other app, build or submission changed. Remaining: select fixed compatible inputs or evidence-backed review, exact final source versions and reviewed CP314 recipe; Windows DL DPAPI and native/CRT/third-party rights, listing and private release gate. Retain the source CI results and do not rerun previous tests without material change.

### 2026-12-26 — exact static source/wheel review and CP314 recipe plan

- [CP314 recipe plan](../preflight/RLDLInputs/CP314_RECIPE_PLAN.md): checked 197 exact application source Python files, 27 hash-verified Windows wheel inputs and 218 PE files using a reproducible package-free inspector. No target identifiers in app source; optional SQLite/LZMA paths exist in dependencies. Source/adapter evidence supports testing SQLite exclusions rather than assuming absence; keep LZMA pending exact provider review; prefer fixed Pillow or explicitly reviewed exclusion with final inspection.
- Both NumPy and pandas wheels carry the same renamed CRT DLL; two NumPy extensions and one pandas extension import its exact hashed filename. A conventional VCLibs framework is not a drop-in replacement for this alias. Preserve the exact bytes and rights/provider gate instead of blindly removing or rewriting DLLs. Three focused inspector tests and Ruff PASS.
- Remaining Windows source task: DL exact adapter DPAPI/frozen-path tests. Read-only installed VCLibs reference and scoped SQLite import-block tests can inform the future recipe; no construction required. The historical active recipes, final versions, security gates and published products remain unchanged.

### 2026-12-26 — exact wheel notice preview and native license crosswalk

- [License review](../preflight/RLDLInputs/WHEEL_LICENSE_REVIEW.md): verified exact license inputs; 69 RL desktop and 44 DL desktop notice entries (all 57/33 declared License-File entries matched), plus 68 separate tool entries. Hash-guarded stage tool ran successfully on exact wheels without installing them; 9 synthetic tests and Ruff PASS. This is a notice preview, not final coverage or approval.
- Both apps' exact NumPy ILP64 and SciPy LP64 OpenBLAS DLL hashes match previously investigated shared Store evidence. ILP64 original publishing artifact is linked to its wrapper/source; LP64 original build provenance and both linked runtime/source duties remain incomplete. Preserve distinct source/notice and exception review rather than assuming GPL incompatibility or exemption.
- Confirmed wheel-vendored MSVC alias PE metadata 14.40.33810.0, separate from historical app-local version; certificate presence is not trust validation. Exact bytes do not establish licensing or VCLibs compatibility. No change to providers.
- Checked source MIT/NOTICE/THIRD_PARTY_LICENSES blob identities. Prepared two documentation-only patches for the later reviewed source heads; no change to either head while Windows tests run. RL desktop asset variants require attribution confirmation; DL's three brand assets are explicitly attributed. No change to active recipe, current inventory, other apps, builds or submissions.

### 2026-12-26 — Windows DPAPI complete and SQLite exclusion probe

- [Owner-relayed Windows evidence](../preflight/RLDLInputs/WINDOWS_SOURCE_CHECKS_20261226.md): exact DL adapter DPAPI/frozen-path tests both PASS; DL representative ODE and PNG with SQLite blocked PASS. RL Windows SQLite test INDETERMINATE because pandas/openpyxl missing. Both source heads and all four adapter blobs unchanged from the tested Store commit.
- Independent RL smoke probe on exact source archive + adapter in Linux CPython 3.12.16 with different dependency versions: CSV/XLSX load, y=2x+3 fit and PNG PASS with SQLite blocked and no attempted/loaded SQLite module. Reusable probe enforces exact target versions on Windows; Ruff PASS. This is not frozen inclusion evidence.
- Windows current-user VCLibs inventory: 140.00.UWPDesktop 14.0.33728.0 x64/x86, framework OK. Does not determine the PE provider, hashed alias compatibility, entitlement or minimum manifest version. AllUsers denied. No need to repeat inventory.
- Remaining source-only Windows task: only RL scoped SQLite check in temporary CP314.11 x64 venv with verified exact diagnostic desktop wheel set. No source or active recipe changed, no build/submission. Keep DL exclusion as a proposal and both final payload checks as release gates.

### 2026-12-26 — exact CP314 Windows notice and manual construction safeguard

- [Native notice closure](../preflight/RLDLInputs/CP314_NATIVE_NOTICE_CLOSURE.md): verified 12 CPython v3.14.11 source blobs and the eight source notice inputs; reproduced the 35,407-byte Windows LICENSE.txt aggregate with SHA-256 `935cf13e19f8c31b497d20b05d73623431a226b230c3599bc30fa3348979bc68`, exact owner-reported reference match. Stored exact reference, assembly plan/guarded reproduction and source hashes. Actual selected build-host and final payload still require verification.
- CPython Windows project selects mpdecimal 4.0.0; verified all 73 XZ static compile source paths, 71 public-domain markers and two generated tables, no GPL/LGPL marker in reviewed headers. Tcl source reports LibTomMath 1.3.0. These narrow the matching notice candidates, not final inclusion/entitlement. Do not repeat the exact OpenBLAS/CRT investigation: source/source-delivery and rights/provider decisions remain.
- Draft Store PR changes only RL/DL candidate workflow routing: manual dispatch, exactly one app, main, explicit boolean construction authorization default false. Historic Python 3.12 recipe and version guards intact. Other managed routes unchanged; lightweight CI policy tests and actionlint pass. Scheduled surveillance remains independent. No construction or delivery authorized.
- Scope boundary: before private candidate, close final source selection, input/security/rights choices, reviewed recipe and build authorization. After authorized candidate, close exact collected-file notices/security, installed UI/settings/functionality and listing/terms/market gates. Avoid repeatedly auditing components whose final collection is unknown or redoing successful source Windows checks. The later exact RL Windows SQLite follow-up is recorded below.

### 2026-12-26 — both representative SQLite exclusions validated on Windows

- [Owner-relayed exact RL Windows result](../preflight/RLDLInputs/rl-sqlite-source-windows-reference.json): Store `37f31466e87b7e5d8509fdb765a222a7e90ee924`, RL `49b751ea304409cb49e8ee1e3a1e8c9c761328a1`, previously verified adapter, conventional CP314.11 x64. All 19 locked wheels installed from local verified hashes, pip check PASS, probe with --require-candidate PASS (CSV/XLSX, 5 rows, y=2x+3, PNG 25,165 bytes; zero SQLite import attempts/loaded modules). The adapter, lock and probe blobs are unchanged in the current checkpoint. This closes the earlier missing-dependency uncertainty for the representative source paths, not final frozen inclusion.
- Prepared two exclusion-only PyInstaller command overlays in `preflight/RLDLInputs/recipe-drafts/`, each bound to its exact adapted builder blob and source commit. Both preimage/postimage checks, git apply --check/application to isolated copies, syntax parsing and Ruff check/format with project configs passed. No active app/script recipe modified, no version guard changed, no build. RL web exclusions preserved. Both apps require exact final PYZ/CArchive/module/DLL absence and frozen acceptance before declaring SQLite not distributed.
- No more repetitive Luna source checks needed; the new package-free Windows preflight tests actual recipe inputs, not those source workflows. Remaining common pre-candidate work: final source/version selection, migration of actual CP314 recipe and checked notice input, Pillow advisory decision, OpenBLAS/GCC-runtime and CRT redistribution/provider evidence. Final Store requirements and exact payload/installed acceptance are separate gates; construction still requires explicit authorization.

### 2026-12-26 — CP314 builder staging and native decision gates

- [Native decisions](../preflight/RLDLInputs/NATIVE_RELEASE_DECISIONS.md): rechecked canonical Pillow advisory/PyPI (13.0.0, no fixed release yet); prepare conditional analysis exclusions, not source audit suppression. Owner explicitly confirmed individual Visual Studio Community 2026 route for RL/DL and authorship/redistribution rights for their logo/icon variants. This does not resolve actual Microsoft provider eligibility, terms or linked material rights. OpenBLAS source trees and LICENSE blob checked at pinned upstream commits, retain unchanged exact wheel DLLs as preferred route, conditional exception/source-material review remains, particularly original LP64 provenance.
- Exact wheel CRT alias report (19 RL inputs, DL subset): two identical alias DLLs, three ordinary import consumers, only three distinct named symbols, both exact original providers export them. No bound/security directory or delay alias import in those consumers; other alias literals only the two wheel RECORDs. No PE edited. This narrows the later provider and modification review, not final closure or entitlement.
- [CP314 private recipe draft](../preflight/RLDLInputs/CP314_PRIVATE_RECIPE_DRAFT.md): both sequential builder overlays verified against exact adapted blobs. Conventional CP314.11 runtime guard and real notice-preview fingerprint/roster/hash checks, SQLite and conditional Pillow exclusions, RL desktop web exclusion, existing monotonic version guards and explicit construction guard retained. Both overlay apply/syntax/Ruff PASS; synthetic notice staging and changed-notice rejection PASS for both. Separate new preflight verifies lock/inventory and exact wheels (19/14 runtime and 9 tools); 11 exact public source notice texts stored verbatim (34,643 bytes), plus actual base LICENSE/Tcl/Tk member checks produce 14 conservative reference texts. Actual Windows host not rerun here. Five synthetic preflight and four frozen-exclusion gate tests PASS; Ruff PASS. New RL/DL-specific frozen exclusion scanner reuses the established archive reader and accounts for exact Tcl/Tk ZIP containers and SQLite PE imports. No payload generated.
- Remaining before private freeze: final source/version selection and source notice updates, reviewed CRT provider/route and OpenBLAS obligations, latest vulnerability and exact input selection, actual Windows preflight compatibility, integrate package-only path and manual workflow against new recipe. Do not select or dispatch old CP312 workflow, do not set construction authorization, and do not pack twice. User confirmation of Community route and logos is not approval to construct or publish. Source heads and historical active app/scripts/other project paths unchanged.

## Roadmap — remaining steps to completion

| Gate | State / next action |
| --- | --- |
| A. Published release inventory and security triage | Installed executable hashes, key native versions and specific Pillow module absence established by operator for 1.1.5.0/1.0.2.0. Exact complete sanitized production inventory still incomplete; preserve historical records and add evidence-backed versions without assuming candidate inclusion. No rebuild justified by this advisory alone. |
| B. Sustainable maintenance | Automatic inventory monitor, offline tests, source CI/Dependabot/GitHub security settings and maintenance policy prepared; scheduled OSV run verified (review signal); confirm owner notification receipt, current main CodeQL, independent alert coverage, periodic native review. No automatic package build for monitoring. |
| C. Source readiness | RL desktop/web representative Windows checks, adapter DPAPI, focused web fix and final functional source CI passed; normal exit at installed acceptance. DL 125 defaults, normal Lorenz, real cancel/X, reattempt, metrics and exit passed; 3D preset, phase-space and diagnostics passed on Windows; exact correction committed; functional CI passed; narrow/DPI/nonplanar installed visuals and frozen PID termination remain; adapter DPAPI/frozen-path tests passed. Both draft branches remain separate; no bypass of Pillow/source security checks. |
| D. Exact candidate inputs | CP314.11 installer reference and diagnostic wheel-only locks verified; 27 exact wheel files and OSV reviewed (Pillow blocked). Local Store adapters prepared; both representative Windows SQLite-block checks passed and exclusion-only recipe drafts validated. CP314 builder and exact notice integration staged in isolated overlays; owner confirms VS Community route and asset rights. Final source/version selection, offline approved closure, native/third-party rights (OpenBLAS and CRT provider), actual Windows preflight PASS; concrete provider redistribution decision, final selected inputs, actual native closure and activation of the reviewed one-pack draft remain. Check actual listing/terms/privacy/market context and unresolved applicable obligations before authorizing distribution. |
| E. Private candidate | On explicit approval, one private freeze/MSIX per justified app using reviewed inputs; exact inventory, hashes, notices, native/CRT, capability and passive security checks, appropriate WACK/installation route. Do not retain unpublished products in public artifacts or weaken host protections. Rebuild only for a material correction. |
| F. Installed acceptance and publication | Use [functional acceptance](FUNCTIONAL_ACCEPTANCE.md), installed-package privacy/network, accessibility, version and upgrade/settings tests. If Store-signed private testing is needed, separate submission/audience authorization, certification and consumer acceptance. Obtain explicit public release approval; record actual final package/listing/settings and evidence. |
| G. Ongoing operation | Verify post-release identity/installation, inventory enrollment, support policy and monitor heartbeat; preserve private evidence and historical supported versions. Keep latest stable maintained, triage by severity/applicability without automatic rebuilds. |

### Pre-candidate compliance review (not final clearance)

Use the [mandatory 20-item checklist](STORE_RELEASE_PLAYBOOK.md#mandatory-release-compliance) and [release-license gate](../RELEASE_LICENSE_CHECKLIST.md) as the authoritative final review. Both Store desktop privacy notices, support and security policy exist and have relevant documented controls. Reuse unchanged evidence; update only changed data flows, terms and assets. The next candidate does not exist yet; no item is being declared finally satisfied on those bytes.

| Checklist item(s) | Present basis / remaining evidence |
| --- | --- |
| 1 privacy; 7 minimization; 20 deletion | Published desktop notices describe local processing, user-directed exports, DPAPI preferences, no default persistent diagnostics and support/deletion terms. Both source-adapter DPAPI checks passed. Inspect actual new payload network/capabilities, storage, upgrade and deletion/retention. Verify real support handling, not only text. |
| 2 terms; 16 publisher | Verify applicable existing Store/listing/contract and developer/trader information in actual Partner Center/markets, not a new acceptance. MIT source licenses are separate from terms. |
| 3 refunds; 10 charges | Free apps without paid features are the documented objective/current listing report; verify exact price/markets, any paid/external service and refund applicability. Likely N/A for app purchases if no purchase occurs, not yet final. |
| 4 cookies; 5 cookie notice; 6 forms; 17 parental permission; 18 email unsubscribe | Determine real application, listing, support and any hosted web technology/data/marketing context. Do not introduce needless notices or consent dialogs where justified N/A. Verify actual applicable data collection and third-party terms. |
| 8 libraries; 19 assets | Review exact runtime, native components, tools actually redistributed, copyright notices, fonts/icons/assets, redistribution/modifications and source duties. CRT remains conditional; no blanket legal clearance. |
| 9 deceptive design; 11 reviews; 12 promises | Confirm honest listing/rating/claims and absence of misleading interactions; distinguish 125 finite/time tests from general scientific accuracy; address RL stale-result behavior in source web edition. |
| 13 alternatives; 14 contrast; 15 keyboard | Verify representative actual UI and listing/website access including graphical results alternatives, focus, keyboard and readable contrast; optional enhancements distinct from applicable requirements. Current screenshots do not prove accessibility. |

RegressionLab hosted service is a separate scope (actual deployment/logs/retention, privacy/terms, external providers and any consent/cookies). The standalone loopback test does not establish hosted compliance. Do not let web-only dependency/UX work imply a change to the Store desktop distribution.

## Passive candidate check (only if an actual candidate exists)

Reuse the [Pillow verifier](../preflight/PillowApplicability/README.md) with the app-specific selector `--app rl` or `--app dl`; supply the reviewed executable hash and the actual onedir path. Prefer a compatible official fixed wheel. This check is not a substitute for source audit, final payload review, legal or functional clearance; reject missing/changed/unexpected material rather than claiming non-applicability.

## Next decision gates

1. Complete Windows source checks at the exact reviewed commits and review fresh source CI, security findings and scheduled monitor evidence; preserve existing protections.
2. Select final source commits and a reviewed compatible conventional CP314 x64 patch. Independently collect the runtime/native SBOM, exact wheel and tool hashes, applicable notices and rights evidence. Validate the actual recipe against the selected inputs; the historical 3.12 recipe remains unchanged until those inputs are ready.
3. Obtain separate one-candidate authorization for each affected app. Only then produce private exact candidates; verify inventory, notices/native/CRT obligations, signature and functional/installed checks and appropriate listing/terms/privacy/accessibility gates. Separate build from Store submission and publication; keep the currently distributed packages unchanged meanwhile.
4. Review the hosted RegressionLab service independently, including logger/deployment settings and actual retention. No assumption of compliant hosting, no transfer of desktop privacy claims.

### 2026-12-26 — OpenBLAS exact source/notice and one-pack draft

- Full source archive recovery for both shared OpenBLAS variants: reconstructed pinned upstream Git trees from 12,622 ILP64 and 12,550 LP64 files; both wrapper trees including their exact submodule Gitlinks verified (49/41 file blobs). Downloaded the two exact published upstream reference wheels as data and independently matched their DLL bytes to the locked NumPy/SciPy wheels. Both standalone wheels carry identical 46,462-byte Windows license/notice text; reconstructed from each wrapper's original notices and matched by SHA-256. [Evidence, immutable URLs, exact original notice and verifier](../preflight/RLDLInputs/NATIVE_RELEASE_DECISIONS.md#exact-source-archives-and-separate-notice-recovery) are now durable in this draft; no source/binary archives published and no compilation. LP64 original build/linked runtime identity and GCC runtime exception/material delivery still conditional; no final rights declaration.
- Added third sequential exact-postimage overlay to both adapted builders, removing the initial packing path and retaining construction authorization and version guards. Separate stage metadata generation uses original artwork and reserved identity, win32App/mediumIL, optional explicitly selected Desktop VCLibs dependency. New [pack-only gate and runbook](../preflight/RLDLInputs/CP314_PRIVATE_RECIPE_DRAFT.md) preserve immutable raw onedir, add exact ABI-specific notices, review full file changes, require explicit final stage and SDK fingerprints/pack authorization, invoke MakeAppx exactly once, check each staged packaged byte and permitted SDK metadata. Nine synthetic gate tests and two archive tests pass; both overlays applied to isolated exact preimages, resulting blobs match and unauthorized freeze refusal, Python syntax and app-specific Ruff pass. SDK invocation mocked, no actual Windows SDK layout verified.
- Windows operator is currently validating reference CP314 exact locks/notices and official CRT provider on the earlier Store draft head `22c01dbeb6297c74c1665a0dd778aa0640999c16`; preserve that report's scope. No additional source or runtime probes requested for already covered cases. Next decisions: use actual CRT provider evidence to select and implement scoped stage-native adjustment; resolve OpenBLAS remaining rights/material question (seek authoritative clarification if needed); choose actual release versions and latest security-compatible inputs, then activate the reviewed recipe only with approval. Final exact payload/functional/Store terms checks remain. No changed active workflow, source PRs, packages, signing, Store submission or other app projects.

### 2026-12-26 — Windows exact preflight and official REDIST evidence

- Owner-relayed PASS at exact Store draft 22c01dbeb6297c74c1665a0dd778aa0640999c16, CP314.11 conventional x64, 19/14 runtime wheels and nine tools, exact preview SHA-256 fba88a043af25338166ff52cb7802f455627e7e29620542bdf271cc5b18fc0d5 for both. CRLF conversion of locks avoided via exact original committed bytes, no relaxed checks. Scoped .gitattributes protects exact reference data; synthetic core.autocrlf=true checkout preserved all six lock/inventory bytes. No repeat required without changed inputs.
- [Official REDIST reference](../preflight/RLDLInputs/windows-redist-reference.json): owner reports all ten x64 VC145.CRT files from official VS Community 2026 REDIST, file/product 14.52.37029.0, Authenticode Valid (Microsoft Windows Software Compatibility Publisher), full hashes; three required msvcp140.dll exports PASS. No independent signature validation here or claim of ABI/legal/framework suitability.
- [App-local CRT staging draft](../preflight/RLDLInputs/stage_app_local_crt.py), conditional on provider/rights selection, reuses existing guarded PE closure and exact modification notice on a new private stage; checks original stage hash, exact 10 provider hashes/version/architecture, reviewed alias consumer preimages, selected copied provider bytes and full per-file diff. Four synthetic tests, Ruff and line-ending checkout PASS. No execution of native adjustment on actual Windows bytes, no build, no active workflow activation, no installation or submission. Only actual collected input, dynamic/PE closure, rights and minimum supported Windows test can clear the selected route. Preserve the OpenBLAS and Pillow distribution gates. Candidate authorization remains separate.


### 2026-12-26 — single integrated CP314 recipes and public source separation

- Canonical PRs remain draft [RL #50](https://github.com/DOKOS-TAYOS/RegressionLab/pull/50)
  `49b751ea304409cb49e8ee1e3a1e8c9c761328a1` and
  [DL #39](https://github.com/DOKOS-TAYOS/DifferentialLab/pull/39)
  `13cae397465bbafa1bba4dfed28a1640ae9a3027`, both functional source CI
  PASS. Both retain Python >=3.12; RL retains canonical Streamlit runtime,
  CLI and launchers. Store-only adapter removes desktop-runtime web
  dependency/entry point (not from original) and freeze exclusions remain
  scoped. Earlier Windows source/GUI/Streamlit checks stand, with known
  limits on platform coverage, hosted service and installed acceptance.
  Source audits continue to fail on the outstanding Pillow advisory; no
  fixed official wheel available at this review. No source branch changes.
- [Integrated recipe](../preflight/RLDLInputs/INTEGRATED_RECIPE.md):
  exact source pins, original and adapted blob hashes, consolidated prior
  overlays, proposed versions 1.1.6.0/1.0.3.0 only in the isolated Store
  copies. Both sparse clean reapplications match all recorded remote base
  blobs and adapted hashes, with 32/20 changed paths. Four materializer
  fixture tests and Ruff PASS. Actual full/Windows materialization still
  needs validation (direct HTTPS Git fetch blocked by certificate trust;
  no verification bypass). No dependency installation or program build. Replaces
  draft old workflow with guarded manual source preparation only; actionlint
  PASS. No dispatch or merger; historical active apps/scripts/runtime
  trigger paths untouched.
- [Native decisions](../preflight/RLDLInputs/NATIVE_RELEASE_DECISIONS.md):
  prefer unchanged authentic official VS 2026 app-local REDIST for
  actual win32App/mediumIL; verified official Community 2026 terms
  document digest and distribution conditions. Actual EULA/Store terms,
  downstream agreement, servicing and native compatibility remain gates.
  OpenBLAS exact original wheel DLLs/notice and both public source/wrapper
  trees retained, added nine compiler/MinGW exact texts with blob and
  SHA-256 checks; original LP64 publishing provenance/link attribution
  and applicable obligations remain conditional. No source offer, license
  acceptance, candidate, SDK packing, signing or publication.
- Next: confirm approval of selected source/version and scoped native
  and Store legal path; then one authorized private freeze per app and
  actual passive/functional/rights validation. No new Windows check is
  required to repeat the previously passed source, wheel or REDIST
  reference checks; materialization can be validated once in the next
  private phase before any freeze. Keep current published products and
  TNE/TransTools unchanged. Store draft PR #193 is the remote handoff.


### 2026-12-26 — full source recipe verification and exact notice gate

- Store #193 preceding exact head `0419572524aeeaf92aed3f59497d153cffc22d2d`:
  GitHub [Workflow validation](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/51956271013)
  PASS. Source PR heads/main bases unchanged; RL/DL functional CI PASS and
  separate source security failure on Pillow (advisory still unpatched).
  Source PRs contain 25 RL / 44 DL changed paths, including supported
  runtimes, dependency/security CI, RL web result privacy and DL
  solver/default/GUI/cancel improvements. They remain drafts, not main.
- Full canonical GitHub fetch/materialization PASS for both apps
  using environment trust CA, no disabled TLS. Updated Store-only
  notices, exact artwork/notice identities and extracted pure stage
  XML writer. Both revised full source checkouts again PASS with 34/22
  patched paths; existing manifest/activation tests 20/20 per app,
  portable recipe validation PASS for actual manifest routes, lock roots,
  mock freeze command and authorization refusal. No real freezer or MSIX.
  Draft manual source-preparation workflow now runs both exact source
  materialization and portable validator; actionlint and 11 route tests PASS.
- Exact source notice hashes, 14 CP314 runtime reference notices, 69 RL /
  44 DL wheel text candidates plus two PyInstaller/hook input notices
  are checked by [pack notice gate](../preflight/RLDLInputs/verify_release_notices.py).
  13 synthetic pack tests PASS. An exact notice-only fixture passed both
  app gates from verified text bytes; reconstructed CRLF runtime index
  SHA-256 matches operator reference. No Windows runtime inferred from
  fixture. Raw notices must remain intact; known exact missing notice
  additions can be supplied on the stage without re-freezing.
- [Store license review](../preflight/RLDLInputs/STORE_LICENSE_REVIEW_20261226.md):
  official App Developer Agreement 8.11 effective 2026-04-17 and
  Additional license terms/Usage Rules reviewed; bilingual Microsoft-only
  scoped draft proposed but not operative. Owner asked to report existing
  Additional license terms and accepted ADA version, no changes or acceptance.
  LP64 original wrapper Actions query returned no runs; exact ILP64 log
  retry unavailable. No claim of required original link map or of
  unconditional compliance; scope actual applicable OpenBLAS compiler
  exceptions/source/material duties with qualified review. Preserve both
  original upstream DLLs and verified notices. Do not rebuild just for
  source attribution. Actual staged/installed evidence and publication
  authorization remain. No other projects, main branches, packages,
  Store settings or signing/publication changed.

### 2026-12-26 — upstream-first release preparation checkpoint

The owner requested that broadly useful improvements belong in the original
repositories, not only Store adapters, and intends a new GitHub tag/release
for both apps after validation. Retain the MIT source and free Store model,
full original desktop/CLI channels, RegressionLab Streamlit, and Python >=3.12.

- Current remote drafts: [RegressionLab #50](https://github.com/DOKOS-TAYOS/RegressionLab/pull/50)
  `f976dd68cf2fad8b72f2546474785382452e9252`; [DifferentialLab #39](https://github.com/DOKOS-TAYOS/DifferentialLab/pull/39)
  `455102a4373c7b788ebd4c14eab2f828c5faa585`. Both repositories are now
  unarchived. They remain open, not merged or released. Both original
  repositories now carry the previously reviewed Store adapter minimum
  setuptools >=84.1.0, wheel >=0.46.2 and pytest >=9.0.3; RL also Black
  >=26.10.1 in the dev extra and requirements-dev. PyPI metadata for those
  releases supports >=3.12. Canonical project runtime dependencies,
  entry points and Python minimum remain byte-equivalent at the metadata
  value level. Source-oriented third-party license documents now distinguish
  MIT source, dependency list, actual redistributed payload and native
  notices, and their listed requirement ranges match the project metadata.
- RL additionally promotes the generic optional in-memory plot generation
  for 2D fit, 3D fit and residual plots, transient image rendering and
  explicit figure export from the Store adapter. Defaults and existing
  source auto-saving behavior remain unchanged; no web dependency or
  feature removed. A repeat-logging repro showed the old file handler was
  still open; the shared fix now closes replaced file handlers. Image file
  loading uses a context manager. Local Python 3.12.16: 34 plot/logger tests
  PASS (including PNG/JPG/PDF export and in-memory rendering), direct
  Agg probes passed for 4 plot types, legacy saving and logging close.
  Ruff lint/format PASS on both full source copies; source syntax and
  manifest checks PASS. No GUI rerun or dependency-resolution/build
  test for the new tool floors locally; the exact last commits have fresh
  [RL functional CI](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/51960013433),
  [RL security CI](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/51960013474),
  [DL functional CI](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51960029141),
  [DL security CI](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51960029126)
  pending at this checkpoint.
- Keep the generic plotting/export code, resource cleanup and dependency
  minima upstream when refreshing the Store adapters; reuse it rather
  than patching it twice. Keep Store identity, activation/restart,
  per-user frozen data routing and DPAPI migration scoped to the
  Windows package, along with frozen log/persistence policy, packaging
  exclusions, REDIST and exact wheel/runtime material. Do not remove
  original automatic exports, editable source settings, development logs,
  Streamlit, or existing launchers. Generic source privacy improvements
  should be compatible/opt-in if they change persistence defaults;
  consider them separately only when a concrete benefit is demonstrated.
- [Pillow advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
  refreshed: affected <=13.0.0, patched versions still None. Official
  [PyPI distribution](https://pypi.org/project/Pillow/) checked. Existing
  installed-product non-applicability evidence is not a source waiver.
  No audit dismissal or dependency floor to a nonexistent fixed release.
- Partner Center: owner-relayed inspector identified both existing
  Store entries; session expired before actual Additional license terms
  or accepted App Developer Agreement were visible. No settings or
  agreements changed. Reauthentication and read-only inspection needed.
  Native OpenBLAS/CRT recipient terms and source-material obligations
  remain conditional as described in the existing license review; no
  definitive rights clearance from the presence of licenses.
- Release plan: consider **RegressionLab 1.2.0** and **DifferentialLab
  1.1.0** for the material new functionality (proposal, not authorized
  version decisions). Remote tag listings through trusted TLS show
  latest stable source tags v1.1.4 and v1.0.1 respectively; suggested
  new tags absent in this check. Use one canonical source version and
  corresponding four-part Store version, greater than the existing
  public Store 1.1.5.0/1.0.2.0. Confirm chosen versions, changelog,
  metadata, citation and all release-facing locations; review
  fresh functional/security CI and protections before integration and
  exact tag/release. No tag or release until the source release gate
  is satisfied. Do not trigger Store builds from these source checks.
- **The existing integrated recipe is now a historical validated
  preview, not pinned to these latest upstream drafts.** Keep exact
  earlier hashes and source evidence intact. Rebase/consolidate and
  rederive the integrated Store adapters, exact notices, source pins
  and affected recipe checks once the canonical source versions and
  security-compatible inputs are settled. This avoids repeated repins,
  private freezes and MSIX construction. Only then obtain separate
  candidate freeze/packing authorization and verify actual payload,
  licenses/native closure, security, installed Windows workflows,
  WACK and Partner Center submission gates. No MSIX or Store setting
  was changed, and no other app or repository was modified.


## 2026-12-26 — coordinated release versions and refreshed recipe

- Owner approved **RegressionLab 1.2.0 / Store 1.2.0.0** and
  **DifferentialLab 1.1.0 / Store 1.1.0.0**. Both version changes,
  release notes, citation and source metadata are backed up in their
  existing remote draft PRs, not in main or published releases:
  [RL #50](https://github.com/DOKOS-TAYOS/RegressionLab/pull/50),
  `4d8138ffb8a7519056be0eadc95f6fbf907e35ab`;
  [DL #39](https://github.com/DOKOS-TAYOS/DifferentialLab/pull/39),
  `0e467332520112c97489b0790cb14ed1534713af`.
  Release date entries assume the preparation date; reconcile with the
  actual release day before tagging. No tags or GitHub releases created.
  Targeted upstream tests on Python 3.12.16: RL 40, DL 57, Ruff PASS.
- Current [integrated recipe](../preflight/RLDLInputs/INTEGRATED_RECIPE.md)
  now uses those provisional commits and matching versions. It removes
  already integrated source changes; RL 28 changed adapter paths,
  DL 20. Both canonical lock-root sets remain unchanged, RL's normal
  Streamlit/desktop entry points retain their previous scope, and only
  the Store adapter removes the web runtime entry. Retain the prior
  exact adapter and input review in Git history. The updated validator
  checks canonical and adapted versions also agree. Source and artwork
  hash checks, manifest routes and mocked freeze/authorization refusal
  PASS in both staged checkouts and fresh independent GitHub materializations.
  RL 47 / DL 21 adapted tests and 17 Store synthetic materialization/pack
  tests PASS, with one pre-existing pytest plugin deprecation warning
  per run. Ruff and staged diff checks passed. This is package-free
  Linux validation, not a new Windows 3.14 candidate test.
- Current RL [functional CI](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/51961278956)
  PASS; DL [functional CI](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51961305845)
  queued at checkpoint. Both fresh source dependency
  audits ([RL](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/51961278980),
  [DL](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51961305843))
  failed with one advisory, Pillow 13.0.0 CVE-2026-137940; no dismissal.
  Keep monitoring the official fixed release and assess source
  applicability separately. Store-specific exclusion must be verified
  on the actual frozen candidate. Review current CI and any required
  branch checks before integration, confirm final commit pins, and
  refresh affected locked input/notice/security checks when Pillow
  changes. Do not equate prior installed package evidence with a new
  candidate.
- Partner Center: owner reports Luna is completing read-only verification
  of accepted agreement and per-language listing terms. No new terms
  evidence has been delivered. Continue to hold the final native
  material/recipient terms and redistribution decision pending that
  evidence; do not infer clearance or accept anything on the owner's
  behalf. OpenBLAS/CRT review and the verified notice-staging approach
  remain unchanged.
- Next: final source CI and Pillow disposition, Partner Center terms
  and native rights decisions, integration of the source PRs and
  coordinated tags/releases following their final gate; retarget the
  Store recipe to final released commits. Only with separate permission
  freeze one private candidate per app, inspect and test the actual
  payload, stage exact notices/native provider, pack once, and validate
  installed Windows/WACK and submission. No reconstruction, build
  dispatch, merge, tags, release, upload, or Store change here. Other
  app paths untouched. This remote checkpoint replaces repetitive ZIP handoffs.

## 2026-12-26 — public-reference-only license baseline

- The public [App Developer Agreement](https://learn.microsoft.com/en-us/legal/windows/agreements/app-developer-agreement)
  identifies version 8.11, published 2026-03-17 and effective
  2026-04-17. Sections 4(c) and 4(i) and the official
  [MSIX listing guidance](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/add-additional-information)
  remain the relevant basis for reviewing FOSS licensing and publisher
  terms. Do not copy private account or portal evidence into this
  public checkpoint.
- Reconcile with the already-public [release status](RELEASE_STATUS.md):
  r67/r83/r86 record the historical review of the product terms, and
  r94/r95 record subsequent localized listing updates. The previous
  scope is useful as a baseline for review. Avoid redoing the broad
  historical audit, replacing the existing terms with the working draft,
  or altering the currently distributed packages solely to recover
  listing evidence. New candidate review still needs comparison against
  the final payload, current applicable terms and any required source
  materials. Historical review does not establish current exact fields
  or comprehensive redistribution clearance.
- The current exact candidate desktop wheel locks contain no Certifi,
  requests or Streamlit. Review any change to the previous RL Certifi
  source reference against actual final frozen contents; preserve access
  to source materials for earlier distributed releases. No new code or
  dependency changes.
- [Store workflow validation](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/51961739652)
  passed. The source security audit remains active; public
  [Pillow distribution](https://pypi.org/project/pillow/) still shows
  13.0.0. The native material/rights review and later actual freeze,
  stage, installed acceptance and publication gates remain separate.
  No construction, dispatch, tag, release, upload or merge.

## 2026-12-26 — native gates tightened without rebuilding

- OpenBLAS: exact ILP64 and LP64 DLLs from the verified published
  reference/consumer wheels again match byte-for-byte. The
  [new public toolchain evidence](../preflight/RLDLInputs/openblas-source-reference/toolchain-evidence-20261226.json)
  corroborates GCC/libgfortran 10.3.0 and MinGW/winpthreads. The matching
  original-era Rtools40 UCRT PKGBUILDs use the existing MinGW source
  pin and install four distinct notices; the staged recipe now adds
  and verifies those exact texts while preserving the original
  OpenBLAS/GCC composite licenses and DLLs. No external GNU library
  DLL imports or quadmath text markers were observed; stripped static
  membership remains unproven. Retain the official wheels, and resolve
  any remaining precise source/relink obligations rather than assume
  a missing map mandates a replacement. No publication/material offer.
- Microsoft CRT: selected technical app-local provider unchanged;
  the new pack review independently rejects missing, aliased,
  duplicated or substituted CRT files using the exact reviewed
  REDIST hashes, and rejects app-local copies for the VCLibs route.
  The actual Windows loader/ABI, signatures and component-specific
  recipient terms remain checks of the future candidate, not present
  clearance. Record vendor servicing updates and only refresh the
  provider evidence when its version/bytes change.
- Pillow: official advisory still has no patched release. Targeted
  searches of both exact current source heads and the other 18
  desktop wheels gave no ImageMath-related token hits. Not general
  source non-applicability or web coverage. Existing Store-only
  exclusions, future frozen verification and official wheel watch
  unchanged. Do not disable audits. Functional CI now passed for
  both exact source heads ([RL](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/51961278956),
  [DL](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51961305845));
  source dependency audit alerts remain.
- Focused 26 tests PASS on Python 3.12.16 with an existing pytest
  plugin deprecation warning, real MinGW reference hash checks
  PASS and both exact integrated-source validators PASS.
  See [native release decisions](../preflight/RLDLInputs/NATIVE_RELEASE_DECISIONS.md)
  for details. No installer/build, no remote tag/release, no dispatch,
  no app source or other application update. Next: qualified focused
  licensing/material and listing delta for actual candidate; official
  Pillow fixed-wheel availability, final source integration decision;
  only after separate authorization, one private freeze per app and
  actual evidence-driven review before single pack. Reuse earlier
  Windows tests; no new local execution is needed solely for this
  package-free checkpoint.


## 2026-12-26 — coordinated release and final-review gate preparation

- Fresh current PR heads unchanged: [RL #50](https://github.com/DOKOS-TAYOS/RegressionLab/pull/50)
  `4d8138ffb8a7519056be0eadc95f6fbf907e35ab`,
  [DL #39](https://github.com/DOKOS-TAYOS/DifferentialLab/pull/39)
  `0e467332520112c97489b0790cb14ed1534713af`. Both are unarchived,
  draft and mergeable against main; functional CI PASS and dependency
  audits still FAIL on Pillow. `pyproject.toml`, CITATION.cff and
  changelog agree with the approved 1.2.0 and 1.1.0 releases; source
  MIT/Python >=3.12 and RL Streamlit entry point retained. Exact remote
  tag lookup for v1.2.0/v1.1.0 returned no existing tags with successful
  transport. Source workflow definitions do not have release/tag MSIX
  construction triggers. No integration, tag, release or source edit.
- Updated `STORE_LICENSE_REVIEW_20261226.md`: CP314's exact Windows
  license also identifies Microsoft code embedded in Python binaries.
  The scoped EN/ES working terms now account for it as well as separate
  CRT DLLs. No conclusion that choosing VCLibs would settle all terms.
  Actual downstream agreement and per-language listing remain gates;
  public listing URLs not retrievable in public reader. No private
  account details stored. Winpthreads permissive terms reviewed explicitly;
  GCC exception remains conditional for eligible target code, distinct
  from any separately linked-source/relink obligations.
- Added source/wrapper identities and readable `SOURCE_REFERENCES.md`
  to the staged OpenBLAS attribution. Rechecked four source archives
  and both exact DLLs against reviewed hashes; the generated source
  reference document SHA-256 is
  `d6b6f066b3ff1325364694d6aacb124f29f2c3f2399090ba5f19507116f8188b`.
  19 pack fixture tests PASS, including refusal of missing/changed
  source references, mutable source link and mismatched wrapper gitlink.
  Both exact integrated-source validators and Ruff lint/format PASS.
  No assembly or new code build; no assertion of complete corresponding
  source, upstream linked membership or legal clearance.
- Recorded [coordinated release and final owner review gates](../preflight/RLDLInputs/INTEGRATED_RECIPE.md#coordinated-final-review-and-publication-gates).
  Give the owner a copyable, exact-candidate Codex review prompt just
  before final closure/submission, not now; let the owner personally
  inspect source and actual future Store product, with source/web/frozen
  roles clearly labeled. No new Luna task at this point. Current
  source advisory/rights/listing decision and separate private freeze
  authorization remain; do not repeatedly review unchanged reference
  inputs. No build, pack, publication, workflow dispatch or unrelated app
  change. This PR continues to be the remote handoff.

## 2026-12-26 — focused pre-build closure, awaiting fixed Pillow

- Source PR heads remain the exact RL/DL candidates in the preceding
  checkpoint; no source changes or tags here. Store validation for
  prior head `456dfef64754dc9712c12aac52d2bb4c0b43c74e`
  [passed](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/51966685491).
- Pillow upstream [fix #10641](https://github.com/python-pillow/Pillow/pull/10641)
  merged; [13.1.0 planning](https://github.com/python-pillow/Pillow/issues/10276)
  targets 2027-01-02. The official advisory still has last affected
  13.0.0 and no fixed event. A release schedule does not establish a
  fixed official artifact. Wait rather than build against the current
  red source audits.
- Added read-only `review_pillow_delta.py` and seven tests. Compared
  the actual old official wheel with the exact two recorded inventories
  (one notice and eight AMD64 native members); a same-version candidate
  is refused. Future wheel tests use synthetic fixtures, not a released
  13.1.0 artifact. The future delta report checks canonical fixed
  boundary, public PyPI hash, both dependency graphs and native/notice
  changes; no auto-update or waiver. See [recipe](../preflight/RLDLInputs/INTEGRATED_RECIPE.md#focused-pillow-update-before-freeze).
- GCC runtime exception texts corroborated against reference source
  headers and composite notice; exact winpthreads rwlock.c attribution
  added and pinned in both stage and pack gates. This improves reference
  matching without establishing linked-object identity, exception
  eligibility or final redistribution rights. Historical terms are not
  current localized listing evidence. Actual recipient terms and
  remaining applicable material obligations must be resolved.
- 26 focused tests PASS, Ruff PASS (existing pytest plugin deprecation
  warning). No app build, freeze, package, tag, dispatch or unrelated
  app update. Preparation for known inputs is complete as far as
  these focused gates go; construction is **not authorized or ready**.
  Next: official fixed wheel, focused delta/repin and current CI,
  resolve remaining material/recipient-terms gate, then obtain
  separate private freeze authorization. No repetitive review of
  unchanged inputs and no new Luna task solely for this checkpoint.

## 2026-12-26 — conditional Pillow route and recipient delivery closeout

- Owner clarified: absence of the affected implementation in the exact
  new Store candidate may justify proceeding before the fixed official
  Pillow release. This supersedes waiting solely for Pillow, not the
  need for build authorization, package-specific evidence/approval,
  fresh security review or normal source PR protections. Both full
  source dependency audit findings remain visible. No audit suppression.
- Confirmed the selected official CRT reference is in the REDIST
  directory category permitted by the current official list, conditional
  on the actual license and absence of excluded/debug material. The
  refreshed EN/ES review covers authorized downstream distributors
  and end-user agreement explicitly. Actual localized Partner Center
  terms/assent are not verified; no upload or agreement acceptance.
- The staged OpenBLAS source-reference document now links the
  corroborating GCC 10.3.0 source/signature, MinGW and Rtools compiler
  recipes/patches as well as exact OpenBLAS and wrapper source identities.
  Exact rwlock.c attribution is indexed against its source blob.
  Reference links do not establish original linked-object identity,
  an offer of complete corresponding source, or legal clearance.
- See the [closeout checklist](../preflight/RLDLInputs/STORE_LICENSE_REVIEW_20261226.md#practical-closeout-checklist-before-candidate-and-before-submission)
  and [conditional release path](../preflight/RLDLInputs/INTEGRATED_RECIPE.md#conditional-release-without-waiting-for-pillow).
  No package, source release, tag, dispatch or other app change.
- 30 focused synthetic pack/Pillow delta/frozen-exclusion tests PASS,
  using the existing exact locked pefile wheel via PYTHONPATH (no
  install). Ruff PASS; existing pytest plugin deprecation warning.
  The tests exercise fixtures, not a future actual Windows payload.

## 2026-12-26 — actual source rules and native route closeout

- Exact draft heads, main bases and functional required checks retained.
  Direct GitHub logs confirm sole finding Pillow 13.0.0 CVE-2026-137940
  in all three audited environments; no official fixed version.
  Both active default-branch rulesets require only `required-pr-ci`,
  which PASSed; the separate audit is red but not a listed required
  check. No bypass or rules change; privileged classic protection
  query denied, branch metadata reports no classic required checks.
- Updated the explicit proposed owner decision for full-source
  residual risk if no fixed release exists when ready. Source custom
  extensibility and full installed dependency mean the Store-only
  absence assessment cannot be transferred to it. Keep alerts active.
- Reread the two exact OpenBLAS wrapper workflows and scripts;
  corroborated GCC configuration and libquadmath map checking.
  Preserve exact wheel DLLs, notices and references; original LP64
  linked-object provenance still bounded, no new affirmative evidence
  of other non-exception material. Final qualified rights assessment
  on actual selected payload, not a reconstruction, remains required.
- Current Microsoft packaging docs distinguish the specific
  `win32App`/mediumIL model from Desktop Bridge/Centennial, reinforcing
  the conditional app-local official REDIST selection. Not a vendor
  guarantee or legal waiver; actual loader/ABI/terms remain gates.
- See [source audit and redistribution closeout](../preflight/RLDLInputs/SOURCE_AUDIT_AND_REDISTRIBUTION_CLOSEOUT.md).
  Store prior head `d6f6cd78dc2521b348006f6fa1ca202b778d04ba`
  workflow validation [PASS](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/52005214855).
  No source modifications, build, merge, tag, publication or change to
  other apps. Next: owner decision, focused Partner Center terms
  evidence when available, and separately approved exact integration/
  private candidate. Do not keep auditing unchanged reference inputs.

## 2026-12-26 — canonical source integration and exact Store repin

- Owner explicitly authorized integration of the original repositories and
  Store preparation updates, **not construction or publication**.
  Both source PRs were squash-merged through the normal protected path,
  with the required functional CI passing and no rules bypass or audit
  suppression. The resulting main trees are exactly identical to the
  reviewed PR trees:
  - [RegressionLab #50](https://github.com/DOKOS-TAYOS/RegressionLab/pull/50):
    reviewed head `4d8138ffb8a7519056be0eadc95f6fbf907e35ab`;
    main `781b6f4a5183e9f1d7032b9d3ece26830fef9d71`;
    tree `6717b568bdf982221a871ed835c8827bd6eea2c0`.
  - [DifferentialLab #39](https://github.com/DOKOS-TAYOS/DifferentialLab/pull/39):
    reviewed head `0e467332520112c97489b0790cb14ed1534713af`;
    main `f75c04a6196cb587ba916f584a365a4b1bea9c96`;
    tree `9b80b75e53237548fcc1fd7cd58edb0344d2daeb`.
- Post-merge source CI started automatically: [RL run 52009474858](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/52009474858)
  in progress and [DL run 52009460431](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/52009460431)
  queued at inspection. Recheck both before proceeding, including the
  distinct full-source Pillow audit disposition before a release.
- Store draft PR #193 now references the merged canonical commits,
  recorded reviewed heads/trees and the unchanged exact Store adapters:
  RL SHA-256 `43210a56571809d2b808b52ac1fa42132a881749f93402544f35837f511ceaa3`;
  DL SHA-256 `8d345a1c8ceebb47a12df0afd5cabb4e0e57f9e09c144bd4beeeeed8943f032d`.
  Fresh full GitHub materialization and both integrated recipe validators
  PASS on those exact source trees; 4 materializer fixture tests PASS
  (existing pytest plugin warning). No freezer invoked.
  Prior Store workflow validation [PASS](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/52005705196)
  on head `e18686e4a4df2b12bcf44e2818971942626bbfc4`.
- Owner reports Partner Center still failing for both Additional license
  terms fields. Do not retry unchanged portal checks repeatedly; actual
  recipient agreement evidence remains pending before submission.
- No source tag or GitHub release, Store merge, dispatch, PyInstaller,
  MakeAppx, package or distribution. Keep Store draft status and explicit
  authorization refusal. Next: verify current CI, seek separate explicit
  authorization for one private freeze per app (prefer fixed official
  Pillow if available; otherwise require exact candidate non-applicability
  before proceeding). Decide actual native/recipient rights on candidate
  evidence; no blanket clearance. Then one pack per app only after stage
  review, Windows signed test/WACK/personal review, source risk decision,
  final release tags and submission approval. No other projects changed.

## 2026-12-26 — first private freeze attempts consumed; notice-only recovery

- Owner-authorized private attempts at the exact integrated recipe
  `349c3863c3a9645b023c814464ad8abcf877118e` were performed by Luna.
  Source/recipe validation, locked CP314.11 runtime and wheels, pip check
  and all three CI runs passed. **Both attempts failed (one each); no
  further freeze authorized.** No MSIX, signature, install or publication.
  RL failed before producing an EXE: local project metadata missing.
  DL PyInstaller produced an onedir but post-freeze copy_notices failed
  because the runtime preview environment variables were unset.
- Luna preserved private original DL partial: EXE SHA-256
  `ed3941f3b3544a199d72445ebd291f206b5ec7b8bca044588d7360a588ee335a`,
  inventory fingerprint
  `8a70ae52dc90f31a39e1caf66239cb7cf4e65f45c2e1975239fb78c028aa0e3b`,
  1045 files, 194 x64 PE DLL/PYD. No functional tests; CArchive/PYZ did
  not show affected Pillow or SQLite modules, but the general gate stopped
  at Matplotlib goog.npz. No final non-applicability decision.
  Both OpenBLAS hashes matched; official reference REDIST independently
  reported valid, not staged. Do not modify the partial.
- Wheel notice preview discrepancy **explained byte-for-byte**: the prior
  reviewed LF index SHA-256 `a30290af8b615f77028272308bd56e0fa07d86cdd7308631e3c72babc970f5f3`
  converts to the exact reported Windows CRLF hash
  `bdf629bda3b3a0539faac1b5f53cded35a5052c9e1411bfdd052d9fc5672c7c3`.
  Generator now writes explicit UTF-8 bytes with LF; regenerated from
  existing exact locked wheelhouse: original SHA and all 19/14/9 wheel
  notice counts reproduced. No notice or wheel bytes changed.
- Exclusion reader admits only the three exact Matplotlib sample NPZs
  at their full paths, hash and member roster from the locked CP314
  wheel (SHA-256 ecea603dd2fbf8242fd31a305a8b12a4ece2de28096870c65fdd0d1e35b8d9a6).
  CRC/name-only inspection, no array loading/pickle; unknown or changed
  archives fail closed.
- New private_candidate_preflight.py dry-runs the actual builder notice
  function with verified preview variables, validates installed exact
  distribution roster and non-editable local project metadata before
  freeze, and verifies/supplements exact notice paths. Its guarded future
  launcher requires explicit authorization and exclusive attempt record;
  no invocation here. Recovery mode verifies the exact DL partial and
  copies to a new location, adding only notices, checking original bytes
  and re-running the passive exclusion gate on the copy. No new freeze
  if that succeeds. Native stage, rights and functional review remain.
- 20 focused fixture tests PASS, Ruff PASS (existing plugin warning);
  no real Windows recovery or freeze. The next local task is recovery
  and package-free preparation only; **request a new explicit RL attempt
  after dry-run PASS**. If DL recovery fails for a material reason, stop
  rather than silently rebuilding. No changes to original source pins.

## 2026-12-26 — RL retry authorized conditionally; independent native delta gate

- Owner authorizes **one additional RL freeze attempt only**, conditioned
  on the complete dry-run, exact metadata/notice previews, current
  required CI and security input checks. No additional DL freeze
  authorized. Both prior attempts remain recorded, and the previous
  DL partial remains immutable. No pack, sign, publish, native stage
  execution or application rebuild here.
- The already-running Luna recovery/dry-run uses the reviewed Store
  commit `0d69fcf073fbcd5336fff894f781275da0476e0f`, CI
  [PASS](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/52016659361).
  Retain this exact preparation/freezer input; the new commit changes
  only subsequent stage/pack review and documentation. No source/lock,
  adapter, preflight or freezer changes requiring repeat validation.
  Before authorized RL retry, run the guard with --freeze-once and a new
  private attempt record, after PASS, explicit owner authorization and
  refreshed advisory/CI check. No automatic third attempt. Keep the
  pending DL recovery independent.
- Fresh canonical Pillow advisory/PyPI check still showed no corrected
  official release, 13.0.0 affected. Check again immediately before
  retry; if fixed official wheel is available, stop to repin and review.
- Used exact hash-locked Windows CP314 NumPy and pandas wheel members to
  exercise the existing guarded CRT import rewrite entirely in memory.
  All three preimages matched the reference; each postimage has the same
  length with 37 changed bytes confined to the original alias name
  string, no residual alias literals, unchanged import symbols and
  x64 machine. Recorded exact pre/postimage digests, byte count and
  offset in crt-consumer-postimage-reference.json. No binary written.
- The independent app-local pack review checks every expected edited
  consumer against the derived exact postimage and original preimage;
  disallows arbitrary other payload changes, constrains provider and
  reviewed system-copy changes, requires the binary modification
  notice, and permits only notice/manifest/asset additions under the
  defined rules. This strengthens the gate beyond displaying a delta
  for manual review; actual stage still requires separate authorization,
  fresh exclusion/native/functional/rights evidence and approved hash.
  45 focused synthetic tests PASS; Ruff PASS; existing pytest plugin
  warning. Actual Windows native stage, ABI/loader and legal checks
  remain outstanding. No published binary or source release.

## 2026-12-26 — DL recovered without freeze; RL preflight verified

- Owner relayed Windows Luna outcome at exact Store recipe
  `0d69fcf073fbcd5336fff894f781275da0476e0f` and unchanged canonical source
  pins. Recovery and RL preflight PASS. No additional freeze, MSIX, signing
  or native stage. First-attempt original hashes remain historical evidence.
- Canonical wheel notice preview reproduced 19 RL / 14 DL / 9 tool wheels
  and LF SHA-256 `a30290af8b615f77028272308bd56e0fa07d86cdd7308631e3c72babc970f5f3`.
  RL installed exact adapted local project non-editably, metadata
  regressionlab 1.2.0, pip check PASS, actual private_candidate_preflight
  dry-run notice fingerprint
  `8d81af5bf796251cc7456dddd17b439c089b7d9a27c4530e84182807bbf0f346`.
  Owner already authorized one additional RL-only freeze if controls pass;
  owner reports starting that separate task now. Do not start another
  task or infer its result. No DL retry.
- DL recovery copied original 1045 files unchanged and added exactly 139
  files under licenses/. Original partial fingerprint
  `8a70ae52dc90f31a39e1caf66239cb7cf4e65f45c2e1975239fb78c028aa0e3b`
  retained. New **raw-equivalent recovered baseline** fingerprint
  `0bb118062681787f5b5506912370019eef9f5c019a10133b04b9bc1fb6645e44`;
  executable SHA-256 unchanged
  `ed3941f3b3544a199d72445ebd291f206b5ec7b8bca044588d7360a588ee335a`.
  Exclusion verifier PASS/NOT_FOUND for named affected Pillow and SQLite
  material in exact recovered copy, including all three reviewed Matplotlib
  NPZs (no loading arrays). This supports scoped non-applicability
  assessment, not yet a statement about final stage/MSIX or full source.
- Private isolated DL GUI startup and Riccati/menu/Exit PASS in limited
  scope; no update check and separate settings. Result pixels cropped
  and black, numerical values and graph INDETERMINATE. Recovered fingerprint
  unchanged after test. Native provider/rights, representative numerical
  and visual checks and final inspection are still required.
- Later stage (separate authorization): use the recovered DL fingerprint
  as raw baseline, not the original partial; retain both independently.
  The new independent CRT stage delta gate belongs to Store
  `7adcb1b38e1551066579f6c1eeeb5324bf9b823d`,
  workflow validation [PASS](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/52017120840).
  Source and recipe inputs unchanged. After the new RL result, review
  both exact candidates together, then request the next authorized
  staging operation. Do not rebuild either to collect missing evidence.

## 2026-12-26 — unified stage and final pack exclusion gate

- While the already authorized RL-only retry is running on the owner's
  Windows PC, prepared a read-only `private_stage_preflight.py` and
  separately gated stage-only wrapper. It reuses the same integrated
  sources, notice inputs, exact raw/entry fingerprints, recorded
  OpenBLAS binaries, official REDIST and independent native delta gate.
  The wrapper does not invoke a freezer, MakeAppx, application or signing.
  The optional stage operation uses two new directories and the existing
  native-stage authorization; it is **not authorized or executed yet**.
- The private pack gate now repeats the actual Pillow/SQLite exclusion
  scan on the exact reviewed final stage before creating output or
  calling the SDK. Any match or indeterminate scan blocks pack.
  A subsequent archive-byte comparison binds final staged payload to the
  unsigned MSIX. 49 focused synthetic tests PASS; Ruff PASS; existing
  pytest plugin deprecation warning. Windows staging/packing not tested.
- Wait for actual RL retry report; DL remains the recovered exact
  baseline above. Assess both read-only input readiness, then ask for
  specific authorization to stage. Review actual native/functional,
  licensing and stage evidence, request separate pack authorization only
  if suitable. No publication, tags or releases. No change to canonical
  sources, locks or freeze recipes. Partner Center additional license
  terms remain pending due to service errors.

## 2026-12-26 — both frozen private candidates available; stage-only authorization

- Owner relayed Windows Luna's report of the second and **last** RL
  freeze, exact Store freeze recipe `0d69fcf073fbcd5336fff894f781275da0476e0f`,
  source `781b6f4a5183e9f1d7032b9d3ece26830fef9d71`. The unique retry
  returned 0; authorization variable removed. Three prerequisite CI
  runs success; advisory/PyPI check before freeze found no official
  corrected release. No MSIX, signing, CRT modification or distribution.
  RL 2/2 freeze attempts consumed; DL 1/1 and recovered without retry.
- RL 1.2.0.0 raw candidate: **1,263 files**, fingerprint
  `b05654a972109191bbf368fa9e450b711ec3b42ce8a4397fd78ce084c61a1598`;
  entry EXE SHA-256
  `b87f1f971c6799bb39a45540d7354eb707bd49f07c47b9194034998123ba7f7b`.
  Same after smoke. Exclusions NOT_FOUND for affected Pillow modules and
  SQLite; no Streamlit/pip in reviewed frozen indexes. Exclusion report
  fingerprint `65de23b8915a5358f6d233d66674b01e9b38ac8fba6bcb2f70c7931c6e63219a`.
  188 notice-related files reported; runtime index present. CSV synthetic
  fit slope 2, intercept 3, R²=1 and RMSE=0 and PNG export PASS.
  Normal exit PASS; XLSX result INDETERMINATE because dialog was outside
  usable screen. Native/rights review still pending. The underlying
  private reports and raw remain on the owner's PC.
- Investigated the RL warning about missing hidden import
  `scipy.special._cdflib` without executing or rebuilding anything:
  inspected byte-identical locked wheels locally. SciPy 1.18.1 wheel
  SHA-256 `78a0d7c918e74a232394117160e7e3db503377572a45bcef8826e4ab8a35feba`
  contains only `scipy/special/tests/test_cdflib.py` with that name,
  not a separate `_cdflib` module or extension. PyInstaller 6.22.3 wheel
  SHA-256 `500bd58c7bf7e584a8435adccbd763a0b918d5c12b08d74ff50fd79b2915458b`
  has `PyInstaller/hooks/hook-scipy.special._ufuncs.py` (SHA-256
  `bf519867a839340f60d067d957bca6073fb12060ffde85aff4ca1a3c6c521250`)
  requesting the module for SciPy >= 1.13.0. This supports a stale hook
  warning, not a missing module from the exact selected wheel. Do not
  add a speculative hidden import or rerun freeze. Test a non-exact
  regression with finite confidence intervals (source calls
  `scipy.stats.t.ppf`), XLSX ingestion and a Hermite fit
  (`scipy.special.eval_hermite`) in a private staged copy to confirm
  relevant behavior; report any failure or visual limit.
- Stage/pack preparation checkpoint `10c2cfa8ecec99b8545a5d8aef69e6f4525cf767`,
  workflow validation [PASS](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/52018631810).
  Minor stage wrapper improvement keeps builder diagnostics on stderr
  so its final JSON can be captured directly on stdout; synthetic
  orchestration test verifies metadata-only child and final exclusion
  review. 50 focused synthetic tests and Ruff PASS (existing pytest
  plugin deprecation warning); no real stage performed by Chat.
- Owner explicitly authorized **one private staging operation per app,
  conditional on its read-only preflight passing**, with raw files intact.
  Use the exact recovered DL and RL fingerprints above. No automatic
  retry, freezer, pack, signing, installation, upload or publication.
  Preserve initial/final copies and evidence. This authorization is
  exhausted by the one stage invocation for each app; if failure, stop
  that route and report. Post-stage smoke tests on a separate private
  copy are permitted to assess candidate behavior; do not mutate the
  reviewed stage. Need exact stage hash, native loader/signature checks,
  notices and applicable rights, numeric/visual tests and closure of
  uncertainty before packing or distributing. Partner Center actual
  additional license terms remain pending; do not repeat failing UI.

## 2026-12-26 — candidate surveillance enrollment and release preparation

- Source PR #50 and #39 confirmed merged and post-integration push CI
  runs 52009474858 / 52009460431 still PASS. Store #193 remains draft.
  No new source or freezer modifications; stage-only authorization in
  the preceding entry remains the only outstanding execution authority.
- Actual scheduled Store monitor run
  [51942758214](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/51942758214)
  completed offline tests and OSV 105 unique pairs, 14 registered CPEs;
  NVD not scheduled. Exit 1 intentionally reflects the known Pillow
  13.0.0 and historical build-only pip 25.0.1 version matches. No
  compatible fixed Pillow wheel reported; fresh upstream
  [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
  still lists no patched release. [PyPI](https://pypi.org/project/pillow/)
  still shows 13.0.0 distribution files. Notification delivery and first
  scheduled native lookup not proven. Do not mark the alert as cleared
  or rerun an equivalent scan only to obtain a green check.
- Added two private input-reference snapshots to central inventory
  (RL 1.2.0.0 / DL 1.1.0.0), with exact immutable source lock/SBOM/
  owner-relayed stage checkpoint refs and SHA-256. RL 19 runtime + 9
  tools, DL 14 runtime + 9 tools; packaging shared, 27 / 22 unique
  packages. pip 26.3.1 classified build-only; no Streamlit; SQLite
  excluded on raw evidence and pending final recheck. 9 CP314 SBOM
  CPE references per app, not actual installed/final-stage proof,
  deduplicated globally: 11 snapshots / 6 apps, 109 unique PyPI pairs,
  14 unique CPEs. Four new version pairs (pip, python-dotenv, PyYAML,
  wheel) already present with no matches in the dated exact
  `preflight/RLDLInputs/osv-wheel-version-matches.json` review.
  Preserve all nine historical/other-project records and watches
  unchanged. The new snapshots remain in draft PR until integrated;
  the scheduled main monitor still uses its current inventory.
  Added exact lock/SBOM-binding regression test; 9 offline tests PASS.
  Marked the original CP314 SBOM byte-addressed (-text) to prevent
  line-ending conversion; its exact CRLF bytes/hash remain unchanged.
- Prepared [release closeout](RL_DL_RELEASE_CLOSEOUT.md) — proposed
  source tags and exact pins, English GitHub notes, English/Spanish
  Store update text, evidence gates and responsible party. No release
  objects/tags, no portal or publication action. The actual
  Additional license terms remain pending and should only be
  re-checked when service recovers. No change or new command for
  Luna until the stage report is received.

## 2026-12-27 — both native stages retained; targeted acceptance still pending

Owner-relayed Windows report: exact stage wrapper `fc420bb7a4ba667d28e991bd0e80c03ec61b5e78`,
conventional CPython 3.14.11 x64, both read-only preflights PASS and one
private stage invocation per app PASS; both staging authorizations consumed.
No freeze retry, MSIX, signing, installation or publishing. The later
surveillance/document-only commit `42a357c5654db329b06978c50d7cd84f6f55c2e6`
passed workflow validation [52021043685](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/52021043685)
and security offline validation [52021043687](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/52021043687).

| Evidence (SHA-256) | RL | DL |
|---|---|---|
| Raw count / fingerprint | 1263 / `b05654a972109191bbf368fa9e450b711ec3b42ce8a4397fd78ce084c61a1598` | 1184 / `0bb118062681787f5b5506912370019eef9f5c019a10133b04b9bc1fb6645e44` |
| Preflight report | `364f157624e5818739472943138db91c5a3b97ff88845038ad99a295b99a766d` | `8a17d6ebad064aa231bd18931c8b5dff71a2fa7dc10a8dacf43d42094499a77e` |
| Initial count / fingerprint | 1276 / `561f3e9451449ebd446acae955fff4a1cf9f4d3e6be3807a085060a6d8420ebe` | 1197 / `93bc7622a7bd1291262cdc51d8e2d4afbc48984a004b70e8cf56f30d4020ff4d` |
| Final count / fingerprint | 1232 / `65d6b99ec8ca05e6ab2a7e77cf9dd727fd89ccaddd1d5287a2695351cc581e82` | 1154 / `950160e328b465424bff77ab6312ff98cf73d1ef90748abad5d2ac3fa096eb99` |
| Entry (unchanged) | `b87f1f971c6799bb39a45540d7354eb707bd49f07c47b9194034998123ba7f7b` | `ed3941f3b3544a199d72445ebd291f206b5ec7b8bca044588d7360a588ee335a` |
| Stage review JSON | `e0b9f84ff6ba4b24007a0ac6b05a554d88e37d2a09c9c23dfb724d80052499b0` | `2e65344e34361fea7d252a1e08550c0ae05ce9aae0c47ef985e992ac96cf3acb` |

Both initial/final inventories were independently recounted with matching
fingerprints; raw verified by wrapper during operation, but physical
raw location not independently reconciled afterward. Do not equate any
other source output with the raw; recover exact paths from the prior
private task records and compare ledger (including recovered DL), not
a basename. Stage gates report notice preservation (86 RL / 61 DL
required preflight notice entries), exact OpenBLAS/MinGW/winpthreads
references, allowed native delta and final Pillow/SQLite NOT_FOUND within
the verifier's scope. Both stages contain the three selected official
Microsoft files (`msvcp140.dll`, `vcruntime140.dll`, `vcruntime140_1.dll`)
with correct hashes and Authenticode Valid. This closes the selected
technical provider/notice identity check, not overall loader, legal or
minimum-OS clearance. Keep actual material and policy evidence separate;
OpenBLAS exact reference/exception basis strengthened but any material
source/relink obligation must be evaluated before distribution, and
actual Partner Center additional terms/assent remain unverified.

- RL staged copy starts and opens synthetic XLSX; exact linear fit slope
  2/intercept 3, finite intervals. Non-exact fit and Hermite not tested.
  Normal exit request left a process running (FAIL/needs reproduction).
  On reviewed source, Exit prompts confirmation then calls
  `_close_application` (`menu.destroy(); sys.exit()`). Prior raw smoke
  closed normally, so distinguish actual confirmed lingering process
  from incomplete modal interaction; not grounds to rebuild until
  demonstrated. Do not force-terminate unrelated processes.
- DL staged copy starts, but clipped/offscreen UI prevented interaction,
  numeric and graphic validation. No calculation failure observed.
  Last check found no process. No DLL loaded-path observations for either.
  A short owner-assisted manual check on separate private smoke copies
  is preferable to repeated unreliable GUI automation.
- New read-only `review_retained_stage_materials.py` binds saved report
  SHA, exact physical raw/final hashes/ledgers and entry, uses reviewed
  wheel SHA-256s and native member hashes, original wheel preimages of
  edited consumers, currently selected CP314 installed-runtime byte
  matches and selected official REDIST. Records relative native paths,
  PE machine/file version, attribution categories and unmatched rows;
  not a complete SBOM, load-path/ABI or rights result. 32 focused
  synthetic tests PASS; Ruff PASS; local exact wheel index validated
  215 RL/170 DL native distinct hashes and all 3/2 consumer preimages.
  No Windows candidate actual execution by Chat. Do not rerun stage,
  freezer or pack to collect evidence. Actual raw revalidation,
  native crosswalk/review, owner-assisted smoke (including RL exit),
  legal/security review and separate pack authorization are next.
