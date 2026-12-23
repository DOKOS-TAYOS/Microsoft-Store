# Message Extraction Pipeline: dormant Windows preflight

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

[`candidate_freeze.py`](candidate_freeze.py) prepares a future **private** regular Windows x64 CPython 3.14 candidate without changing `source_pin.json`, `freeze.py`, the prior bundle, or any other app. It requires the actual reviewed integrated upstream commit and tree, a retained official installer matching an independently reviewed SHA-256, a wheel-only closure recorded by the existing hub recorder, and a fresh output directory disjoint from the hub, source and wheelhouse. It checks local `origin/main` ancestry (not a remote attestation or model-preservation approval), the exact source/resources and wheel bytes, and on `freeze` the interpreter/freezer/installed closure and `pip check`. A `plan` is read-only and does not run the installer, application or PyInstaller. It cannot certify rights, dependency resolution, source behavior, or installed compatibility. Do not treat the synthetic guard tests as a Windows build.

This path can be reviewed while inference development continues. No final candidate pin has been assigned. After integration, refresh the current CPython/PyInstaller security and compatibility evidence; use a maintained regular x64 installer (3.14.11 is the previously reviewed proposal), the actual integrated source and separately authorized private Windows builder. Do not enable a shared workflow or substitute a diagnostic pin. The maintainer must separately approve actual build, staging/pack, installation and publication.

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
& $Py -m pip install --no-index --find-links "$Work\wheelhouse" --require-hashes -r $Lock
if ($LASTEXITCODE) { throw 'Offline install failed' }
& $Py "$Recipe\candidate_freeze.py" freeze @CandidateArgs
if ($LASTEXITCODE) { throw 'Private candidate freeze failed' }
```

The freeze records the candidate plan, tool/source hashes, wheel inventory, installed versions and every frozen file hash. Keep the output privately. It does not remove UCRT/API-set DLLs or normalize CRT imports, create a manifest, approve notices, sign, install or publish. Validate the actual retained candidate against the [release review](RELEASE_REVIEW.md), including archive contents, exact notices, runtime provider decision and functional acceptance. If a reviewed resource list changes, update the candidate contract deliberately rather than ignoring the guard. If the integrated source changes, use a newly reviewed pin and relevant checks; do not modify historical diagnostic evidence.

Portable guard tests from this directory: `python -m unittest -v test_freeze.py test_candidate_freeze.py`. These use fictional Git objects, a synthetic non-executable installer and a synthetic wheel, never download or run anything native, and do not validate actual Python 3.14 execution. No new dependency or CI job is introduced.
