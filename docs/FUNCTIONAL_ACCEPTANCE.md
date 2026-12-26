# Installed-package acceptance

Use an actual reviewed candidate, not an earlier build or source checkout. Evidence-only GitHub Actions on Windows Server can validate the build recipe and installed smoke; it is not acceptance of distinct local MSIX bytes or clean consumer Windows. Record candidate SHA-256, signing-copy provenance, package identity, Windows version, date, and results. Use a disposable clean Windows VM for temporarily signed test copies or an authorized Store-signed distribution; never weaken personal-device security. Use only synthetic data and do not rerun an entire upstream scientific test suite to establish a minimal installed smoke.

## Evidence reuse and test priority

Before a new test round, check the current evidence ledger and map each planned test to an actual changed input, missing material evidence, observed defect, applicable requirement or new platform. Record why a repeat is necessary. For unchanged Store-signed versions reuse prior PASS results within their original scope; do not repeat broad numerical, ordinary restart, gallery or main-menu DPI checks solely because a new handoff begins. For a metadata-only availability change, verify the live package and declarations rather than rerunning the whole application suite. Keep FAIL distinct from NOT TESTED; evaluate whether an untested case is genuinely required for release or a lower-priority enhancement. The current publisher has deprioritized enhanced accessibility, not applicable accessibility requirements or truthful declarations. Tests for new apps still need their own representative coverage.

## RegressionLab

Pinned source documentation: [usage](https://github.com/DOKOS-TAYOS/RegressionLab/blob/93febf553db4e404ce768859ee9cfb799feba17d/docs/usage.md). Save this synthetic fixture as linear.csv:
```csv
x,ux,y,uy
1,0.1,5,0.1
2,0.1,7,0.1
3,0.1,9,0.1
4,0.1,11,0.1
5,0.1,13,0.1
6,0.1,15,0.1
7,0.1,17,0.1
```
Open from Start, choose Normal Fitting, linear equation with intercept and non-loop mode; load CSV, choose x and y, verify uncertainty recognition. Require slope 2 and intercept 3 (absolute tolerance 1e-5), R² near 1, prediction at x=8 equal to 19 (absolute tolerance 1e-4). Save and open a plot; check no error dialogs or attributable ERROR/CRITICAL log records. Optional additional XLSX test using the same fixture.

## DifferentialLab

Pinned source [user guide](https://github.com/DOKOS-TAYOS/DifferentialLab/blob/7fdbe76883232a09e786b662d0f2e3d077c0b125/docs/user-guide.md). Choose predefined Exponential Growth / Decay ODE, k=-1, f(0)=1, domain [0,2], 101 samples, RK45 if selectable, no event. If configurable use rtol 1e-6 and atol 1e-9; otherwise record actual defaults. Solution is exp(-x), endpoint 0.1353352832366127. Export CSV and JSON, save a static plot; check log and errors. Validate the actual x and solution columns (not derivatives), finite values, increasing domain, endpoints, sample count and maximum absolute error <= 0.002. If documented configuration requires a different sample count, record it; do not silently relax error tolerance. The complementary oscillator oracle checks cos(x) on [0,20] at 1000 samples. The current automated CI uses the default Riccati equation f'=1+0.5f-0.1f², f(0)=0 on [0,5], 1000 samples; compare exported f0 (solution) and f1 (highest derivative appended by the pipeline) with the independent closed form and its derivative in installed_workflow.py, maximum absolute error <= 0.002 for each. Retain exact synthetic CSV bytes and hash even if the oracle rejects the output. Record which test ran and actual results.

## Tensor Network Editor (r119 planned installed acceptance, not yet executed)

Use only the actual reviewed x64 Store candidate from [current private handoff](TNE_PRIVATE_BUILD.md) after separate approval of the release/test route; no optional backend installations, public artifact or personal research data. The [pinned upstream user guide](https://github.com/DOKOS-TAYOS/Tensor-Network-Editor/blob/bf42778b909861884142192a69e7a278b016a773/docs/user-guide.md) defines normal, manual, benchmark and periodic modes and partial remaining operands. The [previous source smoke](../preflight/TensorNetworkEditor/smoke_source.py) exercised headless MPS roundtrip, five code targets, planner and CSV; it is not installed GUI acceptance. The production freeze's separate native startup evidence likewise does not establish that the exact private MSIX works.

### Core scientific oracle: three-matrix chain (synthetic)

Create three named tensors in normal mode using editor controls: A(i,j) shape (2,3), B(j,k) shape (3,5), C(k,l) shape (5,7). Connect only the j and k bonds (dimensions 3 and 5); free indices i=2 and l=7. Set all tensor initializers to ones and dtype float32 for benchmark memory. Save a new JSON, reopen and check tensor/edge names, dimensions, free indices, initializers, and connectivity; preserve the original saved design before experimenting with schemes.

The [pinned manual contraction implementation](https://github.com/DOKOS-TAYOS/Tensor-Network-Editor/blob/bf42778b909861884142192a69e7a278b016a773/src/tensor_network_editor/internal/analysis/_contraction_plan.py) estimates MAC as the product of the union-label dimensions and FLOP as twice MAC; [manual summary](https://github.com/DOKOS-TAYOS/Tensor-Network-Editor/blob/bf42778b909861884142192a69e7a278b016a773/src/tensor_network_editor/internal/analysis/_contraction_analysis_manual.py) uses the largest produced intermediate, including the final result, times bytes per element for memory. These are analytical estimates (not measured elapsed time, memory allocation or exact physical operations).

| Named scheme | Manual steps | Total MAC | Estimated FLOP | Peak elements | Peak float32 bytes | Outcome |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| AB then C | A x B (2x5), then AB x C (2x7) | 100 | 200 | 14 | 56 | Complete |
| BC then A | B x C (3x7), then A x BC (2x7) | 147 | 294 | 21 | 84 | Complete |
| Partial AB | A x B (2x5), C remains | 30 | 60 | 10 | 40 | Incomplete, two surviving operands |

Independent calculations: AB+C = 2*3*5 + 2*5*7; BC+A = 3*5*7 + 2*3*7; partial AB = 2*3*5. Both complete paths represent a 2x7 contracted tensor (each entry 15 for all-one inputs); this is a mathematical oracle for generated code, not a requirement to execute any backend inside Store. Do not infer the automatic greedy planner is globally optimal; inspect its actual path and recalculate cost. The partial plan must not be presented as complete or included in best/worst highlighting of completed schemes. Export comparison CSV and TXT/LaTeX where available and check exact manual rows, scheme names and units. If a display differs from the implementation's definitions, capture the actual label and evidence; never silently relax the oracle. Verify that returning from benchmark does not inadvertently change the saved normal network or manual plan.

### Required installed observations

| Scenario | Evidence / expected behavior |
| --- | --- |
| Launch and renderer | Open from Store/Start, verify actual x64 package identity/version/signature and WebView2 renderer, canvas/static assets and no unexpected installer or old-engine fallback. No artificially removing a consumer prerequisite. |
| Code preview/export | From saved simple chain and partial plan, generate/export all five bundled targets (tensornetwork, quimb, tensorkrowch, einsum_numpy, einsum_torch), inspect file nonempty and syntax using a permitted existing offline parser if available. Do not execute generated optional-backend code or assert numerical-backend installation. Partial export follows documented remaining operands for applicable targets; unsupported operations must show an explicit error. Check contractor/related partial export where actually exposed; mark not available separately from failure. |
| Templates/reusable subnetworks | Create synthetic MPS template, save/reinsert a small subnetwork, verify fresh identifiers and intact edges. Reopen JSON and confirm native save/cancel and user-chosen outputs. Test a normal-mode hyperedge and warning that analysis lowers a copy without changing visual model; one periodic cell/carry case if exposed. |
| Scientific exports | Save at least one requested static figure (SVG preferred for inspection) and compare tensor names/bonds to current canvas; export only to deliberate synthetic destinations, no automatic research file writes. |
| Preferences, draft and lifecycle | Observe actual per-user redirected application data directories; close and reopen synthetic unsaved draft, clear explicitly, verify no real profile/data used. Exercise Done/Cancel, clean shutdown and released loopback port, second launch, and expected handling of multiple windows. Observe network/loaded modules (loopback only for editor, distinguish WebView2 service activity and explicit links); no default persistent diagnostic leak. |
| Consumer accessibility and servicing | Record actual OS/build, 100/150/200% DPI where feasible, keyboard/screen reader, modal dialogs, package install/update/uninstall and data retention. Missing independent WebView2, old Windows, upgrade or other unavailable scenarios remain NOT TESTED; no install of runtime or policy changes without agreement. |

**CP314 corrective rendering acceptance:** after authorization to launch the exact
reviewed frozen candidate (before any MSIX selection), use the existing isolated
synthetic user profile and loopback listener. Create a nonempty MPS via the
actual editor or its token-protected `POST /api/template` with
`{"template":"mps"}`; use its returned `spec` with
`POST /api/render` for `svg`, `png` and `pdf`. The latter returns
`ok`, `format`, `content_type` and either `text` (SVG) or `base64`
(PNG/PDF). Require success, SVG XML root, valid nonempty PNG (signature and
dimensions) and PDF header/EOF with nonempty content. Inspect visible tensor
labels/bonds on the actual editor/export; retain synthetic output hashes,
sizes and results, not the ephemeral session token. Use the existing
`X-TNE-Session-Token` only from the actual loopback application's
`tne-runtime-config` element; never use a source-side fallback, unauthenticated
or non-loopback server. This targeted smoke does not replace installed acceptance
or the separate passive application-component and ImageMath checks.

Record each as PASS/FAIL/NOT TESTED with concrete evidence, and separate WACK/local preflight from Partner Center certification and real consumer acceptance. Keep test-only signed or Store-signed artifacts separate from retained unsigned source MSIX. A suitable no-cost test route is described in the [playbook](STORE_RELEASE_PLAYBOOK.md#zero-cost-msix-signing-and-staged-test-route-r119); none has been executed or authorized here.

### Source-only observations (r139, 2026-12-18)

Private publisher Windows report from clean upstream `bf42778b909861884142192a69e7a278b016a773` (1.1.1), existing Python 3.12.10 / pywebview 6.2.1, actual source release/preflight launcher, process-local synthetic LOCALAPPDATA, WebView2. Report and synthetic evidence retained privately; report SHA-256 `fc75b582090c81c4179779989495555c0d9c6a9dc9ac54f087fecbcbafc212d0`. The report contains an earlier NOT TESTED list followed by the matrix-chain continuation, which supersedes those earlier source-only results.

| Observation | Result (source only) |
| --- | --- |
| Launch, MPS and automatic/manual plan | PASS observed; four-tensor MPS, manual partial 36 MAC/72 FLOP/peak 12, auto complete 120 MAC/240 FLOP/peak 16, float64 memory 96/128 bytes. Partial vs complete is not an equal-work benchmark. |
| AB→C | PASS observed; 100 MAC, 200 FLOP, peak 14, complete; 112 bytes float64. |
| BC→A | PASS observed; 147 MAC, 294 FLOP, peak 21, complete; 168 bytes float64. |
| Partial AB | PASS observed; 30 MAC, 60 FLOP, peak 10, incomplete; 80 bytes float64. |
| Benchmark | PASS observed two complete schemes compared, partial excluded from that comparison. Analytical cost/peak estimates, not timed or measured memory. Planned float32 memory (56/84/40 bytes) NOT TESTED: generated tensor initializers float32 but displayed estimates float64. |
| Roundtrip | PASS observed matrix-chain JSON saved and reopened with assistance, three tensors/two bonds and BC→A complete 147 MAC. JSON SHA-256 `cbd96420d6bdb07c70b59fc699f26a3787c81fc4bc8a4963c47d6b85577e235d`; benchmark collection persistence and MPS GUI reopen NOT TESTED. |
| NumPy code | PASS preview generated, including partial operands in MPS and complete chain; code not executed, other GUI target/export tests NOT TESTED. |
| Lifecycle/data | Loopback listener observed, process/port absent after normal close, empty stderr. Isolated TNE data and WebView2 data subfolder observed; OS file-dialog history may persist. Point-in-time TCP snapshot, NOT comprehensive network/privacy assessment. |

Private captures 05-matrix-benchmark.png SHA-256 `d4022e140726af28560971d2164e4947f7d760bc1490f0636ad491f1ba471f0c`; 06-expanded-code.png `c51a766c0fb4680b45e70adfff05d149d65b05de0e7b0b3521080ea686a2245a`. Both 2560×1392, unscaled PNG converted from retained original JPEG; source evidence, not installed or selected Store imagery. All installed tests above remain NOT TESTED, including exact package identity/signature on installed device, all exports, periodic/hyperedge/subnetwork checks, consumer lifecycle and full privacy/network observation. WACK/certification not established. Do not repeat completed source-only observations unless inputs change or a concrete defect requires it; installed acceptance is separate.

## Shared acceptance and evidence

- Record real exported results, paths and numerical errors; capture genuine screenshots at appropriate desktop resolution (previously observed minimum 1366x768, verify current listing requirements).
- Verify settings persist on restart and exports go to user-selected writable paths; check keyboard navigation, screen reader and DPI scaling at 100%, 150% and 200% where supported. Record the actual Windows build, monitor/scaling and untested configurations. For the current frozen editions use synthetic identifying-like paths/preferences: check per-user DPAPI-backed persistence, safe migration/failure behavior on disposable test data, no silent plaintext fallback, no default persistent diagnostic files, no automatic plot files in RegressionLab and explicit export/cancel behavior. Do not test migration on real user files. Check the privacy notice and explicit external link. DPAPI is not encryption of datasets or user-managed exports. Distinguish tested from untested accessibility and privacy.
- Inspect actual loaded runtime modules (e.g. Get-Process -Id <pid> -Module) and compare expected app-local REDIST paths and hashes and OS UCRT; record access failures. No elevation solely to gather diagnostics.
- Observe network activity during representative use, including startup, numerical work, saving and exit; distinguish explicit external-browser links. A process TCP/UDP snapshot is not exhaustive tracing. Compare actual data paths and logs with proposed privacy notice.
- Confirm uninstall behavior, and for updates check preservation of user settings and data. Record OS version and whether device is clean consumer Windows; a build host is not a clean consumer device.
- Preserve the original unsigned MSIX. A signed test copy has a different hash; bind it to its original by documented derivation and payload comparison. No sensitive logs or user datasets in public evidence.

See [current checkpoint](RELEASE_STATUS.md) for verified observed results. Both bounded installed CI smokes passed at run 48892248541 on distinct temporarily signed CI builds. The exact submitted r51 local bytes were not locally executed because Windows App Control blocked startup. For a Store-signed private test, obtain explicit private-availability authorization after certification, verify the installed Store identity/version and signing provenance, then perform these consumer checks. Keep the WACK DPI warning and optional sanity findings visible until reviewed; certification alone does not establish consumer acceptance. Record each pass, fail or not-tested item; do not equate green CI with exact-candidate acceptance.

## Source-guided DPAPI verification

For the current frozen RegressionLab and DifferentialLab patches, read `src/config/runtime_paths.py` and `src/config/protected_settings.py` at the candidate pin. The app-owned directory is `%LOCALAPPDATA%/<application>` (resolve actual MSIX redirection, including package LocalCache where applicable); the protected sibling of `.env` is `.env.dpapi`. The Windows `Settings/settings.dat` registry hive is not this file. Do not use the presence of DPAPI.dll or an unrelated encrypted OS file as proof of application preference protection.

Change a harmless reversible preference through the UI, locate the actual file, confirm the `DOKOS-SETTINGS-DPAPI\x01\n` header, decrypt with current-user DPAPI in memory, verify the embedded SHA-256 of the UTF-8 body and the expected preference, and verify absence of the corresponding legacy plaintext `.env`. Restore the preference, check persistence and real app data roots for diagnostic writes. Report only boolean results and non-sensitive evidence; never export plaintext settings or manipulate the owner's real files to induce failures. Use a disposable profile/fixture for migration and failure cases. Test source/architecture again before applying this procedure to another app.

## Settings-triggered restart regression (r60/r61)

The privately installed 1.1.4.0 and 1.0.1.0 releases exposed a packaged restart failure after saving preferences despite successful persistence and manual reopening. RegressionLab failed with ucrtbase.dll/0xc0000005; DifferentialLab failed loading python312.dll in a direct child launch. The r61 registered-activation change was subsequently tested on the Store-signed r69 versions: two successful cycles per app, with restoration. This establishes the fix in those observed scenarios, not every activation failure or Windows configuration. On an authorized installed update, save a non-sensitive preference, verify clean shutdown and a working replacement window with the new setting, inspect process identity and exit status, check for duplicate or orphaned processes, and repeat once. Check cancellation and failure/manual-reopen messaging separately; restore the initial setting. Do not modify real user settings files to induce failures. A mocked success, broker return value, or ordinary startup is not sufficient. Record results for each app separately.
