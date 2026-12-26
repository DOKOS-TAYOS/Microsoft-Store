# Private Windows diagnostic: reported outcome and next gate

2026-12-22. Maintainer supplied the following results from local Codex; the coordinator has not accessed the actual executable, wheelhouse or reports. [Receipt](windows_diagnostic_receipt.json) retains the reported non-personal hashes and counts; do not treat them as independently computed by the coordinator. No personal paths, DPAPI state, exported messages or credentials are recorded here.

- Exact source commit/tree and hub commit match the diagnostic recipe (upstream PR #49, hub PR #109). No local versioned changes or recipe corrections; neither PR merged as part of this test.
- CPython 3.12.10, PyInstaller 6.22.3, hashed wheels installed offline, pip check clean.
- Upstream 897 passed, 11 skipped; five Starlette/httpx deprecation warnings. Seven freezer tests passed.
- Onedir executable launched as a standard user from an unrelated working directory. Loopback panel responded; a synthetic order was manually resolved and a valid 7,831-byte XLSX exported. Service started and stopped; no listener remained on port 8765 at the end.
- Local profile persisted after reopening. DPAPI state decrypted for the current Windows user; profile name absent from its raw bytes. This is not a comprehensive secret/privacy or alternate-user DPAPI test.
- Reported bundle: 1,660 files, 54 DLLs; no GGUF/ONNX/safetensors, NumPy or av. No models downloaded, GPU used or external service/API calls made in this diagnostic.
- Two initial preflight failures correctly detected ignored caches from tests and checkout line-ending drift. A clean checkout with core.autocrlf set before checkout resolved them. Do not weaken the pristine-source or raw-byte gates; use fresh separate source-test and build checkouts.

This is successful **reported frozen diagnostic** evidence, not MSIX packaging, minimum-OS or installed consumer acceptance, Store certification, a real-model quality test, or redistribution approval. Keep the exact private artifact unchanged. The draft source may still change due to concurrent AI work; a final integrated reviewed pin and affected tests/model-preservation review remain required.

## Passive audit of the existing artifact (completed; reference procedure)

Do not re-download wheels, re-freeze, change Windows protections, run the app again, or touch any other application just to obtain this evidence. On the machine retaining the diagnostic, use the same local hub branch with this script. The work directory is the prior private diagnostic root, not the source checkout. Choose a new output directory outside both.

```powershell
$Work = Join-Path $env:LOCALAPPDATA "MEP-Private-Preflight"
$Recipe = "preflight\MessageExtractionPipelineMSIX"
$Py = Join-Path $Work "build-venv\Scripts\python.exe"
# Use the actual pinned-source requirements path if it is elsewhere.
$Requirements = Join-Path $Work "source\requirements.txt"
$Audit = Join-Path $env:LOCALAPPDATA "MEP-Private-License-Audit"
& $Py "$Recipe\audit_diagnostic.py" --work $Work --requirements $Requirements --output $Audit
if ($LASTEXITCODE) { throw "Preserve the exact inputs and report the mismatch; do not update the receipt to bypass it" }
```

The standard-library audit verifies six retained report hashes, the diagnostic pin, source-requirements hash, complete frozen file set and bytes, executable hash, counts, and wheel lock against the actual retained wheels via the hub's existing passive inspector. It creates private `diagnostic-audit.json` (wheel metadata, native/notice file candidates and exact byte matches to wheel members) and `wheel-notice-native.json` (wheel native and notice members with hashes and available notice text). It reads the plan/inspect report locally, does not export their contents or absolute paths and never reads the application's state. The audit is read-only except for its fresh output directory; no binary is executed. Do not share either report until reviewed for privacy; preserve both and their SHA-256 privately. Portable tests: six synthetic audit cases plus the original seven freezer cases passed. The maintainer subsequently ran the audit successfully on the retained Windows bytes (all 1,660 files and 32 wheels verified); the coordinator independently checked all three attached report hashes, rehashed all 58 notice texts and cross-referenced 31 native file identities. See [release-oriented review](RELEASE_REVIEW.md) and [evidence crosswalk](diagnostic_license_evidence.json).

## Review sequence

Use this evidence to target the exact remaining work, not to assume licensing from the wheel metadata:

1. Inventory frozen Python archive contents (passive `pyi-archive_viewer -l -r` with the exact existing build environment) and attribution to actual wheels/CPython/bootloader; distinguish build-only wheels from shipped modules. Record any unavailable or ambiguous mapping instead of guessing.
2. Review exact native and notice matches. For nonmatching PE candidates, identify actual origin/version/signature/source and corresponding notices (CPython, Tcl/Tk, CRT, bootloader, wheel-native dependencies); inspect normal/delay imports and actual Windows runtime provider scope as needed. Do not copy TransTools' runtime modifications or its rights review. Reuse existing hub notices only when exact identity matches.
3. Review all shipped notice/source obligations using the actual texts and upstream official references, including missing SPDX metadata (reported Jinja2 and PyInstaller hooks), PyInstaller bootloader exception, certifi and time-zone data, native and platform runtimes. Collect actual notices/SBOM, identify omitted, duplicate, generated and build-only files. No license approval by an automated hash join; unresolved components stay blocking for distribution.
4. Check remaining upstream/frozen behavior with bounded synthetic tests if not demonstrated: profile switches both ways plus restart prompt, separate connected/demo data, absent-runtime and error handling, budget state, single-instance protection, credential revocation/disconnect, default-browser launch and optional external audio worker. No paid calls, real data or model downloads without separate authorization. Coordinate model quality/evidence with the parallel upstream AI work.
5. After release-oriented review, obtain the genuine distinct Partner Center product identity. Prepare package with approved assets, exact final source pin, actual reviewed notice payload, then test MSIX install/update/uninstall/rollback and per-user DPAPI/data/loopback behavior. Build in a private environment, no public binary or submission. Report the exact identity rather than inventing fields.

The audit is evidence gathering only. Use [the hub's license checklist](../../RELEASE_LICENSE_CHECKLIST.md) and [Partner Center guide](../../docs/PARTNER_CENTER_GUIDE.md) for later approval gates.
