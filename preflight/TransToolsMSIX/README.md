# TransTools reserved product identity

The publisher confirmed the distinct Microsoft Store reservation and provided its Product identity values on 2026-12-17. The identity file records only the public-style package identity metadata required for the eventual recipe, not private account/submission information, a certificate or credentials. The package version `1.0.0.0` is a proposed first Store version (independent of upstream 0.2.2); confirm the final release candidate version before submission. No production source pin, manifest, audio capability decision, package, install or submission yet. Keep the existing application matrix untouched while the upstream protected-data lifecycle, privacy/rights and actual Windows acceptance gates remain open. See [current checkpoint](../../docs/RELEASE_STATUS.md) and [technical preparation](../../docs/NEW_APPLICATIONS.md).

## R140 — prepare dependency freeze (not a production candidate yet)

TransTools #98 closed-session administration is integrated in main `45f3fbce3b1d19ae6213aaf4845a07f455f09be7`; dependency PRs #78–#80 are being revalidated sequentially. Do not select a final source pin until that sequence is settled. This preflight is intentionally independent of version floors and does not change application source, the existing application matrix, or the reserved identity. The next concrete deliverable is an exact Windows x64 CPython 3.12 production dependency lock plus a frozen private desktop payload; only then a separately inspected unsigned MSIX. No actual Windows build or dependency download is asserted by this commit.

### 1. Resolve and record runtime wheels

Use a fresh dedicated Windows x64 checkout of the final reviewed upstream commit and clean CPython 3.12 x64 environment (record exact Python, pip, OS/build and source tree); no existing developer environment changes or real profiles. Compare runtime requirements in upstream `requirements.txt` and `pyproject.toml`, record exact pin/tree and input hashes. Use its runtime requirements only, not the dev extra or the legacy bootstrap. Use canonical PyPI or explicitly reviewed approved package sources, no unreviewed alternate index, no sdists or local builds without a specific separate review. Do not treat successful CI's dev resolution as a production lock.

Example after the source freeze, executed from a new working directory (paths deliberately placeholders):

```powershell
# Use exact reviewed Windows x64 Python 3.12 interpreter.
python -m venv runtime
$py = Resolve-Path .\runtime\Scripts\python.exe
& $py -m pip --version
& $py -m pip --isolated download --only-binary=:all: --dest .\wheels --index-url https://pypi.org/simple -r <source>\requirements.txt
# Run only if download succeeded and wheels contains the fresh complete result.
& $py <hub>\preflight\TransToolsMSIX\record_wheelhouse.py .\wheels <source>\requirements.txt .\wheel-evidence
& $py -m pip --isolated install --no-index --find-links .\wheels --only-binary=:all: --require-hashes -r .\wheel-evidence\requirements.lock.txt
& $py -m pip check
& $py -m pip inspect --local > .\wheel-evidence\installed-inspect.json
```

All commands are individually gated on successful preceding results. Replace angle-bracket paths with real pinned paths; keep the directory and reports private where appropriate. Preserve exact wheel files and hashes, resolver log, interpreter provenance and script results. `record_wheelhouse.py` reads wheel ZIP/METADATA without extracting/installing or making network requests; records one hash pin per normalized distribution plus metadata, native-file and notice candidates. It rejects duplicate distribution, non-wheel entries and unsafe ZIP names. Four synthetic unittest cases cover recording and refusals; this is not a dependency resolver, wheel integrity/provenance signature verifier, authoritative license classifier, compatibility proof, or a later frozen-payload inventory. Confirm fresh offline hash installation, `pip check` and independent installed version list match the lock (exclude explicitly documented interpreter/tooling components). Check package origin, known vulnerabilities with approved audit method, then review license files and all native components; do not infer license from metadata alone. No production lock generated here.

### 2. Source resources and expected frozen layout

The #98 reviewed main tree `a1067d0072b17fdadbe513be42006cf2e94a5e35` contains these resource blobs. Reconfirm against final dependency/source pin; no change anticipated but do not assume.

| Resource | Git blob SHA-1 | Expected one-folder destination |
| --- | --- | --- |
| `src/data/contacts.json` | `50d8dd8936285acd1f940934adf6f46ecdf29c10` | `_internal/data/contacts.json` (strict entry layout check) |
| `src/locales/en.json` | `c7344ceb58e50a3fc28d2c7b7f24dce54ce3295a` | `_internal/locales/en.json` |
| `src/locales/es.json` | `c5702ed5427248f67001eea267d3975ac3280360` | `_internal/locales/es.json` |
| `images/TransTools_logo.png` | `62e570d9fda25bbe0c31aaa06b561d4a39c4fda2` | executable-adjacent `images/TransTools_logo.png` |
| `LICENSE` | `c9978caa138227ab874fa7549ed671f748cad1c7` | distribution notices |

The sole entry is `src/store_main.py`, not legacy `main.py`, console entry, or bootstrap workflow. Keep source roots/resources separate from mutable `%LOCALAPPDATA%/TransToolsStore`. Source uses entry-relative contacts, module-relative locales, and `ui_main_menu.py` whose `parents[2]` expects logo adjacent to the executable if PyInstaller uses its default one-folder `_internal` layout. [PyInstaller runtime behavior](https://pyinstaller.org/en/stable/runtime-information.html) supports this hypothesis; verify it with the selected exact version and actual frozen app, not by changing source path logic speculatively. Explicitly copy the logo beside the executable (not inside _internal), keep locales and contacts beneath _internal, verify hashes and launch from arbitrary current working directory. Work from fresh isolated venv/source/freeze directories. Use a reviewed separately pinned freezer/tooling lock; do not turn dev/tool dependencies into runtime. Use onedir, no onefile/self-extraction, no bundled installation/bootstrap, no app-manifest administrator elevation. Inspect final executable, hooks, native provenance and all dynamic imports before packaging.

### 3. Native and licensing review before package creation

- Audio recorder dynamically imports `sounddevice` via `import_module`; verify hook/hidden import plus actual wheel-provided PortAudio native runtime and its license. Test real synthetic microphone permission/recording and cancellation/close, not just import. `soundfile` is imported in recording dialog and must locate its libsndfile payload (review codec/native license obligations, not just Python module BSD); librosa lazily resolves numerical extensions, ensure numba/llvmlite, scipy and associated native files, lazy imports/data, and actual pitch analysis. No untested `--collect-all` across the whole environment or indiscriminate copy of DLLs.
- Inspect actual NumPy/Scipy BLAS, OpenMP and compiler runtime, pandas, matplotlib fonts and Tk backend, Tcl/Tk, Pillow native codecs, Python, cryptography/OpenSSL and reportlab fonts/codecs, openpyxl/XlsxWriter and transitives. Retain all exact notices; only consider exclusion after actual functional and licensing review, not speculation. Capture signed/source reference and servicing of Microsoft CRT, actual native dependencies and all frozen DLL/PYD/EXE hashes separately from wheel metadata; no blanket reuse of TNE license conclusion. Review LGPL or other source obligations where the actual payload requires them. Do not ship source/debug/dev tools or data inadvertently.
- Validate `src/store_main.py` on clean Windows source first, then its actual frozen one-folder execution with synthetic disposable per-user paths, no existing legacy or sensitive records, data paths/DPAPI, Spanish/English resources, profile creation/selection/administration and recording/report exports. Preserve no real data or personal paths in public logs. Review Win32 full-trust desktop microphone capability/consent against actual manifest and consumer behavior before final package.
- Only following independently reviewed source/runtime/freezer freeze, native findings and resource/frozen evidence, prepare the actual manifest and assets using `store_identity.json`, x64 provisional version 1.0.0.0, private unsigned output. Build on Windows with existing supported tooling, make a complete payload and provenance inventory, keep the exact private artifact with hash; never publish an unsigned binary as a public CI artifact. Review real Store installation, privacy/ratings, availability and authorization gates separately. No new backend scope and no protection changes.

### Local tests for inventory helper

```text
python -m unittest -v test_record_wheelhouse.py
```

Four synthetic tests passed on the coordinator's Linux Python environment: hash lock/native notices, duplicate normalized distribution refusal, unsafe path refusal and sdist refusal. Windows runtime resolution, actual wheel content/rights review, freezing, packaging and installed acceptance remain pending.

The dedicated [wheel inventory preflight workflow](../../.github/workflows/tt-wheel-inventory-preflight.yml) runs only these synthetic tests on Windows x64 when helper files change, without checking out TransTools, resolving dependencies, freezing, building or uploading artifacts. Its execution does not replace actual runtime preflight.

## R141 — provisional runtime-only resolution in normal Windows PR CI

#79 is integrated at `ad5ccb3e0bac2692bb452bffe64a4151a1b734bf`, tree `9bfca2ebfc8e561fa173ca171211642da7997cad`. `runtime_pin.json` records this exact source **for dependency evidence only**, not the final app pin. The direct runtime requirements now include matplotlib >=3.11.2 and equal pyproject project.dependencies (12 direct floors). #80 is still open, revalidated on that main, and changes only the dev Ruff floor. Resolve runtime in parallel rather than repeat the same resolver after a dev-only merge; final source freeze waits for #80 and rechecks that runtime declarations, source resources and relevant inputs are unchanged.

The Windows workflow detects the explicit pin; checks clean exact upstream commit/tree, Windows x64 CPython 3.12.10, and parity of direct runtime requirements (validator intentionally supports only the present simple >= floors, rejects flags, URLs, markers, extras and duplicates rather than guessing). It downloads wheels only to isolated runner storage, writes SHA-bound lock/inventory and installs **offline** using the hashes into a fresh environment. It checks pip and compares installed versions to the lock (allow only previously present unchanged bootstrap distributions), stores interpreter and pyproject provenance. Only explicitly named text reports are retained as a CI artifact for seven days; no wheel, DLL, executable, package, personal data or logs with host paths uploaded. Real runtime closure is recorded only after the actual run succeeds; inspect exact wheel metadata, licenses/native members and then actual freeze payload. No app launch, installer, Store submission or MSIX created by this workflow. The seven synthetic helper tests passed locally (four recorder and three direct parity/strict-input cases). Actual Windows results must be checked.

If #80 or another change affects runtime requirements or provenance, select a new reviewed pin and repeat only the affected stage. Otherwise compare the final source and reuse the exact runtime lock/bytes as evidence, recover the same hashes from approved sources if the temporary runner files are gone, and do not infer an installable MSIX from this workflow.
