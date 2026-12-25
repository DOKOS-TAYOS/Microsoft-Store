# Store security maintenance and compliance worklist

## Scope and operation

This is the ongoing cross-application maintenance ledger, complementary to (not replacing) [release status](RELEASE_STATUS.md), the [mandatory 20-item compliance checklist](STORE_RELEASE_PLAYBOOK.md#mandatory-release-compliance) and [release-license gate](../RELEASE_LICENSE_CHECKLIST.md). It covers the two published Store applications and all four additional current Store tracks; source/web editions, build inputs, candidate packages and actually distributed bytes must remain distinct. Do not unarchive the original scientific repositories solely to obtain Store dependency surveillance. Unarchive a source project only if an approved shared fix or active source-support decision requires it.

### Automated surveillance

- The [version inventory](../security/inventory.json) starts with nine independently scoped records for six apps. Each records an immutable public evidence ref/path and SHA-256; it records historical constraints, diagnostic or candidate metadata as such. It includes a conservative distinction between known build/freezer environment packages and potential runtime inputs. Neither label verifies frozen inclusion. Never overwrite the published record with a proposed update. On each new application, candidate or release, register the version, provenance, exact sanitized SBOM/production versions, native CPEs where supported, evidence digest and coverage gaps before distribution. Keep an older version while it remains relevant to installed users; retire it only with a documented decision.
- `Store security surveillance`: daily OSV queries of deduplicated exact PyPI versions; Sunday runs additionally query NVD for registered exact native component versions. A PyPI metadata watch checks for non-yanked conventional x64 Windows wheels for the specific Pillow fixed version; availability is a review signal only. No packages, models or app data are downloaded. No executable from the application is run. Native mapping covers the listed CPython versions and CPython 3.12.10-associated OpenSSL/zlib references, not all embedded libraries. NVD results are CPE matches, not proof of actual Windows payload applicability. This product uses NVD API data but is not endorsed or certified by NVD.
- PR checks are offline and restricted to surveillance paths. Main changes and schedules run an actual lookup; manual dispatch can include native queries. No existing package/Windows workflow is altered, triggered by these files, or called from surveillance. No automated issue publication, patch, rebuild, package upload, Store publication or alert dismissal. All lookup inputs are already public version identifiers; reports must contain no private payloads, real files or credentials.
- Read the Actions run summary. Exit 0 = completed selected queries without matching advisories or fixed-release signal, **not** absence of vulnerabilities. Exit 1 = match or fixed-version metadata requires review. Exit 2 = incomplete provider check: do not infer zero findings. Historical matches may repeat until triaged; deduplication is by exact component/version within each run. The job deliberately remains red for unresolved matches rather than silently waiving them. Use the existing release checkpoint for decisions; no public posting of exploitability analysis.
- Dependabot configuration covers this hub's GitHub Actions only (weekly routine majors per DIK standard). The vendor locks are reviewed release evidence, not automatically updatable source manifests. Security updates and alerts are independent settings; verify their actual enabled state and review PRs before merging. Existing source repositories retain their own maintenance policies.
- Configure Actions notifications for failed runs and check the scheduled run history at least monthly; public repositories can have schedules disabled after inactivity. First scheduled execution and delivery of notifications must be verified, not assumed from the YAML. Review uncovered native/vendor sources at least weekly alongside the report: Microsoft's MSRC/Visual C++ servicing, CPython security release notes, OpenSSL, Expat, Tcl/Tk, zlib, native wheel-vendored libraries/BLAS/compiler runtimes, PyInstaller and any app-specific binaries (e.g. llama.cpp, WebView2, libsndfile/soxr). Do not claim automatic CPE coverage for unregistered or unresolved versions. Add mappings only with provenance; record upstream notices missing from NVD/OSV. See [OSV querybatch](https://google.github.io/osv.dev/post-v1-querybatch/), [NVD](https://nvd.nist.gov/developers/vulnerabilities), [GitHub schedule limitations](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows), [MSRC](https://msrc.microsoft.com/update-guide/) and [Python security releases](https://www.python.org/downloads/).

### Run locally (Python 3.12+, no package installation)

From the hub root, on Windows PowerShell or Linux:

```sh
python security/monitor.py --validate
python -m unittest discover -s security -v
python security/monitor.py --native --out security-report.json
```

The first two commands are offline; the final command sends public component versions to OSV/NVD/PyPI over TLS and writes a JSON report. Omit `--native` for the daily lightweight check. Report files are local; do not commit them or the original private SBOM. The NVD check is rate-paced and can take longer. If a service fails, review the incomplete report and retry only as justified. A newly released wheel is not a vetted candidate.

## Priority worklist — shared across Store editions

Mark checked only with attributable evidence at the applicable scope. P0 = immediate security/operational review, P1 = release/legal gate, P2 = targeted improvement. The owner may use a permitted local Codex Windows session for evidence requiring the actual installed device/retained files. No task here authorizes package regeneration, installation, submission or terms acceptance.

### P0 — surveillance and remediation

- [x] Establish recorded component/version surveillance for the six active Store tracks (reference and candidate metadata, not exact payload clearance).
- [ ] Verify first live scheduled run, alert delivery, enabled Dependabot alerts/security updates, CodeQL and secret scanning applicability; inspect authenticated security panels and review branch protection/required checks. Confirm monthly schedule heartbeat.
- [ ] Bind the two published MSIX versions to sanitized exact r65b final production/native inventories and package SHA-256 from the private r77 archive or permitted installed evidence. Do not reconstruct or remove the owner's installation to obtain those bytes. **Local Windows / owner evidence if unavailable remotely.**
- [ ] For CVE-2026-137940, verify actual Pillow/PIL.ImageMath/_imagingmath and feature reachability separately in each. Check authoritative fixed wheel availability; select compatible fixed inputs only after technical review. Do not equate opening an image with this vulnerability.
- [ ] Review CPython 3.12.10 servicing delta, OpenSSL, Expat, zlib, Tcl/Tk, CRT/BLAS and wheel-native closure versus available maintained components. Keep OS-provided and frozen app-local runtimes distinct; record security disposition and evidence per release. No blanket migration or waiver.
- [ ] Establish private vulnerability reporting availability, supported-version/support-period decision, responsible maintainer and proportionate incident response, severity/reachability triage, disclosure and fix verification. If applicable, document personal-data breaches and assess AEPD/RGPD (including 72-hour reporting where required), Microsoft reporting and CRA timelines independently. No private customer files in GitHub.
- [ ] Decide whether a targeted fix belongs in canonical source or Store adaptation. Only unarchive a source repo when justified; never auto-merge dependency PRs or regenerate a package for a version-match alone. Confirm current exact checks, then distinct build/retention/publication authorizations.

### P1 — legal, distributor and product gates

- [ ] Maintain the full per-release 20-item checklist: privacy, terms, refunds, cookies/notice, form consent, minimization, third-party rights/security, non-deceptive design, prices, reviews, truthful claims, alt text, contrast, keyboard, publisher identity, parental consent, marketing opt-out, asset rights and data deletion. Record PASS/PENDING/N/A with evidence, not broad assumed exemptions. Verify live listing, localized additional terms, IARC, capabilities, privacy/support URLs, actual markets and applicable declarations.
- [ ] Resolve remaining conditional Visual Studio Community/REDIST obligations, Desktop Bridge VCLibs applicability and downstream license protection/assent; retain actual authorized license/notice evidence privately. Assess native modification and source/relinking obligations, Certifi MPL, runtimes/fonts/assets and third-party rights from actual payload. No blanket clearance based on certification or MIT.
- [ ] Document app-specific CRA commercial/noncommercial scope and incident obligations, EU/Spanish marketplace developer/trader status, applicable consumer/accessibility law; revisit if scope, pricing, service integration, market or monetization changes. Verify actual Partner Center account/agreements only in authorized owner session. Do not re-request unchanged confirmed facts.
- [ ] Clarify Spanish privacy wording for RegressionLab/DifferentialLab as intended use, not guaranteed rejection of identifying data. Verify actual privacy behavior, support provider roles, legitimate-interest assessment, 90-day deletion practice, rights/retention and data breach procedure. Distinguish local files/export/backup from DPAPI-managed preferences. Review standalone/web distribution separately: RegressionLab Streamlit file uploads, host data practices, cookies and terms are not covered by Store privacy notice.
- [ ] Review each external provider independently (authorized data access, controller roles, terms, API quotas/charges, consent, deletion, offline behavior); avoid treating localhost or explicit external links as cloud processing. Verify no hidden analytics/telemetry, credentials or sensitive diagnostics in packaged or hosted product.

### P2 — acceptance and presentation

- [ ] Preserve prior installed functional evidence; only target actual missing cases or changed inputs. Confirm external account acquisition/search, live versions and listing details; capture authentic metadata/screenshots. Do not resubmit a metadata-only update with new binaries unnecessarily.
- [ ] Verify keyboard/focus, accessible labels/text alternatives, screen reader, contrast, scaling and modal interactions; do not declare full accessibility until tested; record applicability of legal requirements.
- [ ] Test safe preference migration/cancellation/fallback, uninstall, update preservation, writable paths and actual network/runtime loading on permitted disposable data/devices when a relevant release or incident demands it. Keep window startup, representative functional tests, certification and legal review distinct.

## Application-specific checkpoints

| Application | Current security/compliance focus | Where to continue |
| --- | --- | --- |
| DifferentialLab | Published 1.0.2.0 reference; exact Pillow/CPython/native inventory, privacy precision, CRT rights, accessibility limits. | r65b/r77 and installed evidence in release status; targeted local review only. |
| RegressionLab | Published 1.1.5.0 reference; same exact payload review plus Certifi, Streamlit separation, spreadsheet input and export. | r65b/r77 and separate hosted web assessment. |
| Tensor Network Editor | Certified candidate held; historical and proposed CP314 inputs separately; Pillow/maintained runtime, exact archive/rights and private installed acceptance. | TNE private build and submission guides; no dependency on TT schedule. |
| TransTools | Historical and CP314 metadata candidate inputs separately; Pillow, native rights/servicing, draft source security CI and sensitive-data/intended-purpose gates. | TT intended purpose, native and private build documentation; no Store behavior leaked into standalone. |
| Marketing Web Analytics | Exact R4 34-wheel reference, final R5 review; authorized Search Console/crawl, privacy, service terms and real final inventory. | Independent R4/R5 branch and checkpoint; no model in first edition. |
| Message Extraction Pipeline | Historic diagnostic and proposed CP314 closure; local/model runtime separately, artwork-only tools, privacy/terms, external processes and exact final payload. | Independent PR #109 and current source/Windows preflight; avoid unauthorized connectors or data. |

Before adding any future app, enroll its explicit release/candidate snapshots and application-specific checklist; the registry is not a blanket claim about every unrelated repository. Revisit this worklist after material progress, without repeating unchanged builds or settled evidence.
