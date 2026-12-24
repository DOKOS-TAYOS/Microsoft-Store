# Marketing Web Analytics: retained private development freeze (R4 inputs)

**Not a release, MSIX, installation, rights clearance, or public binary.** Owner authorized one retained private development freeze and private authorized crawler / Search Console test on 2026-12-23. Owner also confirms first release scope: direct Search Console only after authorized real end-to-end validation, free, Spain only, ES/EN listing, first private to owner's account, manual public publication. No inference/providers/models. The owner has an authorized site/property and Google access; never request their identity or credentials in a report.

## 1. Exact input and reuse

Integrated upstream source `26b292d4c67c62b9f408227e66ce77ad4357bab1`, tree `9a468343401088753429e36e2381535953421e68`. Hub diagnostic R4 `bdec928f4ec76e73b25b4b9c014ccb91724c9343`; [Windows run 51454995308](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/51454995308) passed, merged [PR #128](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/128) as `715fdc08f3f2ece93986f3e9c3d04957e688ab95`. All 14 recipe/evidence/CI blobs matched the tested head on integration. Retained exact three text members from artifact 17714392496; original ZIP SHA-256 `5a1f794e89b96a009cc526702ba58d97811fe2713fe33440ed3d7447f606450b`. [R4 report](evidence/frozen-report.json), [wheel inventory](evidence/wheel-inventory.json), [lock](evidence/requirements.lock.txt) are evidence, not rights clearance.

Runtime conventional Python 3.14.11 x64, PyInstaller 6.22.3, Tcl 9.0.5. 136 files, 55,829,677 bytes, 83 native files, 34 wheels, 20/20 source/frozen resource hashes identical to R3. 45 exact native matches and 31 exact wheel inventory rows versus R3; cffi, charset-normalizer, pydantic-core change to CP314 wheels, runtime adds changed CPython/Tcl/Tk/libtommath/zstd components. Do not equate this evidence with redistributable rights. Original source desktop tests, authenticated synthetic loopback, frozen HTTP policy worker, synthetic Google already-completed dates PASS. R3 private GUI verified on old runtime only. Real R4 GUI, live sites, actual Google authorization, installed MSIX, rights and minimum OS remain open. No WACK or publisher-hosted component.

The wrapper pins exact recipe bytes, shared TransTools wheel recorder and closed-tree ledger, R4 lock/inventory/report. It downloads hash-required binary wheels into a separate private folder **before** running the existing recipe and denies the index during recipe wheel resolution/install. It compares the new closure and stable synthetic oracles and records the actual local retained ledger. Frozen executable hash need not equal CI's. No independent Windows test of this wrapper yet; local unit tests cover input hashes, wheel completeness/tampering and pip configuration isolation. No repeated identical Windows CI just for metadata.

## Recovery-only branch: already-built R4 candidate

The owner-reported Windows attempt used the original exact #137 checkout
`c79ac97bdd9274b3c15689d185fc2e08f60c1e57`, reached freeze/diagnostic PASS
and stopped at closed-tree capture. The owner-reported isolated correction
passed 11 focused tests (one symlink test unavailable), then two independent
closed-tree captures matched the original local report and canonical provisional
ledger. This branch carries the exact corrected Windows comparison and a
recovery-only entry point. The original wrapper and its pins are deliberately
unchanged: **do not run retain_private.py from either checkout again.**

Use a separate clean checkout of this recovery revision, with the original
clean checkout, existing Work, and existing provisional ledger preserved.
Use explicit conventional Windows CPython 3.14.11 x64. If the known pinned
CRLF report needs the local-only Git attributes exception, use the same
verified exception in this new checkout; do not normalize the pinned bytes.

~~~powershell
py -3.14 -B -m unittest discover -s release/MarketingWebAnalytics -p test_recover_private.py -v
py -3.14 -B release/MarketingWebAnalytics/recover_private.py --original-hub "$OriginalHub" --work "$Work" --provisional-ledger "$ProvisionalLedger" --report-sha256 "$LocalReportSHA256" --ledger-sha256 "$ProvisionalLedgerSHA256" --owner-authorized-private-test
~~~

Use the exact original pre-failure local report hash and provisional ledger
hash from the private evidence, not the CI reference hash. The recovery
entry point checks original pins, both local wheel closures, lock, diagnostic
oracles, original local report, provisional canonical ledger and a fresh
closed-tree capture. It exclusively creates the two final retention files
only when they match; never overwrites evidence. On failure preserve all
outputs and stop. No private paths, candidate bytes or real data enter Git.
On successful formal retention, proceed only with §3 under the existing
owner-controlled test authorization. No MSIX/sign/install/upload/publish.

## 2. Owner-approved Windows test (historical; one build already consumed)

Use a fresh nonconcurrent checkout with Git autocrlf disabled (do not change global settings), exact conventional official Python 3.14.11 x64 and a new unsynced local folder outside source/hub. Check installed interpreter and sufficient space first. No administrator request, security bypass, paid tooling, model setup or other apps. If trusted exact runtime is absent, obtain owner confirmation to install from the official [installer release page](https://www.python.org/downloads/release/python-31411/); no change to default Python required. Use an existing suitable local interpreter when present. Do not launch an existing old freeze.

~~~powershell
py -3.14 -B -m unittest discover -s release/MarketingWebAnalytics -p test_retain_private.py -v
$Work = Join-Path $env:LOCALAPPDATA ('MWA-R4-Private-' + [guid]::NewGuid().ToString('N'))
py -3.14 -B release/MarketingWebAnalytics/retain_private.py --work $Work --owner-authorized-private-test
if ($LASTEXITCODE -ne 0) { throw 'Private freeze failed; retain output and report exact sanitized failure' }
~~~

Retain Work with source checkout, exact downloaded wheels, diagnostic wheelhouse, intermediate outputs, actual frozen tree, reports, closed ledger and retention-status JSON. No automatic cleanup or upload. Do not reuse a dirty Work; stop on mismatch or unexpected data. Confirm actual retention status, exact local EXE digest and closed ledger digest. Do not modify the frozen payload or make an MSIX.

## 3. Owner-controlled actual GUI / external tests

Use only the retained exact local executable at `freeze/dist/MarketingWebAnalytics/MarketingWebAnalytics.exe`. No screenshots or logs with URLs, query terms, email, credential files, personal data or real values leave the PC. Owner personally operates the website/Google selections and sign-in; do not allow automation to read browser passwords, OAuth URLs, callback query, cookies, tokens, client JSON or real database. For each stage report PASS/FAIL/NOT TESTED and sanitized error class only.

1. Launch the new runtime once. Verify actual Tk controls, offline demo, browser handoff/graph, synthetic local operator login and 29 clicks / 570 impressions, stop and port closed. This is the new Tcl/Tk runtime, not a gratuitous rerun of R3.
2. On the owner's small authorized HTTPS site (same matching Search Console property), use the built-in explicit authorization dialog. Deny/cancel first, confirm no crawl; then authorize a bounded test. Defaults may allow up to 1000 pages / 2000 requests / 30 minutes with a one-second download delay; choose a small test site and stop if inappropriate. No third-party sites, login pages or authenticated crawling. Check success or clearly reported partial status, locally retained graph, robots/policy behavior using only observations actually available, stop panel; optionally cancel a fresh authorized task and verify no prior dataset overwritten. A site with no useful graph does not establish integration.
3. On the same owner-selected graph folder, use one local Desktop OAuth JSON from the owner's appropriate private Google project, Search Console API enabled, correct authorized account and exact matching property ID. Use a short historical range (1–3 final days, at least four days before today, inside actual available history). Deny/cancel consent once and check no new completed days. Retry with explicit confirmation; owner checks actual Google identity, only requested read-only scope, consent/callback and success. Do not bypass Google errors, warnings, organization policy or verification. Confirm stored local database, viewer metrics/coverage (empty returned days may be valid; do not share real values), then retry the same completed range and verify resume without unnecessary new authorization where applicable. Stop panel, verify port closed, app restart/reopen and no added token file in the application-owned output. Owner can inspect/revoke their dedicated client access from Google account settings once no longer needed; never change grants automatically on their behalf. Report revocation guidance/observation without account details. If property/config/identity/permission cannot be validated, leave Google gate open; no fallback shared client or service account.
4. App-specific private data remains local. Keep retained freeze separate from test output; do not copy credentials into build, hub, logs or handoff. Report Windows build, exact interpreter/freezer, source/hub commits, file count / bytes, ledger and executable SHA-256; synthetic and real qualitative test statuses; no network/data trace unless independently sanitized and truly necessary. Stop on concrete failure and report, no speculative rebuild.

Official resources for the operator: [Desktop OAuth setup](https://developers.google.com/identity/protocols/oauth2/native-app), [Search Console permission and scope](https://developers.google.com/webmaster-tools/v1/how-tos/authorizing), [Google Auth Platform Personal mode](https://support.google.com/cloud/answer/15544987) for a genuinely personal project and its creator's account only. Personal mode is irreversible for that project and must not be used to circumvent verification for production/shared applications. Google [OAuth policy](https://developers.google.com/identity/protocols/oauth2/policies), [API terms](https://developers.google.com/terms) and [User Data Policy](https://developers.google.com/terms/api-services-user-data-policy) remain applicable. A real private success does not establish that the public distribution arrangement satisfies production registration/verification requirements; resolve actual scope classification, consent branding, data and revocation disclosures before release.

## 4. After the private result

Do not stage, pack, sign, install or submit on the private development-test permission. Review actual final payload and corresponding source/material/notice/servicing obligations (especially CPython, Tcl/Tk 9, libtommath, zstd, PyInstaller bootloader exception, cryptography and Microsoft runtime); use actual bytes, shared TT ledger/notice tooling and the TNE packaging pattern without copying their identity or rights decisions. Reserve distinct actual Store identity, agree exact version/minimum supported Windows (current runner is Server 26100, not consumer OS acceptance), genuine square artwork, final privacy/terms and listing/age/capability declarations. Separate exact pack, installed acceptance and Store authorizations; keep manual publication hold. No public binary artifacts, no real data, no model settings. Refer to [first-release worksheet](../../docs/MWA_FIRST_RELEASE_PREPARATION.md).
