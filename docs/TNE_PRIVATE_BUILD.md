# Tensor Network Editor: private Windows candidate handoff (r120)

Scope: first unsigned x64 MSIX with the actual publisher-confirmed distinct product identity from [store_identity.json](../preflight/TensorNetworkEditorMSIX/store_identity.json). Source pin `bf42778b909861884142192a69e7a278b016a773` (1.1.1); initial Store version 1.1.1.0, Windows.Desktop provisional 19041, ordinary win32App/mediumIL/runFullTrust. The first exact unsigned package has been created and statically verified (see current status below). Do not sign, install, upload, publish, submit, distribute, or enable the existing app matrix. Keep RegressionLab, DifferentialLab and TransTools separate.

<a id="current-status-preserve-the-retained-candidate-r113"></a>

<a id="current-status-preserve-the-retained-candidate-r115"></a>

<a id="current-status-preserve-the-retained-candidate-r116"></a>

<a id="current-status-preserve-the-retained-candidate-r117"></a>

<a id="current-status-preserve-the-retained-candidate-r118"></a>

<a id="current-status-preserve-the-retained-candidate-r119"></a>


## 2026-12-25 — maintained-runtime recipe delta and CPython material references

**Preparation only; no selection/build/pack authorization.** The
[publisher-relayed local preflight](RELEASE_STATUS.md#2026-12-25--tne-maintained-runtime-preparation)
establishes a clean pinned source checkout, separate user-owned private
workspace and empty conventional 3.14.11 x64 venv; the interpreter reports
OpenSSL 3.5.10. Original r181/r182 MSIX/frozen payload unavailable in scoped
checks. Preserve the certified submission and manual hold; do not rebuild
3.12.10 as a workaround. The historical approved source pin
`bf42778b909861884142192a69e7a278b016a773` remains evidence for the old
candidate. The current review-only maintained tree is
`9ff7d3eae19b0cc36e80366268e1a3191ba2bf92` /
`c6e588dcaa3956aa996b0def7216923d8e0ed66a`; it is not an integrated or
production source pin. Preserve product identity, UI/artwork, privacy and
scope unless a specific reviewed delta requires change.

### Reference inputs (not an actual candidate inventory)

Python's [official x64 installer release SPDX SBOM](https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.exe.spdx.json)
is distinct from the final PyInstaller payload and does not conclude the
licenses of its constituents. The exact upstream
[3.14.11 PCbuild external inputs](https://github.com/python/cpython/blob/v3.14.11/PCbuild/get_externals.bat)
also identify OpenSSL 3.5.10, bzip2 1.0.8, libffi 3.4.4, mpdecimal 4.0.0,
SQLite 3.50.4.0, xz 5.2.5, Tcl/Tk 9.0.5.0, zlib-ng 2.2.5 and zstd 1.6.0.
The vendored [Expat header](https://github.com/python/cpython/blob/v3.14.11/Modules/expat/expat.h)
identifies 2.11.0. The official SBOM and these source references are not
proof that every component is bundled, actually loaded, patched against all
current advisories, or legally cleared. In particular,
[PCbuild/zlib-ng.vcxproj](https://github.com/python/cpython/blob/v3.14.11/PCbuild/zlib-ng.vcxproj)
builds zlib-ng in compatibility mode: the old zlib 1.3.1 notice cannot simply
be reused as the new compression-library attribution. Determine actual
zlib-ng and possible zstd, libffi, mpdecimal, bzip2 and liblzma presence in
the new native/static/archive closure rather than copying all installer
components into the app. Preserve Tcl/Tk and optional backend exclusions
unless an actual functional requirement changes.

The following exact Git blob references were retrieved from the pinned
upstream sources; preserve the actual selected component-specific text and
additional file notices when assembling the new retained candidate. Root
license texts are not blanket rights or complete attribution determinations.

| Source notice reference | Git blob |
| --- | --- |
| [CPython 3.14.11 LICENSE](https://github.com/python/cpython/blob/v3.14.11/LICENSE) | `20cf39097c68baa17cc566b64e76d34ebf034044` |
| [OpenSSL 3.5.10 LICENSE.txt](https://github.com/openssl/openssl/blob/openssl-3.5.10/LICENSE.txt), exact match to [CPython source-deps tag](https://github.com/python/cpython-source-deps/blob/openssl-3.5.10/LICENSE.txt) | `49cc83d2ee29d13453188217f0e4edd70c7f842f` |
| [Vendored Expat COPYING](https://github.com/python/cpython/blob/v3.14.11/Modules/expat/COPYING) | `c6d184a8aae845ce7bf4d195b214d8244d457f8f` |
| [zlib-ng 2.2.5 LICENSE.md](https://github.com/zlib-ng/zlib-ng/blob/2.2.5/LICENSE.md), exact match to [CPython source-deps tag](https://github.com/python/cpython-source-deps/blob/zlib-ng-2.2.5/LICENSE.md) | `e866d7ac18620a2229727e3a0512ab688176cbd8` |
| [bzip2 1.0.8 LICENSE](https://github.com/python/cpython-source-deps/blob/bzip2-1.0.8/LICENSE) | `81a37eab7a5be1a34456f38adb74928cc9073e9b` |
| [libffi 3.4.4 LICENSE](https://github.com/python/cpython-source-deps/blob/libffi-3.4.4/LICENSE) | `75d1bce11f9118ccfd96b24a2e49af078da1b469` |
| [mpdecimal 4.0.0 COPYRIGHT.txt](https://github.com/python/cpython-source-deps/blob/mpdecimal-4.0.0/COPYRIGHT.txt) | `a78c3f6abf749f384a54d1fad0a2800457cfead7` |
| [xz 5.2.5 COPYING](https://github.com/python/cpython-source-deps/blob/xz-5.2.5/COPYING) (file-specific public-domain/other terms; actual linker inputs matter) | `20e60d5b2427334e1fec6701e7c5ad0da0bc8a5d` |
| [zstd 1.6.0 BSD LICENSE](https://github.com/python/cpython-source-deps/blob/zstd-1.6.0/LICENSE) and [GPL COPYING](https://github.com/python/cpython-source-deps/blob/zstd-1.6.0/COPYING) (determine actual inclusion and applicable terms) | `75800288cc243f164b9d130f125e2ffae28f8e39`, `ecbc0593737be657aef92e3adcf3bcbd6fdb812e` |

### Concrete adaptation of existing controls, not a second framework

| Existing control | Required candidate-dependent delta |
| --- | --- |
| [runtime-constraints.txt](../release/TensorNetworkEditor/runtime-constraints.txt) and historical [workflow](../.github/workflows/tne-release-preparation.yml) | 20 recorded old runtime pins. Keep versions where compatible and secure, resolve complete conventional cp314 Windows x64 runtime and separate build-tool closure with exact official input hashes. Prefer the released fixed official compatible wheel. Until available, the owner-selected conditional route permits private preparation with Pillow 13.0.0, not source-audit clearance or release approval. Retain the exact source provenance for proxy-tools and app wheel/build inputs, not invented wheel hashes. |
| [evidence.py](../release/TensorNetworkEditor/evidence.py) | Explicitly stops outside 3.12.10; old OpenSSL/Expat/zlib Git blob constants are not valid approval for the new runtime. Bind actual installer/runtime and new notices; retain exact runtime closure/installed-version checks, exact existing PyInstaller 6.22.3 bootloader exception if the selected bytes match, source/vendor notice and missing-notice gates. |
| [native_review.py](../release/TensorNetworkEditor/native_review.py) and [openblas_crt_review.py](../release/TensorNetworkEditor/openblas_crt_review.py) | Reuse unchanged WebView2 SDK/pywebview/clr-loader source and pruning controls only after exact identity match. Compare actual new NumPy wheel/frozen OpenBLAS DLL with retained exact scipy-openblas64 reference; prior match not transferable to a changed DLL. Compare actual native consumers/exports/dynamic provider leads. Keep independent Evergreen WebView2 route. |
| [normalize_crt.py](../release/TensorNetworkEditor/normalize_crt.py) | Historical input guard pins two cp312 unsigned NumPy consumers, three original CRT input identities, three exact VC143 redists and exact path. Determine actual cp314 consumers, original DLLs and eligible serviced app-local provider; do not reuse TT VC145 bytes or old VC143 eligibility without review. If normalization remains needed, adapt only the verified input/postimage and provider values, preserve unsigned-only import-name edits, full symbol/delay-import checks, exact unchanged OpenBLAS bytes, Microsoft signature verification and modification attribution. |
| [prepare_msix.py](../preflight/TensorNetworkEditorMSIX/prepare_msix.py), [sanitizer](../preflight/TensorNetworkEditorMSIX/sanitize_private_freeze.py) and [packer](../preflight/TensorNetworkEditorMSIX/pack_private.py) | Ten historical r101 reference pins include cp312 postimages, actual VC143 files and modification notice; select the new independently reviewed native/artwork/notice identities rather than weakening them. Preserve full inventory digest/closed-tree, private-origin exclusion, identity, manifest/asset derivation, exact payload/CRC/unpack gates. Recheck actual signed SDK MakeAppx. Do not select or substitute a new Store version without recorded product/version decision. |

### Candidate recipe selection (2026-12-26; preparation only)

Follow the [reviewed private input handoff](RELEASE_STATUS.md#2026-12-26--reviewed-private-input-handoff-tne-install-tt-acquisition-in-parallel).
The actual private runtime reconciliation must pass before selecting a freeze
recipe. Prefer a fixed compatible Pillow wheel if released; re-review the
changed inputs only. Otherwise apply the owner's [conditional applicability
route](../preflight/PillowApplicability/README.md). The affected source/wheel
audit remains a finding; do not suppress it or use the draft for source
integration. No freeze is authorized here.

For the later single retained freeze, the minimal PyInstaller delta to review
against the exact 6.22.3 historical workflow is:

- Use a separate, fresh conventional CPython 3.14.11 x64 build venv with both
  independently selected exact-hash locks. Install offline and reconcile the
  union of the two rosters plus bootstrap pip, identical shared packaging
  26.4, and pip check. Do not contaminate the already captured runtime-only
  venv, resolve from the network, install the source checkout or use an
  editable distribution.
- Preserve the normal `release/TensorNetworkEditor/main.py` entry,
  `--onedir --windowed`, existing data/metadata collection, preflight launcher
  path, Agg renderer and alternate-backend exclusions. Use the exact
  installed application wheel assets (including favicon.ico), verified
  against the reviewed Git tree; do not add upstream source directories to
  PyInstaller's search path. Confirm collected code originates from the
  selected wheel, not a stale build tree.
- If the affected Pillow wheel remains selected, add exactly
  `--exclude-module PIL.ImageMath --exclude-module PIL._imagingmath`.
  Preserve the rest of Pillow. Record the generated spec, warnings, complete
  raw onedir inventory and executable SHA-256. Run the existing passive
  CArchive/PYZ, loose-file and base_library.zip applicability check on the
  actual final payload, and exercise existing native/editor/image-export
  functionality. Missing, incomplete or adverse results block this
  conditional route; argument flags alone are not evidence of absence.
- Preserve the raw freeze before any pruning, provider normalization or
  notice assembly. The historical `evidence.py` runtime/finish functions
  must not be used unchanged: the former expects the old constraints and
  sdist route, and the latter hard-stops on CP312 and old notice blobs.
  Reuse the new input verifiers and existing inventory/finish controls
  with independently selected CP314 component and notice identities.
  Do not repin `normalize_crt.py` or the MSIX guards until actual native
  PE identities and unchanged/changed provider requirements are known.

Capture actual wheel/stdlib PE bytes, notices, resolver markers and CPython
installer/SBOM provenance before selecting the smallest reviewed provider
route. Reuse unchanged exact evidence. No historical pins or hosted workflow
changed. The actual recipe and inputs require review and separate one-build
authorization; new postimages and closed inventory require separate pack
authorization. Unpackaged startup, installed functional/accessibility
acceptance, legal/redistribution, certification and publication remain
distinct. No new dependency installation or build performed here.


### Retained CP314 raw review — rendering closure blocker (2026-12-26)

The single authorized freeze is preserved; its archive and 586 payload member
hashes, executable and four archive name inventories independently match
the operator receipt. See the [current checkpoint](RELEASE_STATUS.md).
The actual raw omits executable code for Matplotlib, Pillow and their
rendering dependencies (metadata alone remains). In the exact wheel's
`tensor_network_editor/rendering.py`, `_load_matplotlib_modules` invokes
`import_module` for Matplotlib, pyplot, patches and path; SVG, PNG and PDF
renderers are called by `app/routes.py`. The current raw cannot provide
these exports as shipped. The two-module exclusion absence is verified,
but it cannot validate an otherwise working Pillow/rendering closure.
No startup or export has been run.

Do not normalize this raw into a release candidate or retry the freeze
under the consumed authorization. Preserve it as evidence. A proposed
minimal correction to the same reviewed recipe (not authorized to execute)
is explicit analysis of the lazy imports and supported non-GUI backends:

```powershell
--hidden-import matplotlib.pyplot --hidden-import matplotlib.patches `
--hidden-import matplotlib.path --hidden-import matplotlib.backends.backend_agg `
--hidden-import matplotlib.backends.backend_svg --hidden-import matplotlib.backends.backend_pdf `
--hidden-import PIL.Image
```

These are additional arguments, not a standalone command. The exact
PyInstaller 6.22.3 Matplotlib hook (Git blob `e628e9bbb0133ab3ba9f41793c48bb3ef2aaaeb3`)
collects `mpl-data` and the Windows delvewheel library directory; verify
actual outputs rather than collecting the whole package indiscriminately.
Retain Agg,
the original source/lock/venv bindings, existing backend exclusions and
both Pillow exclusions while the affected version remains the selected
conditional input. Do not collect every GUI backend or repin unrelated
dependencies. A derived loose-wheel overlay would require separate review
of missing transitive and stdlib closure and Windows import behavior; it
is not a proven equivalent repair. Prefer one explicitly approved
corrected freeze using the existing verified freeze venv if unchanged,
into a fresh output directory, rather than a hand-assembled raw.

Before any derivation, review actual archive/module/native/data presence:
Matplotlib pyplot/patches/path, Agg/SVG/PDF backends, Pillow Image,
Matplotlib data/fonts and native dependencies, plus absence of both
affected modules. After separate launch authorization, exercise real
editor SVG, PNG and PDF exports with a representative nonempty network
and require valid SVG, PNG and PDF content (not just app startup/HTTP
status). Then assess the new actual native/notice delta. No source changes,
new freeze, launch, rights clearance, pack or publication performed.

### Retained CP314 recipe — analysis-only webview hook cleanup (2026-12-26)

The single reviewed renderer-corrected raw passed isolated MPS SVG/PNG/PDF
smoke. Its broad webview submodule collection also collected the installed
PyInstaller analysis-hook namespace and tooling not needed in the application.
For this exact reviewed CP314 conventional x64 / PyInstaller 6.22.3 recipe,
use the retained reviewed renderer-corrected spec and change only these two
logical items (not a fresh CLI-generated spec):

- Filter the existing `collect_submodules("webview")` call so that the
  collected names exclude `webview.__pyinstaller` and descendants:
  `filter=lambda name: name != "webview.__pyinstaller" and not name.startswith("webview.__pyinstaller.")`.
- Include `webview.__pyinstaller` in the existing `Analysis.excludes`.
  Preserve the actually installed hook discovery during build, the seven
  renderer imports, data/binaries/metadata, other exclusions, Pillow
  exclusions for the conditional affected wheel, ordinary PyInstaller
  runtime hooks, setuptools and wheel. Do not remove the hook from the
  build venv. Do not perform post-freeze surgery on PYZ.

The step15 operator ran this single corrective freeze and retained both
raws. Independent review of the new ZIP verified the 24/24 positive names,
both Pillow affected names and five analysis-only namespaces absent across
actual loose/CArchive/PYZ/base_library.zip surfaces. 1,405 files; 80 fewer
PYZ names, seven removed vendored importlib_metadata metadata files, only
the EXE and base_library.zip changed, no added files. All non-entry PE bytes
match the previously reviewed raw. Exact raw and evidence are recorded in
the [current checkpoint](RELEASE_STATUS.md). Do not build again simply to
apply these already-proven recipe changes. The new EXE still needs a
focused functional smoke with authorization; rights/notice/servicing,
source dependency audit and packaging/installed acceptance remain open.
This recipe is exclusively for the Microsoft Store freeze; do not copy
it into the normal upstream package or extras.

## 2026-12-23 — exact replacement MSIX text review PASS; conditional upload-only authorization (r182)

**Technical evidence review PASS for the actual new 1.1.1.0 x64 unsigned MSIX**, 26,807,078 bytes / SHA-256 `016a4f86086d6a3d1001ae777b06c6fb9d2b4f61f80759fb048fd6f257a5ba74`. Received the two exact retained JSONs: pack result 867 bytes SHA-256 `8bb1b30cdf790961855928d802aa6a2879066058670a3b9ab24582cbad0afd37`, postflight 892 bytes SHA-256 `5d6da99c9c4737a21dc4c85b7afc7b55ba73d95c107d01cdb109a19780a89132`. [Independent text review](evidence/tne-r182-pack-review.json) reconciles every field to the selected r180 inventory, actual reserved identity, independently generated exact 1,506-byte manifest SHA-256 `55374af6c87c40d2535a35413c1e0ab35cc37782c2c31936d9ad682410cb9bf2`, and actual packer evidence schema. 583 frozen + six logos + manifest = 590 payload files/59,835,981 bytes; +133,123 payload bytes vs freeze (logo bytes 131,617 by difference). Reported actual archive 592 members, the two SDK metadata names, 590/590 independent MakeAppx unpack agreement, zero mismatch, clean CRC, no signature member. Both independent reports agree on exact candidate SHA-256/size/identity/inventory. No physical MSIX bytes received by reviewer; local pack/CRC/ZIP/signature/unpack observations are publisher-reported and successfully reconciled, not an independent binary examination. WACK/install/signing/19041 compatibility untested; no upload or certification/publication yet.

**Publisher decision:** owner explicitly confirms availability of the applicable source/notice materials and maintenance/redistribution/delivery obligations already reviewed, for the exact replacement candidate (44 unchanged non-entry native rows, 95 unchanged notices, ten pins and same pinned source/recipe). This is publisher confirmation, not new independent legal clearance; retain exact materials and delivery/servicing commitments. Owner separately authorizes **upload only of the above exact 26,807,078-byte MSIX** to existing TNE Submission 1 after the pre-upload fields are verified. No certification/private-publication/public-release/installation authorization. Verify package SHA-256 and length locally immediately before upload; authorizes no rebuild, alternate artifact, signature or changed identity.

**Next via Codex/Luna:** in existing Submission 1, verify Spain-only, base Free, private group owner-only, future markets disabled, no public transition, manual hold, truthful Properties and completed final IARC after publisher personally reads/accepts its terms/age declaration; respect any immediate in-session confirmation. If any gate fails stop at that exact blocker. After all gates, upload only exact new unsigned package and inspect processing/identity/version/architecture/device family and listing locale controls. Report actual processing/result and remaining fields; do not request certification or publish. Then complete approved EN/ES listings with the two original PNGs, exact terms, truthful certification notes and actual declarations under appropriate further draft action scope. Certification request, private Store-signed availability, installed acceptance and public release remain distinct approvals. No repeat pack/build, no new historical audit or paid signing.

## 2026-12-23 — replacement private unsigned MSIX created (r181)

**Actual new candidate reported created and retained privately**, replacing the inaccessible historical r120 MSIX for the next exact-package review. No installation, signing, upload, certification or publication. The owner executed the single authorized Phase B pack of the exact selected r180 sanitized inventory `1448c9bd7dc60514fe8dd7d627fc2a8b83a1777d3b970a4d227b0847f94fd61c` (583 frozen files/59,702,858 bytes), without another freeze.

| Reported candidate | Identity |
| --- | --- |
| File | `TensorNetworkEditor.unsigned.msix` |
| Store version / architecture | 1.1.1.0 / x64 |
| File bytes / SHA-256 | 26,807,078 / `016a4f86086d6a3d1001ae777b06c6fb9d2b4f61f80759fb048fd6f257a5ba74` |
| Content payload | 590 files / 59,835,981 bytes; 583 frozen + six pinned-icon logos + manifest |
| Manifest SHA-256 | `55374af6c87c40d2535a35413c1e0ab35cc37782c2c31936d9ad682410cb9bf2` |

Publisher reports `pack_private.py` content verification and separate MakeAppx unpack agree on all 590 payload files, SDK-generated `AppxBlockMap.xml` and `[Content_Types].xml` present, clean CRC, unsigned/no signature member. Exact MSIX and `tne-pack-result.json`/`tne-pack-postflight.json` retained privately. The remote reviewer independently regenerated the 1,506-byte manifest with the unchanged actual `prepare_msix.py` Git blob `de8a0ef7b3a286f2a0baf79d9606187d428a75de` and repository identity blob `60c11eb8f974ba57308ac79e373c2f046fe317e4`: its SHA-256 exactly matches the reported manifest, including distinct product identity, x64, en-us resource, Windows.Desktop 19041 manifest floor, win32App/mediumIL/runFullTrust. This validates expected manifest bytes, not the physical MSIX; 19041 is provisional, not verified compatibility. The actual pack and unpack observations remain publisher-reported until the two exact text reports are independently reconciled. WACK not run, no installed acceptance.

**Next:** attach the two retained text reports only (not the MSIX), reconcile exact inventory/package/manifest/content counts and SDK-generated metadata, no new pack. Confirm the applicable retained source/material/notice access and servicing commitments remain satisfied for the actual replacement (unchanged 44 non-entry native rows, 95 notices, 10 pins, same source and recipe; no blanket transfer of old exact approval). Separately resolve the remaining price-base and personal IARC acceptance/age declaration in existing Submission 1 via Codex. Once package review and pre-upload fields are cleared, obtain separate exact-candidate upload-only authorization and verify local package SHA-256 immediately before upload. Do not select or upload the historical old MSIX, recompile, weaken Windows protections, buy signing, request certification, or publish by implication. Finish EN/ES listings with the already prepared accurate research descriptions, approved original PNGs and exact terms; certification, private Store-signed availability and installed acceptance, and any later public release remain distinct gates.

## 2026-12-23 — replacement derived digest selected for private unsigned Phase B (r180)

**Technical review PASS; select exactly `1448c9bd7dc60514fe8dd7d627fc2a8b83a1777d3b970a4d227b0847f94fd61c` for one private unsigned MSIX pack after publisher authorization.** Do not reuse the old r109 digest, rebuild, modify the freeze, or weaken packer gates. This is not package/redistribution/certification/install/publication approval. Old r109 inventory and MSIX bytes are unavailable to this builder; r105 provides the verified independent comparison baseline, not a reconstruction of r109.

The publisher supplied a 71,694-byte ZIP of exactly four text JSON files, SHA-256 `a759ec0a47a65bef829dce681b7a6041c41cfc2327ffeb391b23477f726e143a`. Independently verified all member CRCs and exact identities, including original `3fbc6136f1f570eb0123aeb9235a8f9ef1fa973bfa35c2b0f1c9db6152ab36ef` and sanitized digest above. [Compact independent review](evidence/tne-r180-replacement-review.json) records full file-level deltas, raw evidence fingerprints and limits. Raw supplied ZIP remains private; only reviewed text evidence published. Executed the actual current `prepare_msix.py` inventory parser (Git blob `de8a0ef7b3a286f2a0baf79d9606187d428a75de`) on all three exact JSONs: schemas, digests, safe relative-path uniqueness and required runtime/artwork/notice pins passed; only sanitized candidate passes the install-origin exclusion gate. Recomputed all three comparisons, independently matching all report rows:

| Comparison | Added / removed / changed | Payload byte delta |
| --- | --- | ---: |
| r105 → new original (584 files, 59,703,066 bytes) | 0 / 0 / 6 | +3 |
| r105 → new derived (583 files, 59,702,858 bytes) | 0 / 1 / 5 | −205 |
| new original → new derived | 0 / 1 / 1 | −208 |

Five generated rows (main EXE, base_library.zip, fonttools, numpy and TNE RECORD) differ by hash; only direct_url.json grew 96→99 bytes before sanitization. Derivation removed the 99-byte origin, adjusted only the TNE RECORD by −109 bytes (508→507 rows), 582 original rows exact. No other additions/changes. **All 44 non-entry native rows** match the historical 45-entry native roster; all 95 reported notice rows and 10 actual parser pins are identical in all three inventories. All paths outside the six generated/local-origin changes match r105, not necessarily r109. The 45 reported PE observations correlate to exact inventory hashes: 42 x64 (including exact unchanged mixed-mode ClrLoader with COR flags 0), three PE32 IL AnyCPU COR flags 0x9; 27 Valid and 18 NotSigned, none invalid. The builder reported old and derived physical trees reverified; no independent access to those physical bytes by the remote reviewer.

The regenerated GUI x64/asInvoker EXE `d147ccaf634b9ae1549f023a3438bb66564e411993d20b331918cf1342f8dc22`, unchanged size 7,874,639, was reported unsigned and no private-path/direct_url literal detected. Original-freeze startup/close report has two WebView2 descendants, loopback-only listener, editor HTML and exit 0. `smoke.ps1` literally labels the scope Hosted Windows even when reused locally; the builder reports this run on the current private builder and r105 reported one descendant. This is scoped local unpackaged startup, not independently observed by reviewer, not a separate derived-tree launch (sanitization report says pending) or installed acceptance. Builder's changed ZIP/RECORD checks correlate to new exact inventory: 155 pyc, clean CRC/duplicate/unsafe/path scan; 749/1355/507 rows, no malformed/absolute/origin/private/local paths. Do not claim identical generated payload bytes, timestamps-only variation or independently tested behavior. Prior native/source/notices review may be reused for unchanged inputs; confirm the actual retained source/patch/notices access and servicing duties for the selected package before distribution.

**Next action after owner authorizes private pack:** use the retained exact sanitized `frozen/`, original venv Python, actual verified x64 MakeAppx from NuGet SDK BuildTools 10.0.28000.3231, current unchanged `pack_private.py` and actual repository `store_identity.json` (TNE 1.1.1.0 x64). Run Phase B command below substituting **only the newly selected digest above** for the historical r109 variable; absent disjoint work/evidence paths, `--confirm-partner-center-identity`, actual revalidation of physical tree and MakeAppx validation enabled. Expect 590 payload files (583 frozen, six logos derived from pinned original ICO, one manifest). Reconcile SDK-generated blockmap/content types and exact unpack/postflight, preserve unsigned MSIX privately. Return exact MSIX SHA-256/size, text `pack-result`/verification report and manifest; no binary upload or portal action. Stop if anything differs. Review exact new unsigned package before separately authorizing upload/certification and eventual private installed acceptance. No need for another freeze or repeating historical native diagnostics.

## 2026-12-23 — replacement freeze retained; comparison baseline recovered (r179)

**Actual new build; not yet an approved replacement pack digest.** The publisher reports the old 1.1.1.0 x64 unsigned MSIX is inaccessible from the current Windows builder/session. This is the concrete reason for a one-time private replacement build rather than another equivalent hosted run. The old package/inventory remains historical; do not claim lost or available without evidence.

Publisher-relayed local preflight and execution: exact r120 official VC143 VSIX SHA-256 and all three approved DLL hashes matched, Microsoft Authenticode valid. Used actual extracted REDIST root rather than `vswhere` discovery; no global installation. Official NuGet `Microsoft.Windows.SDK.BuildTools` 10.0.28000.3231 package author/repository signatures and x64 MakeAppx Microsoft Authenticode reported valid; package has no declared NuGet dependencies. MakeAppx not yet used to pack. Pinned upstream `bf42778b909861884142192a69e7a278b016a773`, Python 3.12.10 x64, PyInstaller 6.22.3, frozen build and pip check completed; **native startup/close smoke reported PASS** on current builder. No system protections changed; no installed consumer acceptance. Exact original tree revalidated and retained; documented separate sanitization removed 99-byte local direct_url.json and its single RECORD row (508→507); both private trees, packages, extracted tools and inventories retained. No MSIX created.

| Inventory | Files | Payload bytes | SHA-256 |
| --- | ---: | ---: | --- |
| Approved old private derived r109 | 583 | 59,619,926 | `02ce7bb435faa139181012f1fa05460e2a046c45f2ac911673a84d024866d63f` |
| New private sanitized, publisher report | 583 | 59,702,858 | `1448c9bd7dc60514fe8dd7d627fc2a8b83a1777d3b970a4d227b0847f94fd61c` |
| Exact recovered r105 hosted *unsanitized reference* | 584 | 59,703,063 | `14c5754c9441b3e626570121b99964bd4dbd9a70ec6065b3299b7004eb30c7aa` |

**Evidence recovery:** independently reacquired the [r105 artifact 17130195608](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/50080726924/artifacts/17130195608) before expiry (2026-12-24 14:53 UTC): 226,420-byte ZIP SHA-256 `45e3e0138ee599d61c879b00b5b0c351c77212df3056d274aa3cb1c7de9ae87c`, all 70 member CRCs verified, text evidence only. Preserved the exact 111,864-byte CRLF [historical r105 frozen inventory](evidence/tne-r105-frozen-inventory.json) as a raw Git blob `3120496b0cc0f3a49fc7b343f1c080b521f3b28f`; 584 unique safe relative paths, three-field schema (bytes/path/sha256), known SHA-256 above. Use raw blob bytes if checkout normalizes CRLF (e.g. Python subprocess `git show` captured as bytes). This is **not the original r109 derived-inventory.json**: that old file is unavailable to the current session and was not recovered. Do not fabricate its rows from aggregate counts or infer byte equality. r105 is a previously validated independent source/recipe/native/notices reference; r106/r109 below document the actual old local differential and derivation. The new total is only 205 bytes below the unsanitized r105 total; this arithmetic is not an explanation of file changes.

**Next (no rebuild):** compare the new retained *original and sanitized* inventories by complete path/size/hash rows against the recovered exact r105 reference; verify their own digests and actual private trees, all 44 non-entry native references, all required exact pins/notice bytes and package/tool/source closure; classify every new/missing/changed row, reconcile the expected direct_url removal/RECORD derivation, review regenerated main EXE/base_library.zip/RECORD and archive content/privacy (not just equal sizes), and identify any differences beyond historical r101/r105/r106 variation. Use prior r106 LF/CRLF evidence only when the actual bytes normalize to a verified reference. Retain the r105 artifact privately plus candidate-specific inputs/materials; check actual applicable notices/source/servicing obligations remain satisfied before any distribution. Report sanitized JSON inventories, complete delta and exact native smoke/gate results for reviewer selection; no raw origin URLs, private paths or binary upload. If r109 original later becomes available, it can provide a direct comparison, but do not require it solely to proceed when the actual new candidate and verified historical reference can be reviewed. Any unexplained content/hash or native/license delta blocks the affected route; do not adopt the fresh digest automatically. After bounded review, separately authorize Phase B for the selected exact retained derived inventory using the verified actual MakeAppx, then verify actual unsigned MSIX. No packaging, portal upload, certification, signing, install or publication authorized merely by this report.

## Current status: preserve the retained candidate (r120)

Phase B is complete for static private inspection only: [verifier correction PR #40](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/40) merged as `88b96c90e695ce8f6404ad6b16b59e2edcd7d1b4`. The retained unsigned MSIX is 26,802,443 bytes, SHA-256 `4fb777b853426e4dabc4ce1cd163b1f453cbb69bd1609b526c69b41830bea133`; its 590 content names, sizes/hashes and SDK metadata were verified, and a separate MakeAppx unpack agreed. The approved derived inventory remains `02ce7bb435faa139181012f1fa05460e2a046c45f2ac911673a84d024866d63f`. Preserve the exact binary and both private trees; do not rebuild or repeat packing to obtain equivalent evidence. The following phase instructions are historical handoffs, not authorization to repeat them. Actual candidate startup, signing/test route, installed acceptance, WACK, servicing and redistribution remain pending.

**r119 signing constraint:** the publisher will not pay for any signing certificate or service. The [Store signing FAQ](https://learn.microsoft.com/en-us/windows/apps/publish/faq/get-started-with-the-microsoft-store) and [MSIX signing guide](https://learn.microsoft.com/en-us/windows/msix/package/sign-msix-package-guide) explicitly provide Store signing after certification without a publisher-purchased CA certificate. Preserve the exact unsigned MSIX. Local free development certificates only work on a permitted test device with applicable trust/policy; do not create or trust one on the personal PC, or change Windows protection. Prefer the already demonstrated staged Store-signed private-audience route if a separately authorized compatible disposable environment is unavailable, but only after rights/servicing review and separate explicit certification/distribution authorization. Local WACK is described as optional/deprecated in the [MSIX packaging guide](https://learn.microsoft.com/en-us/windows/msix/package/packaging-uwp-apps#validate-your-app-package-locally), while the readiness checklist recommends it; record actual PASS/FAIL/NOT TESTED and do not infer acceptance or exemption. The [specific TNE installed acceptance oracle](FUNCTIONAL_ACCEPTANCE.md#tensor-network-editor-r119-planned-installed-acceptance-not-yet-executed) is now prepared (100 vs 147 manual MAC, partial 30, no optional backend execution). It is not executed, not a replacement for the existing verified source/native evidence or approval to test. No new local acquisition, signing, install or submission.

## Exact Community 2022 reference matched (r120)

**Publisher-reported local comparison, independently reconciled against the previously pinned textual hashes; the reviewer did not receive/re-download the binary or VSIX.** In the retained official Community Current 17.14.38010.16 catalog, the component `Microsoft.VisualStudio.Component.VC.Tools.x86.x64` includes `Microsoft.VisualStudio.PackageGroup.VC.Tools.x86`, which depends on `Microsoft.VisualCpp.CRT.Redist.X64`, which depends on the VSIX `Microsoft.VC.14.44.17.14.CRT.Redist.X64.base`, version 14.44.35211. The [official payload](https://download.visualstudio.microsoft.com/download/pr/45d3b8dd-bced-4b37-9974-142f748d710c/4aaf54db0bfc9435f7c3660e1a00237a4b556042bfeea64bde44c2e0194e6ee5/Microsoft.VC.14.44.17.14.CRT.Redist.X64.base.vsix) has observed SHA-256 `4aaf54db0bfc9435f7c3660e1a00237a4b556042bfeea64bde44c2e0194e6ee5`, matching the official catalog. Declared size 3,236,248 bytes, actual 3,224,191 bytes (difference 12,057); not silently equated, exact SHA match reported. The three release app-local members in `Contents/VC/Redist/MSVC/14.44.35112/x64/Microsoft.VC143.CRT/` are:

| Member | Bytes | SHA-256 | Match with retained candidate record |
| --- | ---: | --- | --- |
| `msvcp140.dll` | 557,728 | `0f885b509a685d2bbfa652fed26b5fb31d88fbdab0a978c641d1c7b8aa460aa9` | Exact |
| `vcruntime140.dll` | 124,544 | `d5e4d9a3e835fa679450145d6a7d94e36573a509317111904d9b3712c30d9066` | Exact |
| `vcruntime140_1.dll` | 49,792 | `1f2d41c4aa5db0bc33ebf7b66d72943a817d7ce6cbe880502a9403823633093f` | Exact |

Publisher reports all three PE x64 (0x8664), file and product version 14.44.35211.0, Authenticode valid Microsoft Windows, and exact size/hash matches with r118. Inspection was passive ZIP extraction only; no VSIX/content executed, no candidate/system/repository modification. **The bounded exact reference comparison is complete.** The original candidate has not been re-sourced or changed; these same bytes now also have an identified official Community REDIST reference, with a precise catalog dependency relationship. Do not repeat the acquisition or require a rebuild merely to move identical bytes from one source to another.

**Scoped recommendation for the actual candidate, not legal clearance:** the publisher has confirmed individual development and valid Community 2022 licensing; the official [2022 REDIST list](https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution) and [C++ redistribution guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) authorize unmodified listed runtime files with the program subject to applicable license terms. The verified official matching REDIST source closes the technical origin/serviced-reference gap; still apply edition/accepted license conditions including downstream terms and non-preview restriction. The [lifecycle FAQ](https://learn.microsoft.com/en-us/lifecycle/faq/visual-c-faq) identifies 14.44.35211 / 17.14 through January 13, 2032, conditional on latest serviced releases; matching this catalog establishes the as-of 2026-12-17 reference, not indefinite security or support. The exact candidate carries app-local copies, so document maintainer monitoring before each submission and on security/servicing announcements, then review changed bytes, select new inventory, repackage and exercise native/installed acceptance if updates become necessary. No speculative CRT migration/rebuild. Keep r79/r87 Win32-vs-Desktop-Bridge interpretation as conditional, not a binding exemption. See [submission preparation](TNE_SUBMISSION_PREPARATION.md) for additional terms, scope and remaining decisions; do not assume MIT covers Microsoft runtime code or that certification proves rights.

### Read-only redistribution and servicing follow-up

Historical context before the r120 exact binary match; see the r120 record above for the current technical disposition.

The comparison described as pending below is now completed as recorded in r120 above; retain earlier steps as provenance, not instructions to rerun.

- **r119 report on r118 authorized acquisition (publisher/Luna, 2026-12-17):** the public [Community 2022 license DOCX](https://visualstudio.microsoft.com/wp-content/uploads/2026/07/Visual-Studio-2022-Community-License-EN-3-1.docx) was obtained (62,859 bytes, SHA-256 `41a207b10c8ab91d0d2f10a854715f73dca54509581692d2fe179aa3ffcb8540`). Reported clauses limit distributable code to listed object code, require protective downstream terms, exclude preview/pre-release/beta, and distinguish individual and organizational eligibility. This is the publisher's report, not independent retrieval of the DOCX or a determination of applicable accepted terms. Assess downstream terms in the actual license and Store distribution context; no legal clearance.
- **Official channel/catalog inspected (reported, not independently downloaded):** Current 17 channel manifest 91,703 bytes, SHA-256 `14ccdd4929aa08b2a381f35cb19b2fd65242db2fa2a7dd387c595b817a7ed99b`; Community 17.14.38010.16 `VisualStudio.vsman` 17,957,851 bytes, SHA-256 `bd78f6c7cb9edc1e9247ef071a42c47fb0a5fe5c5636a118744c8388d801dae1`. Two VSIX payloads matched the official catalog hashes, despite observed vs declared size discrepancies: `Microsoft.VisualCpp.CRT.Redist.X64.vsix` 50,781,991 bytes, SHA-256 `bc8b4d333d5dc4df2ce4e391b350136acc1b03ce45ab355c6cc02e0880666dc1` contains an installer, not loose DLLs; `Microsoft.VisualCpp.Tools.HostX64.TargetX64.vsix` 10,989 bytes, SHA-256 `fe796f7def7a8054f6ea1b7c476aa5be7c5cbc5b6d0a282e30427a0e3ab44eeb` contains metadata/auxiliary files only. No installer ran; no reference loose DLLs obtained. Do not equate the installer/catalog hash with member DLL hashes or infer that no other catalog payload exists. Preserve size discrepancy in evidence.
- **Next bounded reference step (not executed):** inspect the already retained official catalog for versioned `CRT.Redist.X64.base` VSIX payloads (including possible `Microsoft.VC.14.44.CRT.Redist.X64.base` or variant) and actual dependency reachability from the Community 17.14 package selection. The identifier pattern is a discovery lead from public third-party examples, not an authoritative catalog result. Do not use third-party scripts or binary downloads. Only if the actual official catalog establishes a relevant payload, acquire it separately from Microsoft, verify catalog hash/observed size and inspect it as ZIP without execution; compare exactly the three release app-local members, never debug/nonredist, by SHA-256, bytes, PE, versions and Authenticode. Otherwise stop and report; consider separately agreed eligible disposable environment. No unchanged acquisition rerun and no new candidate is approved.

- **r118 publisher eligibility and bounded authorization:** the publisher confirms a valid Visual Studio Community 2022 license. The 2022 Distributable List names Community 2022; this gives a potential eligible route, not evidence that the actual license clauses, specific origin/conditions or third-party rights have been cleared. The official [Community 2022 license page](https://visualstudio.microsoft.com/license-terms/vs2022-ga-community/) links the public DOCX; the review tool retrieved the page but could not read the DOCX. The public document has now been obtained and summarized by Luna as recorded above; its effective application and full conditions remain for review. Effective terms applicable to the use must be established separately.
- **r118 comparison route:** the official [2022 Current Channel history](https://learn.microsoft.com/en-us/visualstudio/releases/2022/release-history#evergreen-bootstrappers) lists Community 17.14 evergreen (latest servicing release), whereas fixed 17.14.47 build 17.14.38010.16 is listed for Build Tools/Professional/Enterprise. [Community component inventory](https://learn.microsoft.com/en-us/visualstudio/install/workload-component-id-vs-community?view=vs-2022) includes `Microsoft.VisualStudio.Component.VC.Redist.14.Latest`; do not assume it alone contains the app-local files. Prefer official authenticated catalog/package download and passive inspection with existing tools, or an already eligible reference. A documented [offline layout](https://learn.microsoft.com/en-us/visualstudio/install/create-an-offline-installation-of-visual-studio) is a separate download cache, but the bootstrapper is executable and the documentation calls for administrator privileges. The publisher authorizes only isolated acquisition and verification, not installation, existing installer update, elevation that changes the system, certificate installation, protection changes or candidate modifications. If those boundaries cannot be guaranteed or the reference cannot be sourced from the actual current Community 2022 catalog, stop and report. Never silently substitute the latest 18.x or a redistributable installer for the actual app-local x64 17.14 files. The original authorized acquisition has now been reported above; the remaining exact reference step is separate.
- **Exact comparison acceptance:** record resolved product/channel/catalog and servicing release (17.14.47 as of 2026-12-17, or an explicitly recorded later current 17.14 release), official package URL and SHA-256, app-local REDIST member paths, file/product versions, x64 identity and Authenticode status/signer for `msvcp140.dll`, `vcruntime140.dll`, `vcruntime140_1.dll`. Compare with the pinned SHA-256 values `0f885b509a685d2bbfa652fed26b5fb31d88fbdab0a978c641d1c7b8aa460aa9`, `d5e4d9a3e835fa679450145d6a7d94e36573a509317111904d9b3712c30d9066`, `1f2d41c4aa5db0bc33ebf7b66d72943a817d7ce6cbe880502a9403823633093f`, respectively. Compare report only; if mismatch, preserve all candidate bytes and propose a separate reviewed serviced-runtime decision, not a substitution. Keep binaries and paths private; return sanitized text evidence and public license document if obtainable.

- **r116 continuation:** [Signed GCC source and target notices](../preflight/TensorNetworkEditorMSIX/OPENBLAS_SOURCE_REVIEW.md#target-runtime-notices-and-signed-source-retention-r116) record the publisher's completed source retrieval, matching checksum and GPG signature, absence of target package notices and limits of the exact linker evidence. The archive and source retention tasks are no longer pending; no same-evidence repetition is needed. The remaining exception/source-obligation assessment is conditional, not distribution approval.
- **VC143 origin (publisher report):** all three pinned x64 DLLs (`msvcp140.dll`, `vcruntime140.dll`, `vcruntime140_1.dll`) match the original local unmodified REDIST 14.44.35112 tree from Visual Studio Build Tools 2022 17.14.37, product version 14.44.35211.0, valid Authenticode. This identifies source bytes and installed edition, not permission or latest-service equivalence.
- **Actual Build Tools product license pointer (r117, independently read-only):** the local cached product manifest `Microsoft.VisualStudio.Product.BuildTools,version=17.14.37516.0/_package.json` (SHA-256 `ac768af58156ed74b21cf52e7b1e9a11098bc8c4646f19ee75cea836549d849f`) identifies [Microsoft license URL LinkId 2179911](https://go.microsoft.com/fwlink/?LinkId=2179911) in all localized resources. This is the actual product metadata, not the unrelated Diagnostic Build Tools document. The web fetch failed and local HTTPS was denied by the environment; no actual clause or effective acceptance was retrieved. `vswhere` reports a complete VS Build Tools 2022 17.14.37516.0 and VS Community from the 18.x generation, not a local Community 2022 installation. Installation is not itself proof of licensing entitlement.
- The [2022 Distributable List](https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution) explicitly names Enterprise, Professional and Community 2022. The [2026 list](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution) also names Build Tools for that generation; do not apply it retroactively. [Microsoft licensing guidance](https://www.microsoft.com/licensing/guidance/Visual-Studio) discusses Build Tools use as supplemental to a Visual Studio license and a narrowly scoped open-source dependency build exception. [Microsoft C++ deployment guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files) separately conditions redistributing individual CRTs/packages on applicable Visual Studio licensing. Build permission and redistributable DLL permission are different. Do not infer either entitlement or prohibition for this publisher from installation, signatures or the REDIST list alone. Confirm applicable accepted 2022 terms or a separately eligible runtime/product route and publisher eligibility/restrictions privately; no account details or product keys.
- Current [17.14 release notes](https://learn.microsoft.com/en-us/visualstudio/releases/2022/release-notes#version-171447) now list 17.14.47 (2026-12-14), newer than the earlier .44 observation. This is a Visual Studio service version, not a claimed DLL product version or hash. The [official fixed-version release history](https://learn.microsoft.com/en-us/visualstudio/releases/2022/release-history#fixed-version-bootstrappers) lists Build Tools 17.14.47 build 17.14.38010.16. Obtain only official current 17.14 x64 REDIST reference bytes through an eligible installation or, after separate agreement if execution is needed, a new isolated download-only layout; compare three actual hashes/product versions/signatures and verify current applicable support/OS baseline. Do not update the existing Build Tools environment or run an installer without approval; no changed candidate digest is preapproved. If the bytes differ, record it for the separate serviced-runtime decision, not an automatic replacement.


- [OpenBLAS source review, r115](../preflight/TensorNetworkEditorMSIX/OPENBLAS_SOURCE_REVIEW.md#historical-archive-evidence-and-recipe-validation-r115): the publisher reports exact historical 7z archive/package records identifying both UCRT64 GCC and Fortran as 10.3.0-9804. Reviewer independently checked all 27 recipe source files (26 patches plus gdbinit): 27/27 Git identities, 23/23 declared SHA-256, four additional hashes recorded. Chronology strongly corroborates the immutable candidate recipe, not an attested build commit. Do not repeat this archive download. The MSYS gcc-libs 11.2.0-3 notice is not the UCRT64 target notice. The target notice inspection and GNU source/signature retention have now been reported in r116 above. Verify the retained final candidate notices without changing the existing private package. The successful upstream map gate supports absence of linked libquadmath but actual map/log is unavailable. Record the residual limits and the scoped exception decision independently of package signing or distribution.
- The [Visual Studio 2022 REDIST list](https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution) includes unmodified files from the designated REDIST tree (excluding nonredistributable debug directories), conditioned on the applicable valid license. The previous r101/r106 signature and byte evidence for the three exact original x64 CRTs is relevant, not proof of actual license entitlement or all distribution conditions. Confirm the originating installed Visual Studio edition/license and its redistribution terms privately; use the existing conditional assessment of the `win32App`/`mediumIL` model without claiming an exemption from framework guidance.
- Microsoft's [C++ lifecycle FAQ](https://learn.microsoft.com/en-us/lifecycle/faq/visual-c-faq) identifies V143 14.44.35211 / VS 2022 17.14 as a supported baseline through January 13, 2032 **only while on the latest serviced release of that baseline**. This accords with the actual prior file version 14.44.35211.0 but does not independently confirm that the three pinned DLL bytes are the latest serviced builds. Compare against the current supported 17.14 source/version/security guidance before release. Microsoft's [deployment guidance](https://learn.microsoft.com/en-us/cpp/windows/choosing-a-deployment-method) permits local deployment subject to terms but discourages it because normal centralized runtime servicing does not maintain those app-local copies. If retained for Store release, document the publisher's monitoring, patch/version review, repack, native/installed regression testing and timely package update responsibility. Do not silently substitute CRT bytes: an actual changed candidate requires a new inventory, explicit reviewed digest and revalidation.
- These are evidence and decision tasks, not authorization to install or change tools, Windows protections, runtime or Store settings. The previous exact MSIX remains static/private and unsigned until separately approved steps.

## Why a private persistent builder is now appropriate

The [r105 hosted run](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/50080726924) passed the same normalized freeze/signature/native-startup gates but refused to package because the total inventory SHA-256 differed from the independently reviewed r101 digest. The exact textual inventories were downloaded and compared (not the executables). Both contain 584 files, 59,703,063 bytes, 45 native binaries; 579 file rows match byte-for-byte, no added/removed files, and no length changes. Changed rows:

| File | r101 SHA-256 | r105 SHA-256 |
| --- | --- | --- |
| TensorNetworkEditor.exe | `c16773a0d5e333014b8ad75ef5d754ffbd541fee9d4d29fa8c01c1518de96169` | `659d0ea12a7853222a55e917a2ec3b300f18caa95938251a65dcc46cf4687991` |
| _internal/base_library.zip | `9b8497f6911bcba380bb05127615aa1ac242fba3ce7fcffa3429f5bb2edae61d` | `ca0f1bb95c36d71d7e73f2d03045f60ce94e98775b9d1e03d637ff1b78dce124` |
| _internal/fonttools-4.69.1.dist-info/RECORD | `c26bb83b7e70e1285d1f4f53306ad92382cc64db0ce1343efb48cbd2d2e2683d` | `e63a6f1daad3dff0f1db862cda64aea31919662c321891e6f316144cbbadead3` |
| _internal/numpy-2.5.5.dist-info/RECORD | `493511a59e4441b74133f1443cf3480e5ef96e655d5abd7bb3a5c169a82138a1` | `2a9d9db0a36ba64cc9679949caa0cb61c08b66b0e1f720cbd088361be26e56f9` |
| _internal/tensor_network_editor-1.1.1.dist-info/RECORD | `a0adb0b5f55b2b37807bff00f9bb58a2eeb48eb51db15085c16d4846a3fe8baa` | `b44e4cc319409186726d409298be3e7f0f0635d6d90199926371024ac9b4f0bf` |

This is consistent with the previously non-byte-reproducible freeze/install metadata process, but the changed executable/archive bytes were not independently inspected, so do not claim only timestamps or an approved exact package. The r105 inventory SHA-256 is `14c5754c9441b3e626570121b99964bd4dbd9a70ec6065b3299b7004eb30c7aa`; r101 is `afc3ff80b3dd6559cf186bb2cc8bb6db98ae7e0474ee389db1d8d6a77285b1f5`. The r105 text-only artifact was archived privately; the hosted binary directory is not available. Do not substitute the fresh inventory digest into the packaging command before review, disable exact pins, upload a private binary or repeatedly run equivalent hosted builds.

## Phase A: build and keep an exact private freeze for review

1. On Windows, use a fresh private working tree at the merged r105 recipe commit `2a766c148c308597f820003a9f4bcd1db21e43fe` (or its documented unchanged recipe successor). Check existing user changes; do not overwrite or reset existing work. Read AGENTS.md, BUILD.md, the checkpoint and [normal freeze recipe](../release/TensorNetworkEditor/README.md).
2. Preflight genuine x64 CPython 3.12.10, Git, Windows SDK x64 MakeAppx, the stable Visual Studio VC143 REDIST directory `14.44.35112\x64\Microsoft.VC143.CRT` and independently serviced WebView2 Evergreen. Verify the pinned REDIST hashes/signatures and licensing eligibility from the current gates. Do not silently install/upgrade tools, substitute unexpected versions or weaken protections. If blocked, record the exact missing item.
3. Reuse the exact commands in [targeted workflow](../.github/workflows/tne-release-preparation.yml), at the pinned recipe commit: prepare a fresh upstream checkout at its specified source pin and Python venv; resolve constrained desktop-only dependencies, capture runtime wheel and license evidence, freeze the normal windowed EXE, fetch the exact reference SDK/OpenBLAS inputs and normalize using the gated native scripts, finish notices and inventory, run native startup/close and final signatures. The workflow paths are relative to the hub root; retain the resulting `.work/tne-release/dist/TensorNetworkEditor` and matching `.work/tne-release-evidence` together in this private workspace. Do not run the hosted-only r101 digest attempt or artifact upload steps locally. Do not install heavy optional tensor libraries or modify the source pin.
4. Calculate the SHA-256 of the actual `frozen-inventory.json`; compare its complete name/size/hash rows against the r105 (and r101 where available) text evidence. Confirm exact native/artwork/notice pins and baseline counts, investigate every changed row, inspect generated EXE/archive/RECORD provenance, record the actual Python/PyInstaller/toolset/runtime closure, native smoke and signature evidence. Preserve the exact build rather than rebuilding after this review. A change to native pins, licensing scope, dependencies or actual payload must stop for review. Send **only text evidence** (inventory, digest, diff, actual outcomes, no executable/MSIX, private paths or personal data) to the publisher/reviewer. Stop at this gate until the exact new inventory is reviewed; no placeholder identity or automatic digest adoption.

## Phase A review (r106, 2026-12-17): private candidate retained, not approved for packing

The publisher provided the completed private Windows build report and three **text-only** evidence files. Build recipe `2a766c148c308597f820003a9f4bcd1db21e43fe`, upstream source `bf42778b909861884142192a69e7a278b016a773`, CPython 3.12.10 x64 and PyInstaller 6.22.3; successful pip check, native normalization and signature checks are reported by the builder. The exact local freeze remains private. The startup attempt was blocked by Windows Application Control; no protection was changed, no MSIX, signing, submission or distribution.

Independently checked the attached inventory and all diff rows against the retained r105 evidence archive (SHA-256 `45e3e0138ee599d61c879b00b5b0c351c77212df3056d274aa3cb1c7de9ae87c`). The private inventory itself has SHA-256 `c17b53049c8fef50ec47634910649f59276e2daa27b883afc39a1120e956567b`; **review target, not a selected pack digest**. 584 unique paths, 59,620,143 bytes, no added/removed paths, 247 exact and 337 differing records. All diff rows' old/new sizes and hashes and total delta match the two inventories. All 10 exact `prepare_msix.py` pins match, including the two pinned notices. 44/45 native files match exactly; only the 7,874,639-byte main EXE differs, SHA-256 `732fcdf8ae45a21b4ade608493f540cfcd47321b9f25192e383834172680a943`. The builder's local LF-to-CRLF hash test matched 331 of the 337 changes; their size differences agree with the reported newline counts. Independently verified all seven differing license/notice files against the archived r105 notice bytes after CRLF-to-LF conversion. Do not equate reported text normalization with independent examination of the entire private byte tree.

The six exceptions are `_internal/base_library.zip`, fonttools, NumPy and TNE `RECORD`, TNE `direct_url.json`, and the main EXE. The private payload is slightly smaller (82,920 bytes). Five of these paths also differed between independently created r101 and r105 freezes. No claim that these differences are solely nondeterministic timestamps or that the exact executable has passed smoke. The sixth, direct_url.json, can record an absolute local source path (not yet inspected); do not ship a private path or other sensitive build metadata.

### Phase A follow-up: read-only local evidence, before digest selection

- Preserve the exact existing closed freeze and its evidence. Verify the aggregate SHA-256 and file tree again, without rebuilding, changing line endings, installing anything, or copying the private binary elsewhere. Report actual build tool/runtime constraints and signature outcomes if not already retained.
- Parse the one packaged `*.dist-info/direct_url.json` and report only whether the origin is a local file URL, whether the path is absolute or contains personal/local workspace information, whether credentials/query/fragment are present, and whether an editable install is indicated. Never send its raw URL or paths. If local or sensitive provenance is present, stop for review of a separately derived sanitized payload, preserving the original and the source pin evidence outside it; never rewrite or delete files in this frozen original. Check the three changed RECORDs for parse validity, row counts, unexpected path types/escaping and local/private metadata; distinguish standard relative installed paths/launcher entries from private absolute paths. RECORD hashes describe installed distributions, not proof of frozen payload equality, especially after documented NumPy PE edits.
- Inspect base_library.zip read-only: entry count, duplicate/unsafe paths, CRC test, names and expected CPython/PyInstaller bootstrap scope. Compare against the local build's retained inputs or evidence where available, not an imaginary r105 executable/ZIP (the reference archive contains text only). Report whether unexpected executable/content or sensitive path metadata was detected. Review main EXE provenance against the pinned source/recipe, embedded resources and existing build reports; do not infer identical behavior from same size. If possible, retain the actual smoke block error and correlated CodeIntegrity events 3077/3089 with private paths and unrelated event data redacted; see [Microsoft App Control troubleshooting](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/appcontrol-debugging-and-troubleshooting). Do not weaken Windows protection, trust policy, reputation controls, signing requirements or user-device settings.
- Report sanitized results only. Review any proposed derived payload and its fresh inventory/digest separately; same-tree revalidation required. A static privately packed unsigned candidate may be separately authorized with the exact startup gate explicitly pending under a documented staged acceptance plan; no installed or distribution acceptance is implied. Test a separately signed derived copy under existing authorized policy on a disposable Windows environment, or arrange a separate Store-signed private test only after applicable gates/authorization. Hosted r105 smoke does not substitute for the private candidate.

## Phase A sanitization (r108): private origin confirmed; derive, do not pack

The publisher's local read-only follow-up reports exact revalidation of all 584 original files and inventory digest `c17b53049c8fef50ec47634910649f59276e2daa27b883afc39a1120e956567b`. The sole TNE direct_url.json is valid, non-editable, a local absolute file URL containing private workspace/personal information, without credentials, query or fragment. **Original tree is ineligible for packaging.** The three RECORD files parse correctly (fonttools 749, NumPy 1,355, TNE 508 rows), no malformed/duplicated rows, private paths or unexpected escapes reported; eight expected relative Scripts/share references. base_library.zip has 155 CPython-compatible .pyc entries, correct CRC, no duplicate/unsafe entry names and only standard-library top-level modules, no reported absolute/private code filenames. The x64 EXE has the retained exact hash/size, pinned clean source and build recipe/TOC evidence, asInvoker manifest and NotSigned status. CodeIntegrity event 3077 matches the EXE/hash; no correlated 3089 found in the checked ten-second window. These are local builder observations, not independently reproduced on the private physical tree. No protection changed or package created.

Use the new [sanitization helper](../preflight/TensorNetworkEditorMSIX/sanitize_private_freeze.py) in a **separate checkout of the current reviewed hub recipe**, not by resetting or editing the original pinned build checkout or its venv. Keep the 584-file original frozen tree and text evidence intact. This is a deliberately narrow derivation for the exact non-editable local Windows file-URL case, not a generic scrubber. Preserve the actual install provenance and upstream pin in private evidence; never invent a replacement URL or edit installed Python metadata. See [Python direct URL origin](https://packaging.python.org/en/latest/specifications/direct-url/) and [installed project RECORD](https://packaging.python.org/en/latest/specifications/recording-installed-projects/). The output is a frozen app payload, not a republished Python wheel or modified installation.

Use the existing pinned Python 3.12.10 venv executable (with Pillow) and the actual paths to the original closed tree/inventory. Choose an absent work directory with existing parent, outside the original tree and inventory. With the new helper checkout as current directory:

```powershell
$OriginalInventoryDigest = 'c17b53049c8fef50ec47634910649f59276e2daa27b883afc39a1120e956567b'
& $OriginalVenvPython preflight/TensorNetworkEditorMSIX/sanitize_private_freeze.py `
  --frozen $OriginalFrozen --inventory $OriginalInventory `
  --inventory-sha256 $OriginalInventoryDigest --work $AbsentDerivedWork
```

The helper verifies the full original tree, exact inventory/pins and expected single metadata path. It validates the local non-editable origin and the exact installed RECORD row including SHA-256 and length against its actual bytes, removes **only that row** preserving other CSV bytes, and never copies direct_url.json to the new tree. It copies only inventoried files, with no executable/native, notice or source changes. It rechecks both trees and original inventory; generates `frozen/`, `derived-inventory.json` and `sanitization.json` under the new private work directory. On any failure, preserve both workspaces, stop and report sanitized diagnosis; never repair or pack a partial derivation. Do not automatically retry with loosened checks or a fabricated RECORD row.

Expected result: 583 files (582 original rows exact, one absent direct_url.json, one modified TNE RECORD from 508 to 507 rows); all 45 native files, all ten static pins and all other original file hashes unchanged. The actual byte count and new digest are to be measured, not guessed. The new pack/stage gate rejects any direct_url.json rather than permitting an old digest with private install provenance. The old hosted r101 attempt does not authorize an unsanitized freeze even if a future run reproduced that digest. No equivalent hosted rebuild is needed.

Report only the two new text files, no raw origin, original local path, executable or binary archive. Also confirm there is no explicit application-runtime use of direct_url.json in the pinned app/launcher source (report only presence/absence). No smoke pass is inferred from unchanged native hashes. Stop at new inventory review before Phase B. Exact-candidate smoke remains pending due to existing Windows protection, and any staged test/private MSIX decision is separate.

## Phase A derived-inventory review (r109): selected for private unsigned pack only

Sanitization [PR #37](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/37) merged as `3d913d7dc3176e16e9468a7b0aebe67a623f2d91` after [Windows recipe CI 50104884205](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/50104884205) passed all 16 tests (synthetic derivation, exact byte preservation, invalid input refusal, stage/pack privacy gate, actual pinned icon and genuine identity). Publisher reports successful private use of that exact helper with original closed freeze/venv intact; no rebuild, MSIX, signing or policy changes.

Independently checked the two supplied text files against the preserved original inventory and exact current parser: original SHA-256 `c17b53049c8fef50ec47634910649f59276e2daa27b883afc39a1120e956567b`, new canonical LF inventory SHA-256 `02ce7bb435faa139181012f1fa05460e2a046c45f2ac911673a84d024866d63f`, 583 files, 59,619,926 bytes. Exactly 582 file rows unchanged, no added paths, removed 107-byte sole direct_url.json, only TNE RECORD changed from 53,696 to 53,586 bytes (exact 110-byte standard CRLF origin row calculated from original origin hash and size; builder reported 508 to 507 CSV rows). The before/after hashes and byte counts in sanitization.json match both inventories. All 45 original native rows (including the EXE) and all ten exact stage pins match, and the new origin gate passes. The report states both physical trees verified locally; this separate review verifies the text evidence, not the physical trees directly. The pinned upstream [optional CLI logging diagnostic](https://github.com/DOKOS-TAYOS/Tensor-Network-Editor/blob/bf42778b909861884142192a69e7a278b016a773/src/tensor_network_editor/internal/cli/_logging.py) returns None both when direct_url.json is absent and when the installation is not editable. The normal Windows [launcher](../release/TensorNetworkEditor/main.py) does not call that CLI diagnostic. No functionality claim without execution.

**Reviewer selects only the derived digest above for Phase B private unsigned static packing.** The original digest remains prohibited. This is a staged acceptance plan: startup remains NOT TESTED for the derived candidate (original attempt blocked by Windows App Control; no protection changes). Do not sign, install, upload, submit, distribute or declare legal/consumer acceptance based on this decision.

Use the same closed `frozen/` and `derived-inventory.json` in the private derivation workspace, the original venv Python and reviewed actual SDK x64 MakeAppx. Use the current helper checkout at `3d913d7` or later unchanged pack recipe, and the recorded exact identity file, not a substitute. Choose an absent work directory and a separate absent text evidence destination outside that binary workspace:

```powershell
$ReviewedDerivedDigest = '02ce7bb435faa139181012f1fa05460e2a046c45f2ac911673a84d024866d63f'
& $OriginalVenvPython preflight/TensorNetworkEditorMSIX/pack_private.py `
  --frozen $DerivedFrozen --inventory $DerivedInventory `
  --inventory-sha256 $ReviewedDerivedDigest `
  --identity preflight/TensorNetworkEditorMSIX/store_identity.json `
  --work $AbsentPackWork --makeappx $ActualX64MakeAppx `
  --evidence $AbsentPackEvidence --confirm-partner-center-identity
```

Expect 590 staged/packaged payload entries (583 reviewed freeze files, six original-artwork logos and one manifest), plus only the SDK-generated blockmap and content types. Report actual unsigned MSIX hash/size, pack result text JSON and exact manifest XML only; keep binary privately. Stop on any failure, unexpected entries or mismatched hash. Independently review package evidence before any next action. Signing/installed test routes in Phase B below and the [Partner Center guide](PARTNER_CENTER_GUIDE.md) still require separate applicable approvals and rights/servicing review. No equivalence to historical hosted smoke.

## Phase B: pack the reviewed exact private tree

When the reviewer explicitly selects the digest from the same closed private freeze and confirms applicable preparation gates, run [pack_private.py](../preflight/TensorNetworkEditorMSIX/pack_private.py) as documented in [private staging](../preflight/TensorNetworkEditorMSIX/README.md) using the existing venv Python, exact confirmed identity file, the selected digest, actual SDK MakeAppx path, and an absent separate private workspace and text-evidence path. No MakeAppx validation-disable flag. Report unsigned MSIX hash/size, exact manifest and payload verification; retain candidate privately. Do not assume a successful MakeAppx or ZIP integrity check establishes rights, WACK, installed functional acceptance or Store certification. For signing/install/WACK and consumer tests, obtain the separate agreed test procedure; never disable host security and never send a Store submission or distribute the binary without authorization. The remaining GCC source/exception, REDIST rights and servicing review remains open.
