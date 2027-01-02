# Message Extraction Pipeline: dormant Windows preflight

**Current integration checkpoint (2026-12-24):** [Current pins, native CI evidence, standard-user Windows acceptance and remaining gates](INTEGRATION_CHECKPOINT.md). This supersedes older operational next steps, not the historical receipts. Do not run the old diagnostic recipe as acceptance of the current draft.

**Policy decision update:** [First-edition policy decision and activation gates](RELEASE_POLICY_DECISION.md) (2026-12-24). Proposed local-first public scope and independent connector/recipient gates; no legal clearance or implementation. Preserve historical test evidence.

Status, 2026-12-22: the maintainer reports successful private Windows one-folder validation of the exact diagnostic input. Local Codex later verified all retained payload/wheel bytes, and the coordinator independently reconciled the three reports; see [Windows diagnostic receipt](WINDOWS_DIAGNOSTIC.md) and [release-oriented review](RELEASE_REVIEW.md). [Upstream PR #49](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/pull/49) is unmerged. [source_pin.json](source_pin.json) pins its exact reviewed test input, not a released version. Do not turn this into an active Store build until upstream integration and release gates are satisfied. No Partner Center product identity or manifest has been assigned here.

The canonical MIT application remains [message-extraction-pipeline](https://github.com/DOKOS-TAYOS/message-extraction-pipeline), including its desktop UI, settings, provider adapters and AI logic. This folder contains only the distribution entry/layout and diagnostic procedure. No maintainer-operated API, service, tunnel, account or model weights, paid test, third-party credentials, bundled optional audio runtime, installer, signing or submission. Preserve the existing TransTools, TNE and published app pipelines; no workflow depends on this preflight.

## First private Windows diagnostic (completed for the reported input; reference procedure)

Use a disposable standard-user Windows x64 environment, clean inputs and a new private workspace. Check the upstream [desktop contract](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/6d3a7bbec274a7387b9f2326e51d3e0ddfb9680b/docs/DESKTOP_DISTRIBUTION.md) and its model-preservation gate before release. Python 3.12.10 and PyInstaller 6.22.3 are the diagnostic baseline reported successful for this exact input, not a production or licensing approval. Do not silently downgrade/update or bypass TLS, installation policy or anti-malware. This sequence requires locally available trusted Git and CPython. It downloads only dependencies and source, not a model or API calls. Keep the hub checkout and all build/environment directories separate from the source.

In PowerShell, from the hub checkout, choose an unused workspace you own:

```powershell
$Hub = (Get-Location).Path
$Recipe = Join-Path $Hub "preflight\MessageExtractionPipelineMSIX"
$Pin = Get-Content (Join-Path $Recipe "source_pin.json") -Raw | ConvertFrom-Json
$Work = Join-Path $env:LOCALAPPDATA "MEP-Private-Preflight"
if (Test-Path $Work) { throw "Choose a fresh workspace" }
New-Item -ItemType Directory $Work | Out-Null
$Source = Join-Path $Work "source"
git init $Source
if ($LASTEXITCODE) { throw "Git init failed" }
git -C $Source config core.autocrlf false
git -C $Source remote add origin $Pin.repository
git -C $Source fetch --depth 1 origin $Pin.commit
if ($LASTEXITCODE) { throw "Pinned fetch failed" }
git -C $Source checkout --detach FETCH_HEAD
if ($LASTEXITCODE) { throw "Pinned checkout failed" }
$Py = (join-path $Work "build-venv\Scripts\python.exe")
py -3.12 -m venv (Join-Path $Work "build-venv")
if ($LASTEXITCODE) { throw "Venv failed" }
& $Py -c "import sys, platform, struct; assert sys.platform == 'win32' and platform.machine().lower() in ('amd64','x86_64') and struct.calcsize('P') == 8 and platform.python_version() == '3.12.10'"
if ($LASTEXITCODE) { throw "Wrong Python baseline" }
& $Py "$Recipe\freeze.py" plan --source $Source --output "$Work\freeze"
if ($LASTEXITCODE) { throw "Source validation failed" }
& $Py -m pip download --only-binary=:all: --dest "$Work\wheelhouse" -r "$Source\requirements.txt" -c "$Source\constraints.txt" "PyInstaller==$($Pin.freezer)"
if ($LASTEXITCODE) { throw "Wheel resolution failed" }
# Reuse the hub's existing generic recorder without changing the TT recipe.
& $Py "$Hub\preflight\TransToolsMSIX\record_wheelhouse.py" "$Work\wheelhouse" "$Source\requirements.txt" "$Work\wheel-evidence"
if ($LASTEXITCODE) { throw "Wheel recording failed" }
$Lock = "$Work\wheel-evidence\requirements.lock.txt"
& $Py -m pip install --no-index --find-links "$Work\wheelhouse" --require-hashes -r $Lock
if ($LASTEXITCODE) { throw "Offline install failed" }
& $Py "$Recipe\freeze.py" freeze --source $Source --output "$Work\freeze" --lock $Lock
if ($LASTEXITCODE) { throw "Freeze diagnostic failed" }
```

The plan is read-only and refuses a different commit/tree, any tracked, ignored or untracked changes, missing/modified resources or an overlapping/existing output directory. Freeze refuses a different interpreter/freezer, non-venv build or package set differing from the hashed wheel lock (pip bootstrap excepted), runs pip check, preserves exact resource bytes and records installed versions, source/recipe hashes and a complete frozen-file hash inventory. The wheel evidence provides candidate dependency hashes, metadata and notice/native-member paths; it is **not** approval of the source rights or a final native payload. Keep both inventories privately. Do not misrepresent version comparisons as proof of the installed bytes: use the fresh offline hash-verified installation above.

The upstream launcher expects resources relative to its module's parent directory; a tiny wrapper imports it as `scripts.desktop` rather than flattening it into the freezer's entry script. PyInstaller onedir stores explicit panel resources, mapping, MIT license and the external audio worker source under `_internal`. The reported diagnostic verifies basic one-folder layout and execution; packaged installation and optional external-worker behavior remain unverified. [PyInstaller runtime paths](https://pyinstaller.org/en/stable/runtime-information.html). The optional external Python environment and local inference server are not bundled. Do not install audio or developer packages into the build venv. PyInstaller's Windows DLL-search changes can affect external subprocesses, including the separately provisioned audio worker; both the default browser and the audio worker must be tested from the **frozen** application. See [external programs](https://pyinstaller.org/en/stable/common-issues-and-pitfalls.html#launching-external-programs-from-the-frozen-application). If the external-runtime check fails, fix the narrow upstream launch boundary with focused tests (not a global DLL-search workaround in the Store wrapper); do not claim audio compatibility before that gate.

## Ordered acceptance before MSIX integration

The full-profile checks below describe the historical diagnostic and upstream source acceptance. The new private Store candidate deliberately uses the narrower profile described in the next section; do not activate cloud or direct connector pilots in that candidate merely to repeat a full-source test.

1. Upstream: coordinate the draft with the parallel AI changes; select an integrated, explicitly reviewed immutable release commit/tree. Repeat affected tests and model-preservation review. Revalidate exact resource list and closure on a changed pin. Perform the upstream source Windows GUI acceptance on synthetic data, not a real mailbox.
2. Runtime: resolve and record the real Windows wheels, inspect exact licenses, native members and source obligations; review security/servicing of the selected Python, Tcl/Tk, Microsoft runtime, OpenSSL, certifi, tzdata and wheel-native code. Preserve source, notices and provenance for actual bytes. Reuse matching hub notices only for the exact corresponding runtime; review PyInstaller bootloader exception and additional notices. MIT covers the upstream source, not every bundled dependency. No model or audio-runtime redistribution.
3. Frozen executable: run `dist/MessageExtractionPipeline/MessageExtractionPipeline.exe` as a standard user from an unrelated working directory. Check Spanish launcher, local-only demo without credentials, authenticated panel/CSS/JS and loopback binding, service start/stop, single-instance lock, temporary network loss, review and export. Verify persistent separate demo/connected mode and local/cloud profiles, restart prompt, encrypted DPAPI state, no secrets/log leakage, account disconnect, configured budgets, absent external model/audio runtime, and compatible opt-in external runtime. Use authorized synthetic connectors only; no automatic call to a paid cloud API. Resolve any issue in the appropriate source or packaging layer. No real-data claim is made by this smoke test.
4. Only then obtain the genuine Partner Center identity and approved graphics/listing; add an app-specific manifest and recipe through the existing hub workflow if applicable. Prefer standard full-trust desktop MSIX with least needed privileges and no service/admin requirement. Verify package behavior against [MSIX containerization](https://learn.microsoft.com/en-us/windows/msix/msix-containerization-overview): read-only install, actual per-user writable path, DPAPI, loopback and browser/provider consent, external runtime accessibility, clean update/rollback/uninstall and backup/recovery. Confirm the lifecycle rather than assuming data persistence or deletion. Uninstall/disconnect does not revoke external credentials.
5. Produce complete final payload and notices/SBOM, private signed-test evidence only via approved paths, then review Store listing/price (free), privacy (including optional external processors), external user-paid provider terms, platform permissions and certification. Distinguish EML import from direct Gmail OAuth; Telegram/direct Gmail remain deferred, and official WhatsApp inbound requires users' own HTTPS intermediary and Meta account. Do not imply turnkey consumer WhatsApp integration. No publication or paid signing without the owner's separate authorization.

No draft package identity, fabricated manifest, MSIX, release candidate, CI activation or publication is produced by this folder.

## Portable evidence

From this directory, `python -m unittest -v test_freeze.py`: seven synthetic tests passed on Linux for source/layout checks, wrong pin, dirty and ignored data, changed resources, build command, output isolation and exact installed closure. In a separate pristine local checkout the 14 required resource paths also passed byte validation against the exact upstream **tree** pinned here (local Git commit differed; the exact remote commit is still required by the actual recipe). Neither result establishes Windows execution, native license clearance or Store readiness.

The first Windows diagnostic is now reported complete. Do not repeat it solely for documentation or audit changes. The passive audit has also completed, and the coordinator independently verified the three reports. See [release-oriented review](RELEASE_REVIEW.md) for the next gates and serviced-runtime proposal. Do not repeat the historical build solely for another audit. If the diagnostic pin is superseded by an integrated release, revalidate changed inputs and rerun affected tests only. No active workflows are added.

## Release-oriented candidate preparation (dormant, separate from the diagnostic)

[`candidate_freeze.py`](candidate_freeze.py) prepares a future **private** regular Windows x64 CPython 3.14 candidate without changing `source_pin.json`, `freeze.py`, the prior bundle, or any other app. It requires the actual reviewed integrated upstream commit and tree, a retained official installer matching an independently reviewed SHA-256, a wheel-only closure recorded by the existing hub recorder, and a fresh output directory disjoint from the hub, source and wheelhouse. It checks local `origin/main` ancestry (not a remote attestation or model-preservation approval), the exact source/resources and wheel bytes, and on `verify-install` or `freeze` the interpreter/freezer/installed closure, `pip check` and the retained pip installation report against the exact local wheels. A `plan` is read-only and does not run the installer, application or PyInstaller. It cannot certify rights, dependency resolution, source behavior, or installed compatibility. Do not treat the synthetic guard tests as a Windows build.

This path can be reviewed while inference development continues. The owner clarified on 2026-12-24 that Store-only constraints belong to the distribution hub and must not remove upstream functionality. The dormant candidate now uses [`store_launcher.py`](store_launcher.py), which directly calls the optional upstream `main(local_only=True)` API; the historical `launcher.py`, diagnostic pin and recipe are untouched. The full original retains its ordinary `main()`/server entrypoints, local/cloud modes and integrations. The new candidate is a **private keyless-local evaluation**, not a decision to permanently remove cloud from the Store edition. A broader candidate requires explicit scope and policy review, a revised recipe and fresh acceptance, not a settings switch or a downloaded module. The plan checks the pinned upstream callable signature without executing source; this is a compatibility check, not an enforcement audit. It records the profile and exact Store launcher hash. The existing upstream profile handles persistence and service startup (not a network sandbox); actual installed/frozen tests must confirm the complete reachable surface, including panel and signed ingress, local runtime isolation and absence of external provider dispatch. No final candidate pin has been assigned. After integration, refresh the current CPython/PyInstaller security and compatibility evidence; use a maintained regular x64 installer (3.14.11 is the previously reviewed proposal), the actual integrated source and separately authorized private Windows builder. Do not enable a shared workflow or substitute a diagnostic pin. The maintainer must separately approve actual build, staging/pack, installation and publication.

From the hub checkout on that builder, with an independently reviewed local **candidate pin JSON**, retained installer and a new workspace, identify the pin and installer using their real paths. The pin must contain exactly the following fields (no sample identity or final commit is supplied):

| Field | Required value |
| --- | --- |
| `repository` | `https://github.com/DOKOS-TAYOS/message-extraction-pipeline.git` |
| `commit`, `tree` | Full 40-digit lowercase Git SHAs of the reviewed integrated commit and its actual tree |
| `review` | Canonical upstream pull-request or commit URL documenting review |
| `purpose` | `private release candidate` |
| `python` | Reviewed exact regular CPython 3.14 patch version |
| `python_installer_sha256` | Exact verified lowercase SHA-256 from the official distributor, not an unreviewed download |
| `freezer` | Exact reviewed stable PyInstaller version |
| `distribution_profile` | Exact literal `keyless-local`; no full/cloud or implicit/default profile accepted by this candidate recipe. |
| `exclude_setuptools` | `false` by default; `true` only for an explicitly reviewed exclusion trial requiring actual frozen behavior and archive validation |

Use the reviewed interpreter already provisioned by the authorized builder (do not run the installer from this script). A separate clean upstream checkout is required for full source tests. Fetch the actual default branch with enough ancestry to prove the reviewed commit; set Git line-ending behavior before checkout. The following future Windows commands have not been executed against a real candidate:

```powershell
$ErrorActionPreference = 'Stop'
$Hub = (Get-Location).Path
$Recipe = Join-Path $Hub 'preflight\MessageExtractionPipelineMSIX'
$PinPath = Read-Host 'Path to the reviewed private candidate pin JSON'
$Pin = Get-Content $PinPath -Raw | ConvertFrom-Json
$Installer = Read-Host 'Path to the retained reviewed regular x64 Python installer'
if ((Get-FileHash -LiteralPath $Installer -Algorithm SHA256).Hash.ToLowerInvariant() -ne $Pin.python_installer_sha256) { throw 'Installer mismatch' }
$Work = Join-Path $env:LOCALAPPDATA 'MEP-Private-Candidate'
if (Test-Path $Work) { throw 'Choose a new private workspace' }
New-Item -ItemType Directory $Work | Out-Null
$Source = Join-Path $Work 'source'
git init $Source
if ($LASTEXITCODE) { throw 'Git init failed' }
git -C $Source config core.autocrlf false
git -C $Source remote add origin $Pin.repository
git -C $Source fetch origin main
if ($LASTEXITCODE) { throw 'Default branch fetch failed' }
git -C $Source checkout --detach $Pin.commit
if ($LASTEXITCODE) { throw 'Candidate checkout failed' }
$Py = Join-Path $Work 'build-venv\Scripts\python.exe'
py -3.14 -m venv (Join-Path $Work 'build-venv')
if ($LASTEXITCODE) { throw 'Venv failed' }
& $Py -c "import sys, platform, struct, sysconfig; assert sys.platform == 'win32' and platform.machine().lower() in ('amd64','x86_64') and struct.calcsize('P') == 8 and platform.python_implementation() == 'CPython' and platform.python_version() == '$($Pin.python)' and not sysconfig.get_config_var('Py_GIL_DISABLED')"
if ($LASTEXITCODE) { throw 'Wrong candidate interpreter' }
& $Py -m pip download --only-binary=:all: --dest "$Work\wheelhouse" -r "$Source\requirements.txt" -c "$Source\constraints.txt" "PyInstaller==$($Pin.freezer)"
if ($LASTEXITCODE) { throw 'Candidate wheel resolution failed' }
& $Py "$Hub\preflight\TransToolsMSIX\record_wheelhouse.py" "$Work\wheelhouse" "$Source\requirements.txt" "$Work\wheel-evidence"
if ($LASTEXITCODE) { throw 'Candidate wheel recording failed' }
$Lock = "$Work\wheel-evidence\requirements.lock.txt"
$CandidateArgs = @('--source', $Source, '--output', "$Work\freeze", '--pin', $PinPath, '--installer', $Installer, '--wheelhouse', "$Work\wheelhouse", '--lock', $Lock)
& $Py "$Recipe\candidate_freeze.py" plan @CandidateArgs
if ($LASTEXITCODE) { throw 'Candidate plan refused' }
```

This resolves on the actual Windows target, not a Linux host with simulated platform tags. A passing plan keeps the source and build output untouched. Review the real complete wheel lock, installer provenance/SBOM, source tests, security and rights before authorizing a private freeze. Use the same freshly created venv, authenticated wheel downloads and exact lock; do not install unrelated packages or modify the checkout. Only after explicit authorization, in the same PowerShell session:

```powershell
$InstallReport = "$Work\wheel-evidence\pip-install-report.json"
if (Test-Path -LiteralPath $InstallReport) { throw 'Use a new private report path' }
& $Py -m pip install --no-index --find-links "$Work\wheelhouse" --require-hashes --report $InstallReport -r $Lock
if ($LASTEXITCODE) { throw 'Offline install failed' }
$ReportHash = (Get-FileHash -LiteralPath $InstallReport -Algorithm SHA256).Hash.ToLowerInvariant()
$InstallArgs = @('--install-report', $InstallReport, '--install-report-sha256', $ReportHash)
& $Py "$Recipe\candidate_freeze.py" verify-install @CandidateArgs @InstallArgs
if ($LASTEXITCODE) { throw 'Installation binding refused' }
# Only after review of the installation binding and separate private freeze authorization:
& $Py "$Recipe\candidate_freeze.py" freeze @CandidateArgs @InstallArgs
if ($LASTEXITCODE) { throw 'Private candidate freeze failed' }
```

Use a fresh dedicated venv containing only bootstrap pip before the actual installation. Do not use a dry-run report or regenerate a report from an already populated environment. Retain the successful invocation, the original private report and its reviewed hash. [Pip's report schema](https://pip.pypa.io/en/stable/reference/installation-report/) can also represent a dry run: matching metadata is not an attestation of command execution or installed file integrity. The read-only `verify-install` action requires the report's v1 schema, Windows x64 CPython markers, actual pip version, one local file URL and SHA-256 per exact retained wheel, and matching installed distributions inside the venv. It prints only sanitized binding evidence; the raw report may contain private paths. `freeze` repeats all checks before creating any output and additionally records `install-binding.json` and its source report hash. Keep the report's paths and raw metadata private.

The freeze records the candidate plan (including distribution profile and Store entrypoint hash), tool/source hashes, wheel inventory, installed versions and every frozen file hash. Keep the executable digest linked to the scope review at the subsequent stage; a differently built or modified executable must never inherit the old review. Keep the output privately. It does not remove UCRT/API-set DLLs or normalize CRT imports, create a manifest, approve notices, sign, install or publish. Validate the actual retained candidate against the [release review](RELEASE_REVIEW.md), including archive contents, exact notices, runtime provider decision and functional acceptance. If a reviewed resource list changes, update the candidate contract deliberately rather than ignoring the guard. If the integrated source changes, use a newly reviewed pin and relevant checks; do not modify historical diagnostic evidence.

Portable guard tests from this directory: `python -m unittest -v test_freeze.py test_candidate_freeze.py test_verify_install_report.py`. The 2026-12-28 focused 32-test run passed on Linux; the older 37-test combined portable run also includes `test_package_stage.py test_package_assets.py`; it checks fixed profile dispatch without parsing arguments, failure without fallback, missing profile API and edition/executable-review mismatch. These use fictional Git objects, a synthetic non-executable installer and a synthetic wheel, never download or run anything native, and do not validate actual Python 3.14 execution. No new dependency or CI job is introduced.

## Private VC145 read-only plan (exact CP314 candidate)

[`vc145_plan.py`](vc145_plan.py) is a candidate-specific read-only adapter for the shared CRT parser and bounded import-name rewrite, not a generic freezer, normalizer or MSIX builder. It requires the retained raw freeze ledger with its recorded SHA-256, the separate owner-authorized derivative (exactly 44 host-origin runtime removals; all 693 remaining raw files unchanged; only provisional notice/evidence additions), its independently reviewed closed canonical ledger, the exact RapidFuzz CP314 wheel and the three original TT r161 x64 REDIST reference DLLs. Do not select different provider hashes or silently reuse a different freeze. Verify the actual stable REDIST origin, Authenticode identities, current license/version and servicing separately. The current model is conditional app-local, not a framework waiver.

First verify the existing derived receipt and canonical ledger using the shared ledger helper (the `package_stage.py inventory` command below can record the canonical form only after independently reconciling the previous derived receipt). Use the existing CPython 3.14.11/PyInstaller 6.22.3 build venv. From the exact reviewed hub checkout:

```powershell
$Hub = (Get-Location).Path
$Recipe = Join-Path $Hub 'preflight\MessageExtractionPipelineMSIX'
$Py = Read-Host 'Existing private build-venv python.exe'
$Derived = Read-Host 'Verified notice-added derivative directory'
$OriginalLedger = Read-Host 'Retained frozen-sha256.original.json'
$DerivedLedger = Read-Host 'Independently reviewed canonical derived ledger'
$DerivedSHA = Read-Host 'SHA-256 of that canonical ledger'
$Wheel = Read-Host 'Exact rapidfuzz-4.0.1-cp314-cp314-win_amd64.whl'
$Redist = Read-Host 'Stable local VC/Redist/MSVC/14.52.37025/x64/Microsoft.VC145.CRT directory'
$Report = Read-Host 'New private JSON report path outside the payload'
& $Py "$Recipe\vc145_plan.py" --derived $Derived --original-ledger $OriginalLedger --derived-ledger $DerivedLedger --derived-sha256 $DerivedSHA --wheel $Wheel --redist $Redist --output $Report
if ($LASTEXITCODE) { throw 'VC145 read-only plan refused' }
```

The plan checks exact 737/44/693 projection, 44 retained x64 PE files, all 353 raw CRT import references, seven in-memory PYD edits, full normal/delay descriptors, exact changed byte ranges, direct named provider exports (including inter-provider dependencies), and decompresses the CArchive/PYZ, base library and wheel source members to identify aliases and RapidFuzz loader markers. It emits proposed original/modified hashes, paths, provider projection, and a private report; no payload file, archive, wheel, package or input ledger is written. Signed, bound, delay or ordinal CRT edits, mismatching identities and unexpected bytes are refused. `REVIEW_REQUIRED` is not a pass to implement; `BLOCKED_ALIAS` reports a residual runtime or notice alias for manual classification. Inspect the actual RapidFuzz wheel and frozen loader logic (especially whether absence of `rapidfuzz.libs` is tolerated and whether a load-order/alias is assembled dynamically) and compare with independent dumpbin when reviewing the exact in-memory result. A byte-string scan cannot prove all dynamic behavior. Do not execute or re-freeze MEP, edit PYZ, retain a phantom empty directory to satisfy the ledger, or copy any proprietary DLL into the repository. A later exact normalized copy needs a newly reviewed plan, closed ledger, modification notice and effective SBOM, then clean-target acceptance before stage/pack.

Portable checks: `python -m unittest -v test_vc145_plan` from this recipe directory. The native synthetic tests require the already pinned pefile, and skip when it is unavailable; the actual plan is Windows-candidate-specific.

## Private package stage and artwork

The [product preparation worksheet](PRODUCT_PREPARATION.md) records the owner-confirmed product direction, proposed private acceptance scope, bilingual listing/privacy drafts, artwork brief and installed acceptance. It is not an approved live listing or release authorization. Read the [source/provider privacy review](PROVIDER_PRIVACY_REVIEW.md) before choosing the final public scope and consent/data protection design. The actual Partner Center reservation, supported Windows floor/languages, version, runtime/material route, notice payload and artwork must be reviewed before staging. No genuine MEP identity or artwork has been fabricated or assigned.

[`package_assets.py`](package_assets.py) derives store/package logos from one owner-approved original square static PNG. It uses Pillow on an isolated **artwork-only** environment (the hub already uses Pillow for TNE), not the application's freeze venv. The portable tests used Pillow 13.0.0; review/pin the actual artwork tool version before producing final assets. Keep the master and derived files privately until approved. From the hub checkout after separately authorizing artwork preparation, provide the reviewed master path and exact reviewed digest, and the isolated artwork Python executable:

```powershell
$Hub = (Get-Location).Path
$Recipe = Join-Path $Hub 'preflight\MessageExtractionPipelineMSIX'
$ArtPy = Read-Host 'Path to approved artwork-only Python with Pillow'
$Master = Read-Host 'Path to approved original square PNG outside the hub'
$MasterDigest = Read-Host 'Independently reviewed SHA-256 of the master'
$Artwork = Read-Host 'New private artwork output directory outside the hub'
& $ArtPy "$Recipe\package_assets.py" --master $Master --master-sha256 $MasterDigest --output $Artwork --confirm-approved-artwork
if ($LASTEXITCODE) { throw 'Artwork preparation refused' }
```

This produces nine transparent-capable package PNGs (three manifest logo sizes at 100%, 200% and 400%), a **separate** 300 px listing icon and private artwork provenance/hashes. Review the real art at each size and on light/dark backgrounds; do not stage the `Listing` directory or the evidence JSON. Captions and screenshots must come from the real authorized synthetic run, not generated representations of untested UI.

[`package_stage.py`](package_stage.py) reuses the established hub closed-file ledger and conservative PNG/PE-header checks from the TransTools verifiers without changing them. The reviewed payload is a separate private, closed copy of the exact selected freeze with the final applicable notices (including `_internal/licenses/upstream/LICENSE`, the root `THIRD_PARTY_NOTICES.txt` index and `licenses/third_party/SBOM.cdx.json`). Do not modify the historical freeze, omit actual notices, silently modify native DLLs or include private state, installer origin metadata, credentials/models. The notice index must lead to the actual applicable notices/source materials; the guard tests non-empty presence, not SBOM schema, notice coverage or legal sufficiency. Review any unrepresented empty directory or unsafe file with the actual candidate, not by weakening the ledger.

First record closed ledgers for the **reviewed** candidate payload and approved assets. These commands do not execute the payload or create a package. Use a standard-library Python environment; no additional package-stage dependency is needed. From the hub checkout on a nonconcurrent trusted private builder:

```powershell
$Hub = (Get-Location).Path
$Recipe = Join-Path $Hub 'preflight\MessageExtractionPipelineMSIX'
$Payload = Read-Host 'Closed reviewed private candidate payload directory'
$Assets = Read-Host 'Approved private Assets directory (not Listing)'
$Evidence = Read-Host 'Existing disjoint private evidence directory outside hub/payload/assets'
$PayloadLedger = Join-Path $Evidence 'payload-ledger.json'
$AssetLedger = Join-Path $Evidence 'asset-ledger.json'
python "$Recipe\package_stage.py" inventory --directory $Payload --output $PayloadLedger
if ($LASTEXITCODE) { throw 'Payload ledger refused' }
python "$Recipe\package_stage.py" inventory --directory $Assets --output $AssetLedger
if ($LASTEXITCODE) { throw 'Asset ledger refused' }
```

Review and bind the exact ledgers in one private JSON contract. Supply it only once the owner has confirmed the distinct actual Partner Center reservation and authorized the proposed recipe inputs. The contract contains precisely these keys (the human review references and hashes support traceability, not authority authentication or automatic legal clearance):

| Key | Required value |
| --- | --- |
| `schema` | `mep-private-stage-v2` (earlier draft v1 is deliberately rejected). |
| `distribution` | Object with `profile`: `keyless-local`, `entrypoint`: `store_launcher.py`, `executable_sha256`: exact reviewed candidate executable hash from the retained freeze, and `review_ref`: actual review of the pinned plan, archive, reachable capabilities and frozen scope. If a necessary reviewed native transformation changes the executable, explicitly review the resulting file and use its new reviewed digest; never reuse an old attestation. |
| `identity` | Actual Partner Center `name`, `publisher` DN, `publisher_display_name`, `store_id`, `display_name`, exact reviewed four-part `version` (last component zero). No other app's reservation. |
| `identity_review_ref` | Owner-confirmed genuine reservation and version review reference. |
| `os` | `min_version`, `max_version_tested` and `review_ref` tied to the actual supported Windows x64 test evidence. `10.0.19041.0` is the renderer's technical lower bound, **not** an adopted MEP support baseline. |
| `resource_languages` | Exact verified package languages (`es-ES`, `en-US`, or both); do not infer UI localization from listing languages. |
| `description` | Approved manifest description, not an unreviewed feature promise. |
| `capability_review_ref` | Review of actual standard-user Win32 behavior and sole `runFullTrust` restricted capability. No AppContainer-specific networking capability, startup task or microphone declaration is added. |
| `runtime` | `route`, `review_ref`, `framework`: either `app-local-reviewed` with `null` framework or `vclibs-reviewed` with actual verified framework `name`, `publisher`, `min_version`. Do not choose based on filename or assume Desktop Bridge framework documentation settles MEP's native behavior. |
| `payload_ledger_sha256`, `asset_ledger_sha256` | Exact independently reviewed closed ledger SHA-256 values from inventory. |
| `notice_review_ref`, `asset_review_ref` | Actual applicable component/notice/material and artwork/licensing decisions. |

Use [Microsoft's documented packaged desktop process model](https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/app-capability-declarations), [package version](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/app-package-requirements), [target OS metadata](https://learn.microsoft.com/en-us/uwp/schemas/appxpackage/uapmanifestschema/element-targetdevicefamily), and [VCLibs guidance](https://learn.microsoft.com/en-us/troubleshoot/developer/visualstudio/cpp/libraries/c-runtime-packages-desktop-bridge) as implementation references. Actual SDK schema checks, official runtime rights and supported host/installed testing remain mandatory. No fake production contract is provided. After separately reviewing the contract and obtaining its expected digest, use the same session:

```powershell
$Contract = Read-Host 'Path to separately reviewed private product contract JSON'
$ContractDigest = Read-Host 'Independently reviewed contract SHA-256'
$StageArgs = @('--contract', $Contract, '--contract-sha256', $ContractDigest, '--payload', $Payload, '--payload-ledger', $PayloadLedger, '--assets', $Assets, '--asset-ledger', $AssetLedger)
python "$Recipe\package_stage.py" plan @StageArgs
if ($LASTEXITCODE) { throw 'Package plan refused' }
```

The plan is read-only and records the rendered XML and complete expected stage digest (no manifest file created). Only after explicit private-stage authorization and actual identity confirmation:

```powershell
$Stage = Read-Host 'New disjoint private staging directory outside the hub'
python "$Recipe\package_stage.py" stage @StageArgs --output $Stage --confirm-private-stage-and-identity
if ($LASTEXITCODE) { throw 'Private stage refused; preserve failed output privately and do not pack' }
```

The script additionally matches the reviewed distribution executable digest against the closed payload ledger before copying. The scope review is a human attestation, not proof from PE bytes that the local profile is enforced; verify the retained exact plan and archive and exercise the real candidate. The script copies only the reviewed closed payload/assets, verifies them before writing the manifest last, and checks the final exact stage ledger. No signing, MakeAppx, install, certification or publication is performed. Retain the stage privately and review exact digest, current Windows SDK validation and native/notice evidence before any separate private pack authorization. Revalidate exact unsigned MSIX content, then follow the approved signing/Store-managed test and installed acceptance route. Do not copy unrelated app identity, asset, or runtime choices into the MEP contract.

Portable tests from this directory (artwork tests use the separate Pillow-capable test environment): `python -m unittest -v test_freeze.py test_candidate_freeze.py test_package_stage.py test_package_assets.py`. 33 synthetic cases passed on Linux (15 new package stage/artwork cases; Pillow 13.0.0). These tests use fictional identity only, synthetic PNG and non-executable PE header, never pack or install. No new active CI or runtime dependency.

## Passive target wheel closure before Windows freeze

A lock generated from downloaded wheels is an inventory, not proof that its dependencies close for the selected Windows interpreter. In particular a downloader running on Linux may resolve environment markers on the host. A constraints file restricts versions; it must not be blindly installed as the root requirements list. `review_target_wheels.py` extends the hub's existing exact wheel recorder without installing or executing wheel members. It checks exact lock bytes, regular CPython Windows x64 tags, target `Requires-Python`, active dependency roots/edges and constraints using the explicit marker environment, verifies SHA-256/size for all regular RECORD members, and rejects missing/extra wheels. Review separately if the input uses extras, direct URLs, or non-SHA-256/signed RECORD formats; this intentionally narrow gate does not resolve packages. It requires `packaging` in the reviewing environment (already part of the freezer build tooling).

Use a new private report path and the exact selected source inputs, not the historical diagnostic or proposed evidence as a production lock. Example for the proposed interpreter and marker values (confirm actual target Windows version/build first):

```powershell
$ReviewPy = Read-Host 'Path to separate reviewing Python with packaging available (not the clean build venv)'
& $ReviewPy "$Recipe\review_target_wheels.py" "$Work\wheelhouse" "$Source\requirements.txt" "$Source\constraints.txt" $Lock "$Work\wheel-evidence\target-wheel-review.json" --python 3.14.11 --windows-release 11 --windows-build 10.0.26200 --freezer 6.22.3
if ($LASTEXITCODE) { throw 'Target wheel closure review failed; do not freeze' }
```

The 2026-12-24 passive [review evidence](dependency_preflight_evidence.json) records both current draft inputs independently; it is not an approved recipe pin or replacement for a new exact candidate. A successful result does not verify external provenance, component rights, actual Windows installs, native loader imports/exports or PyInstaller's collected modules. Retain the report privately alongside the wheel inventory and lock; still install offline with hashes, run `pip check`, full source and frozen/installed tests, attribute every distributed component and review notices. Do not copy candidate wheels into the Store hub or downloaded apps. Run `python -m unittest -v test_review_target_wheels.py` for ten synthetic guard cases; 47 combined portable recipe tests passed on Linux including this gate, no new runtime dependency or active CI.

## Private external runtime contract smoke

Only for a deliberately authorized private test, after the exact source has been selected and its requirements installed in the appropriate isolated environment. The helper uses the selected checkout's actual `LlamaCppProvider`, makes **one fictional** structured request with no external credential, does not install or launch any runtime/model, and reports only a sanitized outcome and source commit. It refuses redirects, environment proxies, non-literal loopback URLs, dirty/wrong source checkouts (including ignored files) and existing report paths; source bytecode writing is disabled to keep the checkout pristine. It cannot prove the separately running process keeps data on-device. A local endpoint can relay to an external cloud, so first independently confirm the specific runtime/model is already provisioned, cloud forwarding disabled and egress appropriately restricted. Do not use this as a route to exercise an unapproved provider or make paid calls. The actual production release remains pending.

From the same candidate-preparation PowerShell session after the source and build environment are established, with a genuine offline local runtime already running and specifically authorized for this one synthetic request:

```powershell
$RuntimeEndpoint = Read-Host 'Literal loopback API URL, e.g. http://127.0.0.1:8080/v1'
$RuntimeModel = Read-Host 'Exact already available local model name or alias'
& $Py "$Recipe\probe_runtime_contract.py" --source $Source --source-commit $Pin.commit --endpoint $RuntimeEndpoint --model $RuntimeModel --report "$Work\runtime-contract-smoke.json" --confirm-one-synthetic-call
if ($LASTEXITCODE) { throw 'Private runtime smoke failed or refused; do not accept runtime' }
```

Expected successful report: `PASS / fictional_record_matched` only when the adapter parses the expected fictional record (P001, 2 kg). This is a minimal response-format/parse smoke, not proof of constrained decoding, whole-order model accuracy, no network egress, license compliance, installed acceptance or certification. A failed/incomplete/empty report is not a pass; do not repeatedly call a model or disable validation to obtain one. A `response_contract` failure includes a fixed optional `diagnostic` label in new receipts only (output limit, refusal/incomplete, schema/JSON validation or envelope category). No raw response, exception message, model output or reasoning is retained. The diagnostic does not change the acceptance contract, establish a model/runtime defect, or authorize a retry; consult the current integration checkpoint before a further call. Record actual runtime version, model license and tested offline behavior separately without exporting raw model outputs or model paths; run the full fixture/review/export and installed acceptance on the exact candidate later. `python -m unittest -v test_probe_runtime_contract.py` uses in-memory doubles, no sockets. [Additional source-adapter and lifecycle evidence](runtime_privacy_evidence.json) was mocked/selective source-method evidence only (57 combined portable tests passed on Linux).
