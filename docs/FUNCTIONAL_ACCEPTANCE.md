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
