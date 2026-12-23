# Marketing Web Analytics: independent Windows distribution diagnostic

Status 2026-12-23: the canonical [upstream PR #101](https://github.com/DOKOS-TAYOS/Marketing_web_analytics/pull/101) remains a draft. The immutable [source pin](source_pin.json) identifies its tested development input, not a released version. Neither the ongoing AI experiment nor other Store work is a dependency. Do not assign Store identity, version, listing, signing or submission on the basis of this diagnostic.

## Product and responsibility boundary

The initial source preview offers an offline synthetic demo, opening an existing graph and optional one-property SQLite dataset, and a bounded authorized HTTPS crawler. It starts an authenticated read-only loopback panel with random session credentials. No publisher-operated servers, hosted proxies, external accounts, credential sharing, paid calls, collection of customer data, model weights, model downloads, AI profiles or provider configurations are allowed in this diagnostic. Direct Search Console collection, persistent site management, model setup and optional intelligence remain separate upstream increments. Future external integrations must use only the operator's own accounts/credentials and direct connections; neither the hub nor the publisher intermediates their traffic. The original source stays authoritative for launcher, crawler, browser and credentials behavior. This hub owns the freeze and later MSIX distribution only.

## Evidence-only Windows diagnostic

The narrow PR workflow uses Windows x64, the existing CPython 3.12.10 / PyInstaller 6.22.3 diagnostic baseline, original public source pin, exact server-extra wheels and a hash-verified offline install. It reuses the wheelhouse recorder from TransTools; no duplicate wheel collector, native rewrite or optional inference dependencies are introduced. This Python baseline is a diagnostic comparison, not a servicing or release selection. The branch does not alter the shared Store build matrix, and will not produce or upload an MSIX, executable, model or raw wheel. Public Actions retains only synthetic JSON and lock metadata for seven days.

Equivalent private diagnostic command from a fresh hub checkout, with approved trusted x64 CPython 3.12.10, Git and PowerShell installed. No existing workspace may be reused. Do not run if the Windows runner has already established the necessary identical evidence.

```powershell
$Work = Join-Path $env:LOCALAPPDATA ('MWA-Diagnostic-' + [guid]::NewGuid().ToString('N'))
py -3.12 preflight/MarketingWebAnalyticsMSIX/preflight.py --work $Work
if ($LASTEXITCODE -ne 0) { throw 'Diagnostic failed' }
```

This produces a temporary **console-mode one-folder** freeze (not an installer), necessary for the existing private HTTP worker's standard input/output pipes. The freeze tests the synthetic actual executable, checks web resources against the upstream source bytes, requires unauthenticated access denial and normal authorized API access, verifies 29 clicks / 570 impressions plus CTR and weighted position and confirms no data mutation, no model profiles, and clean panel shutdown. It invokes the actual frozen worker with a denied literal-IP seed: no DNS or website traffic should be needed. The test does not exercise a live authorized crawl or prove all network behavior. A later release may improve console presentation only if the worker protocol and real browser opening remain validated. Do not switch to a windowless entry point without preserving the worker pipes. The package list, exact source pin, wheel/native-member candidates, lock and frozen SHA-256 ledger are recorded; component notices, rights, PE runtime and recipient delivery still need review of final selected bytes.

## Ordered gates for a Store candidate

1. Coordinate exact-head upstream tests and independent AI work; inspect the diagnostic and fix only concrete defects in the correct repository. Re-pin integrated source rather than distribute the draft. Reuse unchanged evidence where applicable.
2. Define first public product scope after non-model feature acceptance; evaluate user-owned Google Desktop OAuth and profile persistence separately, with actual privacy/data boundaries. No GPU or provider tests are required for initial non-model work.
3. Select appropriate supported, serviced runtime and review the exact final wheels, embedded modules and PE imports/rights/notice/source obligations. Do not extrapolate rights or apply import normalization from previous apps blindly.
4. Reserve a genuine Store identity and version only when required. Reuse central manifest/evidence/acceptance tooling and verified resources where suitable. Apply [mandatory compliance](../../docs/STORE_RELEASE_PLAYBOOK.md#mandatory-release-compliance) and [license checklist](../../RELEASE_LICENSE_CHECKLIST.md), with evidence for each applicable gate or justified non-applicability.
5. Retain one authorized private candidate; verify installed application launch, real browser handoff, user-directory writes and preservation, synthetic oracle, restart/cancel, keyboard/contrast/accessibility, clean target OS, update/uninstall, exact rights and user transparency. A GitHub Server runner result is not a consumer Windows installation or a Store certification. Never weaken local signing/security policy. Seek separate exact-artifact, certification, private-availability and public-distribution approvals.
