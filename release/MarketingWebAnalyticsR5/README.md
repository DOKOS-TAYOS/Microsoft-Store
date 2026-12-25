# Marketing Web Analytics — corrected private development candidate (R5)

**Prepared, not built or authorized.** R5 is an internal diagnostic label, not a Store version. The first release is still without AI; Search Console is conditional on authorized real end-to-end testing and policy review. No MSIX, signing, installation, upload or publication is authorized here.

## Exact inputs and why a new freeze is necessary

- Upstream [PR #102](https://github.com/DOKOS-TAYOS/Marketing_web_analytics/pull/102) passed Windows and Linux source tests and container checks, then was squash-merged as `28ccf7caa1ddffa7eac940f5f5c380cb1401379e`, tree `8a6c820dad5d92b691227a583e377e4085fd4fb3` identical to the tested tree. Compared with integrated R4, only the desktop input, its tests, two user docs and two CI checkout pins change. The bare-hostname defect changes executable code; there is no equivalent reuse of the old EXE for this acceptance.
- Original R4 [#137](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/137) `c79ac97bdd9274b3c15689d185fc2e08f60c1e57`, recovery `f7333ee1bca4dece45aca90d159edce9ad959635`, retained candidate and all original evidence remain immutable. Reuse its exact 34 reviewed wheels and the 20 unchanged resource digests, not its frozen file identities. The three historical CI evidence files here are exact R4 blobs; `r4-frozen-report.json` is a reference, **not an R5 result**. A local attributes rule preserves its original CRLF bytes.
- Conventional CPython 3.14.11 x64 (already installed on the owner's PC), PyInstaller 6.22.3 and the existing Google-scope lock. Reuse the original reviewed R4 wheelhouse read-only, verify all 34 wheel bytes before and after the freeze, and disable pip indexes; a fresh child wheelhouse and venv are created by the original preflight. There is no new dependency resolution from public indexes, no GPU/model setup, and no new installer. Git fetches the exact public upstream commit/tree. No credentials or real data.
- Copy of the exact corrected ledger from the R4 recovery commit, confined to this app's private preparation directory; no change to the shared TransTools verifier. Verify its SHA-256, full closed candidate inventory, local report and canonical readback; use exclusive creation for retention files. R4 report hashes and smoke oracle are reused only for unchanged inputs; R5 report must identify the new source pin. A differing EXE or native inventory is not automatically a failure, nor evidence of redistribution rights.

## 1. Read-only preflight (no build)

Use a fresh separate checkout of the exact reviewed R5 hub commit identified in the current checkpoint, not a branch switch in an existing checkout. In Windows PowerShell, from a parent directory where a new checkout may be created:

```powershell
$HubCommit = Read-Host "Exact reviewed R5 hub commit"
if ($HubCommit -notmatch '^[0-9a-f]{40}$') { throw "Exact commit required" }
$Hub = Join-Path (Get-Location) "mwa-r5-hub"
if (Test-Path -LiteralPath $Hub) { throw "Use a fresh checkout" }
git clone --no-checkout https://github.com/DOKOS-TAYOS/Microsoft-Store.git $Hub
if ($LASTEXITCODE -ne 0) { throw "Clone failed" }
git -C $Hub config core.autocrlf false
git -C $Hub checkout --detach $HubCommit
if ($LASTEXITCODE -ne 0 -or (git -C $Hub rev-parse HEAD) -ne $HubCommit) { throw "Wrong checkout" }
if (git -C $Hub status --porcelain --untracked-files=all) { throw "Checkout not clean" }
Set-Location $Hub
py -3.14 -B -m unittest discover -s release/MarketingWebAnalyticsR5 -p test_retain_private.py -v
if ($LASTEXITCODE -ne 0) { throw "Retention preflight failed" }
```

Check explicit conventional CPython 3.14.11 AMD64, GIL enabled, Git/Chrome, free space and sufficient private nonconcurrent work location. Preserve Python 3.12. Confirm the original R4 work and evidence still exist, identify only its `reviewed-wheelhouse` locally. Do not inspect dataset contents, credentials, browser history or unrelated processes. Do not change global Git settings, host protection, or install software. The six focused wrapper tests passed on the coordinator's Linux environment; the exact Windows run is not yet performed.

## 2. One changed-source freeze — requires separate owner authorization

Run only after the owner explicitly approves **one R5 private freeze**, current upstream verification and the reviewed hub commit. Keep the original R4 work, original/recovery checkouts and the synthetic dataset intact. Provide a new absent private non-synced R5 work directory (its parent must exist) and the existing reviewed R4 wheelhouse. Do not ask the owner to share the paths.

```powershell
$Work = Read-Host "New absent private R5 work directory"
$Wheels = Read-Host "Existing R4 reviewed-wheelhouse directory"
if (Test-Path -LiteralPath $Work) { throw "Preserve existing work" }
py -3.14 -B release/MarketingWebAnalyticsR5/retain_private.py --work $Work --reviewed-wheelhouse $Wheels --owner-authorized-private-test
if ($LASTEXITCODE -ne 0) { throw "Stop: preserve partial outputs; do not retry or continue" }
```

Expected results: `freeze/evidence/frozen-report.json`, `retained-file-ledger.json`, `retention-status.json`, and the actual private `freeze/dist/MarketingWebAnalytics` tree. Validate and report only non-sensitive status, sizes/counts, exact source and recipe commit, report/ledger/EXE SHA-256 digests, and any sanitized failure. Do not upload candidate bytes or any actual local file to GitHub. A preflight, freeze, diagnostic or ledger failure stops all later tests; do not repeat the build or repair tracked files locally.

## 3. Actual owner-controlled acceptance — after successful retention

Use the newly retained R5 executable only. The automated freeze includes the synthetic source/loopback/worker oracle for the changed binary; do not repeat the original standalone R4 compilation or entire historical GUI suite. Verify the changed graphical dialog by entering a small authorized HTTPS site's bare hostname locally. First deny/cancel consent and confirm no task/output/request initiated; then explicitly authorize the same target once, respecting existing scope, robots, pacing, cancellation and retention. Use a small authorized site (the launcher does not expose a custom page-limit control). Verify the graph and local panel, stop and check its actual port is closed. Stop at any concrete failure; do not repeat the crawl. Do not disclose hostname, URL, paths, data or screenshots.

Only after successful HTTPS acceptance and separate owner-controlled Google interaction, follow the original R4 runbook's real Search Console checks: own Desktop OAuth JSON and matching property, deny first (no new completed days), read-only authorization, 1–3 final historical days at least four days before test date, same-range resume/reuse, local persistence and reopen, revocation path, no new token files, port closure. No shared accounts or credentials; never ask an agent to enter or inspect secrets or real results. Report only PASS/FAIL/NOT TESTED and sanitized error class. If owner lacks a suitable authorized test property/client, stop. No private test approval is a general exemption from Google policy or distribution obligations.

No package/rights/release decision is established by these checks. Review the actual changed candidate closure, native/material/license and security obligations, identity/version/assets/privacy/terms, package and installed acceptance before any separate private Store submission.
