# Centralized Store build

The upstream projects remain the canonical scientific source. The Store editions are generated from exact public commits, with small reviewed per-app patches. No private repository, history, authentication token, local path, or unpublished privacy notice is needed to reconstruct the build.

## Current RL/DL preparation (draft, no construction)

For the next RegressionLab and DifferentialLab candidates use the
[CP314 integrated recipe](preflight/RLDLInputs/INTEGRATED_RECIPE.md).
It contains the exact source adapters, separate desktop scope and
private one-freeze/one-pack path. The proposed manual workflow validates
source materialization only; no runner constructs or uploads MSIX.
Construction and distribution require separate approval and actual
native rights and evidence review. This draft does not change the
published Store products or the original scientific repositories.

## Historical CP312 procedure (retained for published-release evidence only)

**Do not use the following historical workflow/commands to prepare the
CP314 candidates.** They document the prior release/tooling model,
including a historical initial build and repack. The draft manual source
workflow above supersedes that execution route for RL/DL.

## Source preparation

Run from the root with Python 3.12 and Git:

```powershell
python scripts/prepare_source.py RegressionLab
python scripts/prepare_source.py DifferentialLab
```

Each command creates a new checkout under `.work/`, fetches the pinned public commit, checks and applies the patch, verifies every adapted Git blob against the recorded expected value, and rejects unexpected changed paths. The working directory must not already exist. Use `--destination` for another fresh checkout. The patches preserve each original's MIT copyright and include the latest reviewed build/test dependency floors.

The app-specific build scripts and tests are kept unchanged from the previous successful packaging candidates. The central orchestration is shared; internal build-script deduplication can follow verified parity rather than precede it.

## CI workflow

The active workflow at `.github/workflows/store-build.yml` runs for pull requests to `main` that change `apps/**`, `scripts/**` or `licenses/runtime/**`. Workflow-only changes go through the lightweight [Workflow validation](.github/workflows/workflow-validation.yml) check, not an automatic candidate build. A package-affecting execution change must receive a directed review and, where needed, a separate authorized manual validation before integration. A manual run can select one application or both. It uses standard `windows-2025` GitHub-hosted runners, Python 3.12, read-only permissions, no persisted checkout credentials, and runs the app jobs one at a time. Source lint, formatting, full tests and applicable type checks gate a clean build. After a successful build, it records the resolved production Python dependencies, a CycloneDX SBOM, the complete frozen-file and unsigned MSIX inventories with hashes, native/runtime/license findings, bounded startup and output checks, and runner capabilities. The CPython license and Tcl/Tk license terms are copied from the packaging Python installation when available. If individual Tcl/Tk notices are missing, use the [verbatim official dependency notices](licenses/runtime/cpython-tcltk-8.6.15.2/README.md) only for the matching CPython 3.12.10 and Tcl/Tk 8.6.15 runtime. Set `STORE_TCLTK_LICENSE_DIR` to the absolute path of that directory for equivalent local builds. The official Windows CPython 3.12.10 build also requires the additional [OpenSSL, Expat and zlib notices](licenses/runtime/cpython-3.12.10/README.md). Set `STORE_CPYTHON_NOTICE_DIR` to the absolute path of that directory for equivalent local builds. Review the notices before changing Python versions. All copied notices are verified byte-for-byte inside the MSIX. A disposable runner may sign a temporary test copy with a temporary certificate, install/launch/uninstall it and run WACK when available; the original candidate remains unsigned. The temporary certificate and test copy are removed even when a check fails. JSON evidence is retained for seven days; a screenshot is included only when an interactive desktop and responsive application window are available. Normal CI and evidence-only dispatches do not upload MSIX binaries. They retain the actual license texts and a license-review fingerprint alongside the release evidence. An explicitly approved manual dispatch can retain a validated unsigned candidate as described below. It records the candidate SHA-256 digest in the run log.

GitHub Actions' public runner compute is free for eligible standard hosted runners. Artifact storage and other billable resources are separate; keep future diagnostic artifacts short-lived and only upload reviewed redistributable contents. Do not add a private-source token to this public workflow.

## Win32 app-local runtime

The two current recipes use the explicit `win32App` / `mediumIL` manifest and original x64 Microsoft REDIST binaries from the stable Visual Studio installation. The same normalization runs in pull requests and manual builds. It rejects older or incompatible runtime files, invalid signing identities, signed consumer modifications and unresolved loader aliases; it records original and modified PE hashes and keeps historical wheel RECORD metadata. Upstream license notices and `licenses/THIRD_PARTY_BINARY_MODIFICATIONS.txt` must be included in the MSIX. The fingerprint additionally binds the actual manifest, the runtime/signature inventory, modifications and packaging scripts. A changed recipe or runtime requires a new review. WACK must report no mandatory failures before delivery; warnings and optional results still require review.

For Windows.Desktop build 19041 and later the normalization also excludes the known redundant UCRT and API-set DLL copies. It checks every normal and delay import of the excluded names against the operating-system loader on the build host before removal. Unknown filenames, nested copies, wheel-loader references or unresolved symbols block packaging. See [Universal CRT deployment](https://learn.microsoft.com/en-us/cpp/windows/universal-crt-deployment) and [Windows API sets](https://learn.microsoft.com/en-us/windows/win32/apiindex/windows-apisets). The package relies on the OS-serviced UCRT; this is not proof of compatibility on every supported Windows build.

The installed test attempts a synthetic linear fit (expected slope 2, intercept 3) or the built-in Riccati equation (1000 CSV samples over [0,5], with the solution and derivative independently checked against the analytic solution). It records actual window transitions, result evidence and module locations, with process-specific TCP/UDP snapshots. A numerical mismatch fails the test; inaccessible GUI automation is reported as not verified and still requires manual acceptance. Snapshots do not establish absence of network activity. No app payload or source changes are introduced for these tests.

This is a technical packaging recipe, not a grant of redistribution rights. Before approving a fingerprint, the developer must establish their Visual Studio redistribution entitlement, confirm applicable Store requirements for this activation model, review third-party modifications and any source availability obligations, and satisfy the functional and privacy gates. Do not treat successful installation or the Win32 manifest as certification or a proven exemption from the Desktop Bridge framework guidance. See [RELEASE_LICENSE_CHECKLIST.md](RELEASE_LICENSE_CHECKLIST.md).

## Private build and evidence reuse (preferred delivery route)

Use the reviewed workflow at the exact candidate commit as the executable reference. A private Windows build avoids publishing unsigned MSIX files in public GitHub artifacts. The r65b launcher and reference inventories are preserved in the private r77 evidence archive indexed in [RELEASE_STATUS.md](docs/RELEASE_STATUS.md). It is a historical, version-specific kit, not a generic launcher for new apps. For a changed release, regenerate constraints and scope from the relevant reviewed build and validate the changes; never blindly reuse the old approval.

1. Preflight x64 CPython, Git, stable Visual Studio REDIST and Windows SDK MakeAppx; verify applicable compiler/runtime licenses and the original REDIST file signatures and SHA-256. For the r65b baseline use CPython 3.12.10 and PyInstaller 6.22.3. Use a fresh destination and separate source-test/build virtual environments. Do not silently install or upgrade tools on a failing preflight.
2. Fetch the exact hub commit; run `scripts/prepare_source.py` for each selected app, verify source pins and patched Git blobs, and compare the raw packaging-input hashes to the approved review scope. On Windows, a hash mismatch can be a checkout line-ending difference. In r65 the CI copy of `scripts/test_msix_install.ps1` was CRLF, although the committed blob was LF. r65b set `core.autocrlf=false` in its fresh local checkout and wrote `scripts/test_msix_install.ps1 text eol=crlf` to `.git/info/attributes` before checkout. Confirm the expected raw bytes and unchanged committed blob; do not change global Git settings, skip verification or normalize arbitrary files to pass a hash gate.
3. Install reviewed runtime dependencies in a clean build environment, capture the production dependency baseline, then install pinned build tooling and verify the production scope again. Set the applicable CPython/Tcl/Tk notice paths. Follow the workflow's build, VCLibs assessment, runtime normalization and evidence inventory steps; compare full file paths, hashes, native/notice inventory and review scope. Reconcile differences instead of calling matching inputs byte-identical builds.
4. Keep the exact unsigned MSIX, its SHA-256 and a private evidence-only archive with resolved dependencies, manifests, inventory, SBOM, notices, runtime/signature reports, status and provenance. Do not upload unpublished binaries. On a failure preserve the original error/evidence and retry only the failed stage or app in a fresh destination. If the existing exact reviewed candidate remains suitable, reuse it rather than build again.

## Retrieve a reviewed Store candidate (legacy public-artifact route)

This mechanism is not the normal private-delivery route. The existence of the workflow or a matching fingerprint is not authorization. Do not use it unless the maintainer specifically approves public artifact retention for the exact reviewed candidate and all applicable distribution obligations are satisfied.

1. Download the evidence artifact from a successful run. Review `license-texts.zip`, `license-review.json`, the SBOM, native inventory, installation results and WACK report against [RELEASE_LICENSE_CHECKLIST.md](RELEASE_LICENSE_CHECKLIST.md). Resolve any source availability, attribution, native redistribution and other applicable obligations before proceeding. The fingerprint is an input consistency check, not an automated legal determination.
2. On `main`, manually run the Store candidate workflow for one application and enter the reviewed `fingerprint` from `license-review.json` in `approved_license_fingerprint`. This authorizes retaining the unsigned MSIX in a short-lived GitHub Actions artifact, which is not private in this public repository.
3. The workflow rebuilds, validates and installs a temporary signed copy as before. If the source recipe, dependency versions, native file hashes or license files differ from the approved fingerprint, no MSIX is uploaded. Review the new evidence before attempting delivery again. The unsigned candidate artifact is retained for one day.
4. Download the candidate, compare its SHA-256 with the accompanying release evidence and review its WACK report. Submit the unchanged unsigned MSIX through Partner Center after the remaining listing, privacy, rating and functional gates are satisfied. Microsoft handles Store signing. Do not install the unsigned package by disabling security protections.

A normal build may resolve newer dependency versions; pinned source reconstruction alone is not a guarantee of byte-identical MSIX builds.

## Release gates and current state

Use [RELEASE_STATUS.md](docs/RELEASE_STATUS.md) for the actual per-version status, validated commit, evidence ledger and remaining decisions. PR #6 was integrated on 2026-12-13. This does not authorize distribution. Review changed source/build inputs, resolved licenses, actual consumer acceptance and current Store requirements for each new release; do not rerun equivalent Windows CI or installed tests merely for a documentation change. Do not weaken host security to install unsigned candidates. Use the existing certified packages for a metadata-only availability change if Partner Center permits; preserve existing identities and the separate public-release approval gate.

Public source licenses are preserved under each app directory. Original license/notice files are also included by the existing build scripts.
