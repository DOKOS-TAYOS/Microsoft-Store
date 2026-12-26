# TT private Windows build runbook — adaptation outline, **not executable authorization**

Scope: r170 preparation. This maps the actual successful combined diagnostic at
`4e811c6b672bc8890623a7fa6b24d992ee385b58` (run 50906830201, validated workflow
Git blob `be5ac50cfbaa0fc3a5eb2ff73e5e7ded8080611e`) onto a future explicitly
approved **private** retained candidate. It is not a new build workflow or a
complete release recipe. Do not run these steps now. No production build,
upload, signing, install, certification, or publishing is authorized. No new
artwork, OS minimum or native redistribution strategy is chosen. Do not rerun
the hosted diagnostic merely to obtain a new result: it discarded its binaries.

The accompanying [private build step manifest](evidence/tt-r170-private-build-step-manifest.json) is an ordered map to exact
workflow step names/line ranges, not a workflow. Source paths and Git blobs
refer to the validated r168 head (which was integrated as squash
`27921523e59080faccce2ed0d278410bceb93dbb`). r169 verifier APIs are separately
in `release/TransTools`. Record the reviewed actual recipe commit/tree and all
delta blobs before use. Never invoke TNE scripts with TT inputs.

## 0. Stop before a build: confirm the reviewed route and retention

The r195 [owner decision in the current checkpoint](RELEASE_STATUS.md)
confirms the intended technical route and durable private retention, not
candidate-specific rights or execution. Prepare the separate controlled
ILP64 fallback following [r174](TT_ILP64_CONTROLLED_SOURCE_PREPARATION.md)
unless specific review resolves the original route. Acquire and verify all
required source bytes and tool inputs, retain the actual raw/generated/link
materials in the same private build, and require separate ILP64 ABI,
integer-width and numerical results. Do not treat the r168 LP64 result as
ILP64 evidence or run the historical destructive upstream script verbatim.

Before any actual build review the exact pinned component versions against
current advisories. The owner-selected conditional Pillow route in the
[current checkpoint](RELEASE_STATUS.md) supersedes waiting for the fixed
release solely for private candidate preparation; protected source CI is
still blocked on its actual finding. A separately reviewed private freeze
still requires explicit approval; an affected wheel must not be treated as
fixed or the candidate cleared without exact payload applicability evidence.
A dependency that changes cannot inherit old hashes, notices or acceptance.

Required explicit decisions before constructing a private production recipe:

- Permission and place to perform **one retained private build** on a trusted
  nonconcurrent Windows x64 builder, local private disk outside publicly
  shared/synchronized repo paths. No public binary artifacts, CI upload,
  customer data, personal profile dumps, credentials, or signing secrets.
- Exact final app/source and native recipes, including the actual license and
  source/relink/servicing route for libsndfile (incl. ALAC), SoXR, ILP64/LP64 and
  GCC runtime, MSVC 2026 REDIST eligibility and any other shipped component.
  The publisher selected the proposed [versioned recipient-materials channel](TT_SOURCE_MATERIAL_DELIVERY.md)
  and individual Visual Studio Community 2026 route, subject to actual
  terms/eligibility review, not a license grant or publication authorization.
  Prior exact reference identities and technical diagnostics do not settle
  these choices. Neither SoXR nor ILP64 is newly built by r168; do not silently
  promise their object files or source closure. The later r171 [isolated SoXR
  diagnostic](TT_SOXR_CONTROLLED_SOURCE_PREPARATION.md#r171-execution-outcome-2026-12-22)
  passed but retained identities only, not emitted binary/object bytes. If
  a controlled SoXR route is selected, adapt and review the separate r171
  recipe for actual private retention and final candidate revalidation using
  the [r197 baseline-only adapter](#soxr-retain-only-the-unmarked-baseline);
  never use the marked diagnostic extension in the release. Resolve a route needing any
  missing material before build authorization. A different native recipe or
  altered lock requires review and tailored validation, not a bypass.
- Selected reservation/version, metadata and real executable file/icon version
  policy, resources/languages, manifest capability including actual microphone
  policy, privacy/product and licensing text, approved square artwork, intended
  Windows floor and servicing. The owner selected Store package `1.0.0.0`
  on 2026-12-25 (application version 0.2.2 unchanged), superseding the
  original r192 version decision; Windows 11 x64 with proposed technical
  minimum 26100 remains as selected in
  [r192](TT_RELEASE_OWNER_DECISION_PACKET.md#r192--confirmed-first-edition-scope-and-proposed-component-route).
  The 19041 proposal is historical. The reservation snapshot already matches
  the selected package version; verify actual reservation/version availability
  and recipe inputs before building/staging. Validate the minimum on a matching clean OS; the build host
  is not minimum-support evidence.
- A reviewed retention plan resolving which artifacts are generated/material
  sources, object/relink inputs and review records, and who will retain and
  review them. Verify available disk and write permissions before bootstrapping;
  no destructive cleanup during acquisition/build/verification. Verify the
  retention archive can be read back and validate its manifest before
  cleaning any temporary build material. Review delivery and servicing
  separately; private retention does not provide recipient access.

Use a new private work tree with the same relative `.work` names as the tested
blocks where possible; distinct immutable/retained selected app root, asset
root, private-source-material root, evidence files, staging and unsigned-package
root. Never put source retention or diagnostic evidence inside the app. Avoid
copying third-party compiler/toolchain binaries into distributable materials;
private storage of relevant permitted material and identities is separate from
license permission to distribute it. Record any path normalization, environment
and actual tool preflights. A change to this retention/adaptation code is a
reviewed recipe change, not the previously validated binary recipe.

### Two-host builder decision (r199)

The publisher-relayed preflight established the current host is Windows 11
x64 build 26300 with Python 3.12.10 x64, but did not find the required Visual
Studio/vswhere, MSVC/VC145 references, exact Rtools or SDK/MakeAppx in
inspected standard locations. Do not substitute the available MinGW-W64
13.2.0 for the historical Rtools toolchain. The owner clarified in r200 this
is the same machine used for the successful TNE r179/r181 replacement
freeze/pack. [TNE private build evidence](TNE_PRIVATE_BUILD.md) documents the
retained official VC143 VSIX extraction (three exact signed DLLs), SDK
BuildTools 10.0.28000.3231 NuGet with signed x64 MakeAppx and successful
pack/unpack. The r199 scan did not cover those known private caches. For
the actual TT pack step, check the existing TNE MakeAppx cache first
rather than install/download again, verify the actual tool bytes/version/
signature and record applicability to the reviewed TT recipe. Do not use
TNE's identity, payload, CRT or artwork. The prebuilt TNE runtime + VC143
route and a standalone packaging tool are not the complete native
compiler/SDK 26100 and VC145 route required to build TT's selected native
replacements; the SDK BuildTools NuGet is not evidence that the full
compiler SDK is installed.

A separate owner computer has Visual Studio Community installed (owner
report); its exact version and all other prerequisites are unknown. Do
not rule out the current host or provision both computers. Compare only
specific missing requirements of accessible hosts and choose one trusted
private builder with the required exact toolchain, minimum disturbance
and sufficient retained space. Existing TNE evidence is valid for TNE,
not TT build/pack acceptance.

On the chosen host, verify the exact toolset/compiler/linker and four REDIST
file identities and signatures, SDK/CMake and other required tools, exact
Rtools archive/extracted toolchain, CPython x64 and OS, private retention
root/capacity and ability to run independently of other builds. Verify
applicable terms separately; existing Community installation does not
imply eligibility or the required toolset. Host compatibility is not
minimum-OS functional acceptance. If a necessary input is lacking there,
identify the exact official acquisition/installation route and obtain
authorization; do not silently use newer substitutes. No speculative
local scan or duplicate installation; the known cache check is bounded
and distinct. Preserve the current host's dirty r189 checkout; use a
distinct approved clean checkout for reviewed future execution. Do not
assume any input checked on one host is verified on the other. The owner
report and prior preflight do not authorize a build or acquisition.


### Maintained-runtime preparation (2026-12-25; supersedes old runtime selection only)

The intended host has the previously reported toolchain/VC145/Rtools/CMake
preflight and approved separate TT retention direction. Its recent TNE
preflight also reports conventional CPython 3.14.11 x64 / OpenSSL 3.5.10.
Use an explicitly selected interpreter in an independent TT environment;
not TNE's venv, a default PATH/py selection, or another project's checkout.
No further broad local preflight or duplicate tool installation is requested.
The historical r168 inputs below remain evidence, **not an executable
current 3.12.10 recipe**.

- [CPython 3.14 official-release wheel metadata ledger](evidence/tt-cp314-wheel-metadata-2026-12-25.json):
  42/42 previous non-Pillow runtime pins and 7/7 freezer/tool pins (one
  overlap, 48 unique) have conventional Windows x64 compatible file tags.
  Captured exact published SHA-256 metadata; **35/48 match** the old lock
  hashes (including all seven tools, cryptography cp311-abi3, soundfile
  Windows-specific wheel, sounddevice, SoXR cp312-abi3); 13 differ:
  cffi, charset-normalizer, contourpy, fonttools, kiwisolver, llvmlite,
  matplotlib, msgpack, numba, numpy, pandas, scikit-learn and scipy.
  The visible release Requires-Python ranges permit 3.14.11 for 47/48;
  altgraph's range was not displayed. This is not a resolver, individual
  wheel METADATA, byte acquisition, security audit or complete usable lock.
  Soundfile's alternative generic wheel and cryptography's extra cp39-abi3
  wheel are not selected; preserve the previously reviewed Windows/abi3
  hashes as candidates. This is historical metadata, not an active lock.
- The [2026-12-26 private acquisition candidate](evidence/tt-cp314-acquisition-candidate-2026-12-26.json)
  binds the current review-only source commit
  `9924732e674939a7b876cc4085f561f1812a1a71`, tree
  `54ed11b10e3582c90decc37440f6df81aa78b90c`. XlsxWriter must be 3.3.7
  (not the older ledger's 3.3.6), setuptools 84.2.1, and the exact affected
  Pillow 13.0.0 wheel is included for conditional preparation only. Of
  49 distinct files (43 runtime and 7 tools, packaging shared), reuse
  19 exact TNE copies after rehashing; acquire only 30 new wheels.
  Preserve separate TT wheelhouse and proposed locks, inspect real
  METADATA, native members and notices and audit the changed identities.
  No TT runtime installation is authorized by this acquisition step.
- After independent lock review, install only the runtime offline in a
  separate exact CP314 venv and reconcile its report, exact roster and
  pip check. The later approved freeze environment must contain the
  reviewed runtime plus reviewed tool closure with identical overlaps.
  Build the Store entry from the exact selected source tree
  (`src/store_main.py` deliberately is not in the standalone wheel);
  do not replace that source-entry recipe with a standalone wheel.
  Prefer a fixed Pillow wheel if available and review only the changed
  inputs. Otherwise preserve the source finding and require the exact
  conditional payload exclusion and functionality gates. Do not integrate
  the failing protected source PRs, reuse TNE's environment, or repeat
  previously verified native tool acquisition.
- CPython's [official x64 installer SBOM](https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe.spdx.json)
  and [external-input refs](https://github.com/python/cpython/blob/v3.14.11/PCbuild/get_externals.bat)
  are candidates for the selected interpreter's origin review. Unlike TNE,
  TT uses Tkinter: historical r175 covered 926 Tcl/Tk 8.6.15 data paths;
  3.14.11 Windows inputs specify Tcl/Tk **9.0.5.0**. Tcl
  [license.terms](https://github.com/python/cpython-source-deps/blob/tcl-9.0.5.0/license.terms)
  Git blob `d8049cd9e7ca055f7e584a76f88861a294b30c9c` and Tk
  [license.terms](https://github.com/python/cpython-source-deps/blob/tk-9.0.5.0/license.terms)
  blob `01264352c87ca7e34771bd1ee18bed5201ef139f` equal the distinct
  historical r175 source notice blobs. Preserve separate attributions;
  actual new installer distributed notices, DLL/data/module contents,
  additional notices and loaded identities still require candidate binding.
  Also reuse the [CPython 3.14 notice source references](TNE_PRIVATE_BUILD.md#2026-12-25--maintained-runtime-recipe-delta-and-cpython-material-references)
  for OpenSSL/Expat/zlib-ng and other relevant native/static libraries,
  with TT-specific SQLite, decimal and Tcl/Tk data applicability review.
  Verify actual Tk 9 UI behavior, bilingual text, dialogs, DPAPI/privacy
  default-No/close, protected backup/export, WAV/device controls and
  Matplotlib drawing in targeted compatibility/acceptance stages. Do not
  repeat the entire r175 old installer attribution or assume Tk compatibility.

### CP314 one-raw preparation (2026-12-26; requires separate owner authorization)

The private runtime-only installation has already been reconciled independently
from the supplied report/roster: 43 exact runtime wheels plus bootstrap pip,
6 tools-only distributions absent, pip check PASS. Do not reinstall it.
Retain the original reviewed source commit/tree above (not a moving branch).
The Store source entry is `src/store_main.py`, which uses explicit protected
per-process consent and has no legacy-launcher fallback. The standalone
wheel is not the Store input.

The following review closes the portable recipe delta, **not authority to
freeze, launch, select/distribute a payload, compile native inputs or package**.
As of 2026-12-26 [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
still lists no patched version; the current PyPI release is 13.0.0. If a
corrected official wheel is available at execution, stop for the changed
wheel/lock review instead of silently substituting it. Otherwise the proposed
one private raw baseline excludes both named Pillow modules; actual payload
inspection and functionality are still required.

**2026-12-26 stop and correction:** The authorized attempt stopped before
source preflight or PyInstaller: pip had only the first two find-links and
could not locate the retained `cffi==2.1.1` wheel. The stop archive SHA-256
`489bb411bd7b66874e94b2a3a3df0c6d27ddfa0accb95ed41fd0ae90215d9821`
and all eight manifested members were independently verified; the 49
reported file rows and three lock bytes match the unchanged roster. No
install report or raw exists and no runtime was modified. Do not retry under
the stopped authorization. Preserve that attempt; after renewed owner approval,
use the same 49 retained wheels and a fresh separate freeze venv/output,
with all three find-links and distinct reports as corrected below. No new
acquisition, dependency resolution, source repin or second runtime install.

After a separate explicit authorization only:

1. Select the reviewed conventional CPython 3.14.11 x64 GIL installation.
   In a fresh independent work/evidence root, create a **distinct freeze venv**
   (not the existing runtime venv). Reuse retained exact wheelhouses and
   the private locks/roster with SHA-256 runtime
   `fae7db64663057a6aae87a404b73e3620e1a8cc27247bd63e6ff61e58de6f063`,
   tools `0fbb4e012330e6778a7603f460824494fc7bbbd8a93d0bd410d737b4eef1ede7`,
   roster `23b78a60fd58bf0d978922e3a62a62c9d47f005537969e129ea29310f0949914`.
   Confirm interpreter identity, GIL, exact selected retained wheel bytes
   and hashes. Install both locks in one offline wheel-only hash-required
   transaction, with `--no-index --only-binary=:all: --require-hashes`,
   **all three** exact roster-listed local directories as `--find-links`:
   `runtime-wheelhouse`, `tools-wheelhouse`, and `reused-from-tne` under the
   retained TT input root. Match the directory set against the 49 roster
   paths before pip (29 + 1 + 19 wheels); the commands must not search a
   parent directory recursively or assume reused wheels were copied.
   Supply both `-r` inputs and a genuine pip `--report`. The overlap
   packaging is identical, 43 + 7 = 49 unique. Use distinct report paths:
   `freeze-pip-install-report.json` for pip and `freeze-environment.json`
   for the environment checker (which writes its output).
   Reconcile report wheel filenames/hashes with the exact roster, no extra
   packages or external paths. Run pip check and the existing
   `inspect_freeze.py environment <runtime-lock> <tools-lock> <freeze-environment.json>`
   in the freeze venv. Retain reports and never reuse a changed input on trust.
   With `$inputRoot` the exact retained TT input directory, `$py` the new
   freeze-venv interpreter, `$runtimeLock`/`$toolsLock` the precise locks,
   and `$evidence` an independent new evidence directory, the install is:

   ```powershell
   & $py -I -m pip --isolated install --no-index --only-binary=:all: --require-hashes `
     --find-links (Join-Path $inputRoot 'runtime-wheelhouse') `
     --find-links (Join-Path $inputRoot 'tools-wheelhouse') `
     --find-links (Join-Path $inputRoot 'reused-from-tne') `
     --report (Join-Path $evidence 'freeze-pip-install-report.json') `
     -r $runtimeLock -r $toolsLock
   ```

2. Use a fresh checkout of `9924732e674939a7b876cc4085f561f1812a1a71`
   (tree `54ed11b10e3582c90decc37440f6df81aa78b90c`), with
   `core.autocrlf=false`; the new read-only `verify-cp314-source`
   command below checks exact raw Git blobs even if status hides a difference.
   No historical `prepare-resources` invocation or editing tracked bytes.
   Verified resource Git blobs: contacts `50d8dd8936285acd1f940934adf6f46ecdf29c10`,
   en `3ea25326fa8e615d011adfcfc7ec26628eea1e68`, es
   `30027fbb53e3b0fd1727d5f59c77df14b451d76d`, logo
   `62e570d9fda25bbe0c31aaa06b561d4a39c4fda2`. Both locales differ
   from the historical probe; contacts and logo are unchanged.
   Verify the direct runtime contract (12 requirements).
3. From an exact reviewed hub checkout, with `$py` the absolute freeze-venv
   interpreter, `$source` absolute fresh TT source root, and `$work` an
   already created empty dedicated absolute output directory outside both
   checkouts and venvs, run the following **only after all preceding gates
   and explicit one-raw approval**. No probe, native compilation, pruning
   or application launch. Preserve the logs, spec and TOCs. If a gate or
   the one freezer invocation fails, preserve evidence and stop.
   
   ```powershell
   $ErrorActionPreference = 'Stop'
   $PSNativeCommandUseErrorActionPreference = $true
   if ((Get-ChildItem -LiteralPath $work -Force | Measure-Object).Count -ne 0) {
     throw 'Expected an empty private raw work directory.'
   }
   & $py -I preflight/TransToolsFrozen/inspect_freeze.py verify-cp314-source $source
   & $py -I preflight/TransToolsMSIX/validate_runtime_inputs.py $source
   $src = (Resolve-Path (Join-Path $source 'src')).Path
   $storeRuntime = (Resolve-Path preflight/TransToolsFrozen).Path
   $site = (Resolve-Path (Join-Path (Split-Path (Split-Path $py -Parent) -Parent) 'Lib/site-packages')).Path
   $common = @('--noconfirm','--clean','--onedir','--noupx','--windowed',
     '--paths',$src,'--paths',$storeRuntime,
     '--runtime-hook',(Join-Path $storeRuntime 'store_portaudio_hook.py'),
     '--add-data',"${src}/data/contacts.json:data",'--add-data',"${src}/locales:locales",
     '--hidden-import','sounddevice','--hidden-import','store_portaudio',
     '--hidden-import','matplotlib.backends.backend_tkagg',
     '--hidden-import','matplotlib.backends.backend_agg',
     '--collect-all','librosa','--collect-data','reportlab',
     '--add-binary',"${site}/_sounddevice_data/portaudio-binaries/libportaudio64bit.dll:_sounddevice_data/portaudio-binaries",
     '--add-binary',"${site}/_soundfile_data/libsndfile_x64.dll:_soundfile_data",
     '--exclude-module','PIL.ImageMath','--exclude-module','PIL._imagingmath')
   & $py -I -m PyInstaller @common --distpath (Join-Path $work 'dist') `
     --workpath (Join-Path $work 'build') --specpath $work --name TransTools `
     (Join-Path $src 'store_main.py') *> (Join-Path $work 'pyinstaller.log')
   $raw = Join-Path $work 'dist/TransTools'
   $images = Join-Path $raw 'images'
   New-Item -ItemType Directory -Path $images | Out-Null
   Copy-Item -LiteralPath (Join-Path $source 'images/TransTools_logo.png') -Destination $images
   $exeSha = (Get-FileHash (Join-Path $raw 'TransTools.exe') -Algorithm SHA256).Hash.ToLowerInvariant()
   & $py -I preflight/PillowApplicability/verify_payload.py --app tt --root $raw `
     --entry-sha256 $exeSha > (Join-Path $work 'raw-pillow-applicability.json')
   ```

4. Retain the complete unmodified raw tree and its SHA-256/size/relative-path
   roster (use the existing read-only `tree_files` helper), all PE machine/
   CLR flags and normal/delay imports, signatures and warnings; capture
   the gate exit status and exact entry digest. Do not interpret a failed
   or incomplete Pillow check as clearance. The old inventory command
   demands a pruned x64 tree; do not run it or `stage_crt.main` on raw.
   Check actual archive entries for the Store PortAudio selector/hook.
   Review the actual native closure, licenses/notice candidates (including
   ReportLab's component-prefixed font notices), source/relink/servicing
   route and resource bytes before proposing any derived-tree change.
   Preserve raw even on a failed check; do not repeat or automatically
   normalize, compile, sign, install or create MSIX.

### Actual native recipe adaptation after the selected wheel bytes

Keep the existing r168/r196/r197 architecture, exact source retention and
narrow numerical/PCM tolerances. The old stage cannot accept a new closure:

- [stage_candidates.py](../preflight/TransToolsCombined/stage_candidates.py)
  requires the r163 281 non-entry PE path/identity digest and two replacement
  paths, the historical 15 LP64 consumers/1,644 names and old reviewed
  reference DLL hashes. Bind actual cp314 wheel member paths, hashes,
  consumer imports/exports/ordinals and the separately reviewed baseline
  tree, including selected SoXR and conditional ILP64; never relax the closed
  graph or generate approval pins merely from an unreviewed same-run output.
  Source-built LP64/ILP64 native recipes are not CPython extension builds;
  preserve their source/map/tool references where unchanged, but match
  actual selected SciPy/NumPy new wheel native members and requirements
  before choosing original vs controlled replacements. If an OpenBLAS
  member hash is unchanged, reuse the exact historical evidence within its
  scope. Do not apply a historical export-name count to a changed consumer
  closure without comparing the actual set.
- [run_diagnostic.py](../preflight/TransToolsSoXR/run_diagnostic.py)
  fixes a 3.12.10 input manifest and the cp312-abi3 wheel output, and
  [soxr_diagnostic.py](../preflight/TransToolsSoXR/soxr_diagnostic.py)
  explicitly requires Python 3.12. The reference wheel is an unchanged
  CPython 3.12 stable-ABI-tagged wheel by published metadata. Evaluate
  retaining the validated isolated build-only r171/r197 route with
  CPython 3.12 (trusted, bounded offline inputs, separately assessed
  servicing risk; never deliver that interpreter) if appropriate, then
  verify the actual retained unmarked built extension AND exact reference
  in the selected target 3.14 environment. Otherwise scope the actual
  CP314 controlled build/lock/ABI change. In both paths the new probe must
  bind actual selected CPython/NumPy/runtime and extension/CRT identities
  in both roles; keep bit-exact reference/retained output & stream
  comparisons and actual retained-library upstream regressions. Do not
  repeat marker or unchanged reference regression or silently change
  interpreter/schema/required wheel-tag guards.
- [combined_probe.py](../preflight/TransToolsCombined/combined_probe.py)
  and [compare_runtime.py](../preflight/TransToolsCombined/compare_runtime.py)
  currently bind four modules; adapt the actual staged/loaded identity
  roster to include SoXR and the chosen ILP64 route, actual narrowed
  provider/alias/VC145 and system import closure. Keep validated signed
  unmodified REDIST payload identities and unsigned-only import
  normalization, real LP64/ILP64 and audio synthetic calls, no competing
  native images, protected entry, and complete raw source/notice/object
  retention. New runtime labels and native pins must come from reviewed
  actual data, not a bypass of the historical controls. Stage and verify
  the independently reviewed actual output only after authorized build.

No production recipe code, approved install lock or build is selected by
this acquisition preparation. The next observable result is the complete
actual input/lock reconciliation, native/material and compatibility review,
then a separately authorized private freeze; separately approve exact
stage/pack, installation and publication.


## 1. Acquire and pin inputs before compilation

Use exact checkout/object inputs from workflow lines 26–56 and exact source /
offline-wheel acquisition block 57–79, using a local reviewed checkout rather
than GitHub Actions runner actions. Require clean checkouts and verify raw Git
commit/tree and blob bytes, not Windows CRLF-transformed locks; no public run.

| Input | Existing r168 identity to recheck (not release approval) |
|---|---|
| TT upstream source | `bf741382ab2c4202d33339acede164f1371d7e9f`, tree `3d07e532fb1b644efd50df9c8ee9725e61236b06`, upstream 0.2.2 |
| TT source requirements | SHA-256 `feca42f4398ad9a628cafe38e8e7c73c996947d88938e6508c71b46ec67e889f` |
| Runtime lock (raw Git bytes) | `preflight/TransToolsMSIX/runtime-windows-x64-py312.lock.txt`, SHA-256 `2f5ff23549cc1ea30f2d2aee69189b4635e478700f714ee0a9ed22d429c63c7c` |
| Tool lock (raw Git bytes) | `preflight/TransToolsFrozen/tools-windows-x64-py312.lock.txt`, SHA-256 `6061fea797e9a8654b57911f7ff9ec23e5ab158e8418f158cdb5815a7ba96fb6`; PyInstaller 6.22.3 |
| CPython | exact 3.12.10 x64; record actual installer/distribution and tool identity |
| libsndfile | commit `9d22c2a71d06a2d23c6c2e1bf55a4b806368f25a`, tree `d213b17aa36d1396a8b014fea2916536f08b7acb`; r168 emitted TAR SHA-256 `68d59b8634c6ff5c1326b53ea740b0c4b341f2643d804eb5cd54b7066b8e6103` |
| LP64 OpenBLAS | source commit `5ffbf38b41a1fe494d038efcb09cf22f4d527c22`, tree `e516cf1a43009760c60dbf0cb6254c83bb6afa1c`; historical recipe commit `606fd9de93e44edfc20366c9be1a6a2667abdc01`, tree `88357b2e68ecdb80e294029af01196c745fe950d` |
| Historical Rtools archive | `rtools40-x86_64.7z`, 218,808,742 bytes, SHA-256 `a44c6bf6099c5ed18e2feba5dd1fdc4a62a5fd1dc06683e39ca0f0d720af9a6a`; GCC/GFortran 10.3.0 x86_64/UCRT64 packages 10.3.0-9804 |
| Observed native toolchain | r168 Windows image 20261213.340.1, OS 10.0.26100.0; CMake/CTest 4.5.0, Visual Studio 18.13.12503.80, toolset 14.52.37025, compiler/linker 19.52.37032.0/14.52.37032.0, SDK 10.0.26100.0; exact executable/SDK header hashes in retained `source-toolchain.json`. Script permits a narrow VS 18.13/v145 family, not every patch automatically approved for release. |

Restore exact contacts JSON, ES/EN locale JSONs and original wide
`images/TransTools_logo.png` with `inspect_freeze.py prepare-resources`
(r168 block 57–79). Record hashes of raw preserved source and actual input
resources. Acquire runtime and tool wheels with `pip --isolated ... download
--require-hashes --no-deps --only-binary=:all:`, install via `--no-index
--find-links ... --require-hashes --no-deps`. Use the separate lock consistency,
record_wheelhouse and environment checks in lines 149–169; do not install
unpinned dependencies online. Retain all exact wheels, original locks, installed
environment inventory and input source/notice/metadata witnesses privately.
Tool lock and wheel records do not alone identify shipped components.

Execute the targeted synthetic test blocks 80–91 once as part of this approved
candidate's build to exercise the actual chosen code, not as a separate
equivalent hosted rerun. Run r169's portable tests if the verifier/adapter code
has changed:

```powershell
python -m unittest discover -s release/TransTools -p "test_*.py" -v
```

## 2. Build approved native replacements **once** and retain actual materials

Conditional: only for the publisher-approved exact native routes, including
the r168 and later reviewed adaptations. No substituted historical binaries
from text evidence. Reuse build
and checks from workflow 82–148, adapting retention before execution. Use
`$ErrorActionPreference='Stop'` and
`$PSNativeCommandUseErrorActionPreference=$true` for PowerShell blocks;
preserve the Bash isolated environment flags and fail on mismatches.

### libsndfile: indispensable pre-deletion retention hook

Existing exact entry:
```powershell
& ./preflight/TransToolsAudio/build_candidate.ps1 -Source .work/libsndfile-checkout -Work .work/sndfile-build -Evidence .work/sndfile-evidence
```

Do not invoke the unchanged disposable script as the final retention recipe:
**it explicitly executes `Remove-Item $archive`** after archive extraction /
MAT4 patch and before CMake configuration. r194 adds the pure
[`retained_sndfile_recipe.derive_retained_recipe`](../release/TransTools/retained_sndfile_recipe.py)
adapter. It accepts only raw Git bytes of the inspected script (blob
`fc7ab69669af6d7cfd24b4887b75578c9647b0e2`, SHA-256
`41a40a9080806c85c894dec5e8237313548f0537b19cf6fdd66eb727e7ebb845`).
It replaces only the diagnostic labels and destructive archive removal, and
adds an after-build archive integrity/size/hash receipt. The derived script
has 10,062 bytes, SHA-256
`5cb05cf0e902b219e24ee8b03bdb6888ab9c5163ddeb1ce93406e1bfa98ba485`.
The original script and hosted workflows remain unchanged. Reject any changed
input or derived hash; re-review rather than adapting arbitrary script bytes.

Only after the route, private builder and exact recipe are separately approved,
materialize that raw Git script through Python's binary subprocess result (not
a PowerShell string/redirection), call the pure derivation function, verify the
derived hash and write to a **new** file beside the original in the dedicated
private checkout, e.g. `preflight/TransToolsAudio/build_candidate.retained.ps1`
using exclusive binary creation. This preserves `$PSScriptRoot` helper paths.
Record the base/derived digests and invoke the reviewed derived script using
the same arguments instead of the disposable entry. The actual archive stays
in Work; verify `source-archive-retained.json`, the existing source-toolchain
archive digest and actual TAR bytes before any cleanup. The new receipt is
private evidence, not a public artifact or a replacement for full retained
source, object, generated material, link and recipient-route review. The
adapter has portable byte-derivation tests only, not Windows execution proof.

Preserve the pristine source, exact patch and actual patched `source-tree`
including line-endings, patch application record and a prebuild tree identity.
Use the existing static Release build
(`BUILD_SHARED_LIBS=OFF`, tests ON) then shared Release target sndfile
(`BUILD_SHARED_LIBS=ON`, tests OFF, /MAP). Existing flags disable external
libs/MPEG/experimental, explicitly select CMake VS 18 2026 x64/SDK/v145,
MultiThreadedDLL CRT and reviewed find-package exclusions. Do not hand-edit
these after review.

Retain before cleanup: complete actual `.work/sndfile-build/static` and
`shared` generated trees as permitted, especially CMakeCache/config, generated
headers/sources/project/link commands, linked objects, static/import libs,
raw map with actual paths, normalized review map, build and test outputs,
actual DLL at original build location and
`.work/sndfile-build/candidate-libsndfile_x64.dll`.
`source-toolchain.json`, `source-patch.json`, `static-config.json`,
`shared-config.json`, `upstream-tests.xml`, link-map-review/map and fresh
candidate-identity bind those bytes. The raw map must be retained privately
even though the diagnostic text artifact normalizes paths. Preserve the
actual tool identity/configuration and relevant permitted relink inputs;
objects/maps alone are **not a legal sufficiency/relink guarantee**. The
validated result had 144 static upstream tests; exercise actual DLL below.

### SoXR: retain only the unmarked baseline

r171 already demonstrated the deliberately marked recombination diagnostic.
Do not rebuild the marker or repeat the unchanged reference's upstream test
suite. The pure r197
[`retained_soxr_recipe.derive_retained_recipe`](../release/TransTools/retained_soxr_recipe.py)
adapter accepts the exact raw Git runner blob
`044b9d8c8f3f4d46cfe0139cf46158c55a094b91` (SHA-256
`712e066700d30f4df626abfc7e93120b0c41f9f480c29b8eaaa3f9bf6974e901`)
and derives 15,282 bytes, SHA-256
`33a2b040da6b4719893c51a0a3d295ebf0d62745f4e99bcabbf4a8213a6b2a5d`.
The original probe is separately pinned to SHA-256
`fb3cb0ab5b899ed618161fbcd0694b884ec70638df52f17e28cc6fb31e118db2`.
The historical runner, probe and hosted workflow are unchanged.

Only after independent review and explicit private-build authorization,
obtain the runner bytes from `git show HEAD:preflight/TransToolsSoXR/run_diagnostic.py`
via a binary Python subprocess, derive and verify the exact bytes, and write
a **new** file beside the original, e.g.
`preflight/TransToolsSoXR/run_diagnostic.retained.py`, with exclusive binary
creation. Confirm all input/tool/REDIST pins and the fresh private root
outside the checkout. Run this derived script once with `--root` pointing
to that approved private root; capture its console/build logs privately.
Keep all downloads, pristine sdist, baseline prepared source, actual entire
build tree, generated configuration/objects/link material and wheel,
reference normalized package and evidence; no cleanup by this recipe.
The original pinned wheel/CRT reference and the actual unmarked loaded
candidate extension receive the same five focused probes. The adapter
reuses the exact report guards, requires bitwise sample and stream behavior
equality, matches engine/runtime/CRT/libsoxr identities, and runs upstream
regressions only on the newly built baseline. Verify the wheel/materials
receipts and actual retained bytes before any deletion. Do not copy the
historical marked build into the app. Actual compiler, source closure,
artifact identities, frozen candidate checks, and component-specific
recipient delivery/recombination/servicing review remain separate gates.

Portable verification: three new adapter tests passed, including fail-closed
input/report/runtime/sample controls. The strict comparison of the retained
r171 reference and unmarked probe reports passed all five cases, 90,448
scalar outputs across one-shot and streaming; no new native run, build or
rights conclusion. A fresh private candidate must still produce its own
valid reports.

### LP64 OpenBLAS: preserve exact prebuild/patched source and generated inputs

Existing exact preparer:
```powershell
python preflight/TransToolsOpenBLAS/prepare.py source .work/openblas-checkout .work/openblas-recipe .work/lp64-work .work/lp64-evidence
```
It verifies 12,550 raw Git blobs, then guards exactly `exports/Makefile`
patch bytes. Retain raw upstream commit/tree/recipe closure, original
`exports/Makefile`, recipe patch/script/workflow blobs and actual patched
full `.work/lp64-work/source` snapshot **before** make; source-inputs.json
binds manifest, original and patched hashes. Recover original raw tree from
the validated checkout, not from built objects. Acquire exact LP64 baseline
and tool wheels (95–105), verify archive before extracting (106–121), record
actual historical compiler/package/archive identities. Persist chosen local
`TT_RTOOLS_ROOT` rather than using the Actions-only `GITHUB_ENV` channel.
Retain approved Rtools archive/derived tool evidence privately. Build once
with exact LF script materialized by `git show` and path/environment settings
from 123–135, using pinned historical Bash/GCC/GFortran and actual
`effective-make-command.txt`. Do not execute upstream clean/network/package
steps. Reuse `review.py review` and baseline/candidate/compare probes 136–148.

Retain **before any cleanup** the actual generated LP64 source/build tree,
compiled objects/archives, runtime archives or permitted acquisition
identities, build and link commands, generated config/interface files, raw
`exports/output.map`, library/import libs and
`.work/lp64-work/source/libscipy_openblas.dll` itself. Preserve build-log,
toolchain-inputs, compiler-and-archives, ABI/map review and probe comparisons.
The map's included-object roster and no-libquadmath.a result are specific to
the observed run; require same-run gates on fresh output, not historical
equality of candidate DLL hashes. If the actual chosen license/recombination
route requires additional source/build/relink material, that requirement
must have been resolved at step 0; merely keeping the output tree does not
satisfy it automatically.

### Controlled ILP64 fallback

If the original ILP64 route cannot be closed and the controlled route is
selected, use the [r196 retained ILP64 recipe](TT_ILP64_CONTROLLED_SOURCE_PREPARATION.md#r196--private-retained-ilp64-recipe-prepared).
Keep the actual emitted material; require the full export/ordinal and
consumer-symbol controls and guarded 64-bit numerical/export acceptance.
Do not select historical diagnostic hashes as newly emitted output pins.

## 3. Build real windowed onedir and pair diagnostics; never package the probe

Use exact line blocks 149–219 (tool closure, source probe, actual onedir and
console probe). Reuse tested common PyInstaller arguments and paths, actual
`.work/tt-source/src/store_main.py`, windowed name TransTools and separate
console TransToolsProbe. The probe exists only for isolated same-run validation.
If approved release executable icon/version resources or executable metadata
differ, record reviewed precise additions to the PyInstaller recipe before
its one fresh build; do not silently fill defaults from package identity.
Retain actual app and probe specs, work output/TOC/analysis/archive lists,
input runtime hooks, original staged resources and exact unmodified .work/tt-dist
parents. `--clean` is scoped to fresh trees; no second freeze that invalidates
material evidence. Verify archive contains exact `store_portaudio` and
`store_portaudio_hook`; review actual entry `store_main`, resource paths,
metadata contents and tool-derived shipped modules against actual archive.
The [r198 literal source review](evidence/tt-r198-pillow-source-literal-review.json)
of the exact PR #99 head found Pillow's image/logo use, no direct ImageMath
or _imagingmath references. Prefer the fixed compatible wheel once available;
re-review that pin, the actual native graph, notices and retained materials.
Do not remove Pillow wholesale or suppress the dependency audit. If an
independently reviewed affected-version disposition is ever authorized,
evaluate explicit PIL.ImageMath and PIL._imagingmath exclusion on the actual
archive and native inventory (not just source literal search); this is not
a waiver or evidence of transitive non-reachability. No freeze is now authorized.
Use `prune-portaudio` on each fresh tree as tested; selected sole non-ASIO
x64 DLL must be 307,712 bytes /
`ec080194f01e4095c7fb43dbd7ed05af922c5b34295056a9ff56782741d65481`.
Retain prune reports and inventories. r168 historical path/size/hash and
count comparison is a diagnostic drift signal, never the final release pin.

Use exact frozen-probe block 220–229 from the unrelated empty CWD with
`PYTHONPATH` removed and explicit baseline mode; no real user profile,
microphone opening or production install.

## 4. Normalize staged copies and gate actual candidate in one run

Use the approved CRT/UCRT/native normalization route only. Keep the preceding
trees immutable or verified against their own pre-transformation inventory.
Map exact blocks 230–336:

1. `select_reference.ps1` selects signed complete VC145 x64 REDIST at floor
   14.52.37025.0 with exact local references; verify actual chosen file hashes,
   versions, signature and reviewed release eligibility. Do not substitute
   System32 files for redist. Record actual source paths privately; keep exact
   reference material/identity and ownership decision. r168 selected directory
   14.52.37025 and four exact reference identities in
   `crt-selected-reference.json`.
2. Run `stage_crt.py` from .work/tt-dist to .work/tt-crt-staged, retaining
   before/after inventories, full actual graph and targeted provider report.
   Compare CRT-only frozen probe with baseline (237–248).
3. Run `stage_ucrt.py` to .work/tt-ucrt-staged, exact exclusions and paired
   comparison (249–266). API sets/UCRT resolution is current-host scoped;
   no declaration of validated Windows 19041.
4. Existing standalone wave/MAT4/protected-source gates (267–304): separate
   baseline/candidate offline virtual envs, exact baseline DLL hash, freshly
   built candidate hash checked before replacing isolated venv copy; use
   unchanged r157/r158 fixture acceptance model, no blanket 1-LSB tolerance.
   Actual MAT4 and protected synthetic-data checks must pass.
5. Before authorizing the one selected build, adapt and review the private
   combined staging inputs/recipe for the actual reviewed source and selected
   native component route. The historical `stage_candidates.py` (305–316)
   hardcodes two replacements (libsndfile and LP64), unchanged ILP64, and
   the r163 2,507 files/282 x64 PE baseline and prior graph identities.
   Do not execute it unchanged for a new lock or SoXR/controlled ILP64 route,
   weaken the historical gates, or assume a historical count is a new pin.
   Preserve the old diagnostic; bind the reviewed real baseline tree and
   replacement slots to exact freshly emitted inputs. Stage the same actual
   reviewed replacements in app and probe, including SoXR and controlled
   ILP64 if selected (unchanged exact ILP64 otherwise). Require complete
   actual pre/post inventories and PE graphs, expected delta only, correct
   architecture/export and provider-symbol coverage with no unreviewed
   additions/removals/import regressions and retained CRT/system/PortAudio
   scopes. Bind provider identities to actual bytes and reject competing
   copies, unintended host fallback or paths outside reviewed scope.
6. Adapt the candidate-specific `combined_probe.py` and `compare_runtime.py`
   contract before the paired baseline/combined frozen probe (317–336).
   The historical four-module identity check expects original ILP64 and
   does not establish a loaded SoXR identity. Keep its exact WAV, scoped PCM
   and protected-source/DPAPI gates; add actual SoXR and selected ILP64
   path/hash/loaded identity checks and reuse focused r197 exact resample
   and r196 native numerical and export checks in the selected route. Keep
   actual app graph separate from probe graph. Do not claim a new provider
   is loaded merely because it was staged. Retain all actual reports;
   app GUI, minimum-OS compatibility, physical device, installed lifecycle
   and privacy remain separate tests.

**Retention checkpoint before any cleanup:** keep exact complete
`.work/tt-combined-staged/TransTools` app bytes, separate probes/parents,
actual source & recipe commit/tree/raw source, locks/wheels, native generated
materials, actual tool identities, specs/build trees, sanitized and raw maps,
fresh replacement binary identities, actual full app and probe inventory /
graphs, all gate results and private material/reference decision records.
If any stage fails, quarantine privately, record failure and stop; no repeat
to obtain nicer hashes or public binary artifact. Do not use the workflow's
last step 337+ upload-artifact; its deliberate text-only ephemeral semantics
are unsuitable for retained candidate release.

## 5. Finalize only reviewed payload changes, bind r169 gates

The combined-stage app is not yet a final app: choose actual reviewed notice
bytes and paths, metadata treatment, possible approved resource adjustments
etc. Apply them only to a **separate retained candidate** copied from exact
gated actual app, with before/after transformation ledger; exclude all console
probe, build and private-source material. Review actual final PE/entry/resource
and package-manager metadata/archive; no blind RECORD rewrite. Record full
final native import graph and rebind scoped regression/system-provider evidence
to actual final file identities. If any binary or material behavior changed
outside previous gates, review the tailored tests needed before selecting it,
not a blanket diagnostic rerun. Actual deployment minimum and functional
acceptance remain separate. Include only approved notices in the reviewed
root. Need no TNE source/identity/icon: those patterns are separate.

Final observation commands (under private reviewed recipe, all paths chosen
by operator, root app only):

```powershell
& $py preflight/TransToolsFrozen/inspect_freeze.py inventory $finalApp TransTools.exe $nativeInventory
```

Use `release/TransTools/final_file_ledger.capture_tree` + `encode_ledger`
to record canonical sorted file ledger. Reconcile inventory/ledger (including
notices) and complete PE path/hash aliases; retain actual provenance,
component/runtime data and full CycloneDX schema review separately from
r169's flat native coverage. Assemble the independently reviewed raw inputs
with exact bytes and trusted digests, in separate evidence storage:

- freeze_ledger; native_inventory;
- manifest_contract (reservation, reviewed version, exact actual entry, OS
  min/max, runFullTrust and explicit mic decision, languages, metadata, approved
  asset PNG byte identities; disjoint asset directory);
- notice_manifest and independent notice_components roster, single reviewed
  notice-root spelling in actual freeze; attributed notices and decisions;
- source_manifest (bound to **this actual freeze ledger SHA-256**, exact
  privately retained files/records and reviewed decision IDs; closed private
  source root excludes public delivery notices);
- sbom (actual component/native identities, aliases, dependency/material
  attribution and full format reviewed separately).

Use `encode_plan` from review_candidate to serialize the exact seven raw
evidence digests + independently reviewed notice_root. The pins are reviewed
separately by the authorized reviewer, not taken as trust simply because the
candidate generated them. Then call existing r169 modules in Python:

```python
# 'evidence' mapping contains exactly the seven separately reviewed raw byte objects.
# 'plan_raw' and 'trusted_plan_sha256' come from independent review.
from review_candidate import verify_candidate
from package_postflight import staged_ledger
review = verify_candidate(plan_raw=plan_raw, trusted_plan_sha256=trusted_plan_sha256,
                          evidence=evidence, frozen=final_app, assets=approved_assets,
                          private_sources=private_materials)
# pins below are the checked independent plan's pins, not guessed constants.
stage_raw = staged_ledger(evidence["freeze_ledger"], pins["freeze_ledger"],
                         evidence["manifest_contract"], pins["manifest_contract"])
```

This is read-only. Actual review must validate independently selected plan and
exact artifact hashes, not manufacture approval using observed digest.
Retain the complete report with `sdk_validated`, `minimum_windows_validated`,
`installed`, legal clearance and distribution authorizations left as
reported (false/not assessed). The r170 `stage_private` module now supplies the guarded copy/stage operation; it is not a pack driver and has only synthetic test evidence.

## 6. Conditional private staging/unsigned pack only with separate authorization

Follow TNE's safety pattern in `prepare_msix.py:stage` and
`pack_private.py:pack` (source blobs in step manifest), **not their product
hardcoded paths, assets, pins, or commands calling those scripts**. The r170 `release/TransTools/stage_private.py:stage_reviewed_inputs` now
copies only the reviewed full app ledger and approved asset rows into a fresh
disjoint directory and writes the deterministic manifest last, after first
rechecking the same review plan and independently pinned composed ledger.
It verifies the resulting closed tree and rechecks input file/asset coverage;
failures can leave an unaccepted partial directory and must never be treated
as permission to pack. Actual Windows filesystem and SDK validation are still
needed. Derive expected stage ledger via `staged_ledger`; require independently
reviewed raw bytes/digest and `verify_tree` of actual stage before **and after**
packing. If PRI/localized resource or additional artwork/metadata is chosen,
review changes to allowed staging/schema and needed SDK operation; no
unsupported default. Current strict r169 postflight only covers narrow ZIP32
and base block-map; inspect actual MakeAppx representation and review any
needed narrow enhancement. Never disable a gate simply to make actual output
pass.

Once approved, exact SDK x64 MakeAppx tool path/version/hash and output identity
are recorded (TNE pattern verifies actual tool/path); run one actual private
unsigned command, with the reviewed stage:

```powershell
& $makeappx pack /d $stage /p $unsignedPackage
```

No skip-validation options, signing, upload/submission or packaging of a
probe. Independently record/review actual retained package bytes/size/SHA,
stage digest and SDK output. Verify the retained file without a repack using
`review_candidate.verify_candidate_and_unsigned_package` with the same trusted
plan/evidence/app/assets/private roots, exact package path/size/independent
digest and stage raw/independent digest. This rechecks inputs and all exact
staged/logical ZIP parts, base block map and strict supported physical subset,
not full SDK or signing validation. Retain the package and reviewed report
privately. WACK/SDK checks and actual clean supported OS/minimum/install and
user-device acceptance are separate gates; no install or portal action now.
TNE approval/draft-only authorization does not transfer to TT.

## Cleanup rule

Do not delete work, source archives, objects, wheels, DLLs, retained candidate,
stage or package simply because test/pack completed. Confirm exact independent
receipt and durable private copies with reviewed file-ledger/material
identities and all required decision records before any eventual authorized
cleanup; retain the exact approved final app and source/relink/servicing
materials for later review and acceptance. Cleanup/retention durations and
access policy require owner decision. No public artifact uploads, no private
absolute paths/objects/raw environment dumped into public repo, no new
workflow or remote operation here.
