# Release license checklist

Apply this checklist locally before publishing or updating any Microsoft Store application. A free Store listing is still a distribution of software; it does not remove third-party license or service obligations.

- [ ] Verify the exact source revision, target architecture, application license and all copyright notices.
- [ ] Resolve the actual production dependency graph, including transitive dependencies, native libraries, embedded web assets, fonts, runtimes, and installation tools. Exclude development-only tools unless they are redistributed.
- [ ] Generate a release-specific SBOM and retain the complete upstream license texts and notices alongside the actual distribution artifacts. Check that the installer contains or exposes these notices.
- [ ] Review copyleft and proprietary components explicitly. For LGPL components, document applicable source/offer, modification and relinking or replacement obligations; ensure Store/package terms do not interfere with required rights. Do not distribute incompatible components or unlicensed assets.
- [ ] Review external service terms, attribution, usage limits and commercial-use rules independently of the application license.
- [ ] Inspect and test the final package, record the results and any unresolved issues, and block publication when compliance cannot be established.

## Reuse and scope of prior reviews

Read the current checkpoint and exact evidence before reopening a settled item. Record version-specific conclusions and their sources; reassess changed dependencies/native bytes, release terms, account/trader context, applicable law or new distribution scope, not unchanged facts on every handoff. A publisher-confirmed license acceptance remains evidence of that confirmation (not a substitute for the applicable contract or proof of entitlement for other products). Distinguish source integration, private test distribution and public release. The current app-local CRT review has a favorable conditional REDIST basis but unresolved applicability of the specific Desktop Bridge guidance and downstream acceptance; do not represent it as a blanket clearance or perform speculative migration. Reopen only on material new information or a concrete release decision. Preserve the actual accepted terms and private records rather than exposing contracts or personal data in this repository.

## Preliminary third-party trademark and patent screening (2026-12-29)

This is a dated, non-exhaustive screening, not a freedom-to-operate opinion, trademark clearance, finding of infringement, or release authorization. Rights are territorial; free distribution, an open-source license and Store certification do not remove third-party trademark or patent obligations. Review the intended countries, actual release name, source revision and features before public availability, and record a justified disposition of open questions. Reuse this evidence when the inputs have not changed.

### TransTools name

- The [Spanish OEPM denomination locator](https://consultas2.oepm.es/LocalizadorWeb/busquedaDenominacion) was searched on 2026-12-29 using “contains” TRANSTOOLS: zero results in national marks/trade names and, separately, zero international marks effective in Spain.
- The [EUIPO eSearch](https://euipo.europa.eu/eSearch/) query TRANSTOOLS returned one historical word mark, [TRANSTOOLS CARAVEL, EUTM 001767136](https://euipo.europa.eu/eSearch/#details/trademarks/001767136), classes 9 and 42, filed 20 July 2000, registered 24 July 2001, shown as expired.
- Historical Spanish TRANSTOOLS records [M-1806332 (class 9)](https://www.empresia.es/distintivo/transtools/oepm/m-1806332/) and [M-1806336 (class 42)](https://www.empresia.es/distintivo/transtools/oepm/m-1806336/) are reported expired in 2015 by secondary records. US registration [3588934 (class 39)](https://trademarks.justia.com/784/60/transtools-78460432.html) is reported cancelled in 2019; its current USPTO file was not independently verified.
- An unrelated [translation-software product named TransTools](https://www.translatortools.net/products/transtools) is actively marketed. Identical naming warrants a confusion/similarity and potentially unregistered-rights check; a different function or expired registration is not conclusive.
- **Disposition:** no active matching registration was found in the checked Spain/EU results; there is no evidence here requiring an immediate rename. This is not a comprehensive search of similar marks, unregistered rights, or all jurisdictions (TMview was unavailable). Retain the current name provisionally for preparation. Recheck similarity and relevant software/services classes before public launch or territorial expansion; seek specialist advice if a material conflict remains.

### Message Extraction Pipeline patents

The screening compared published claims with the publicly available [source repository](https://github.com/DOKOS-TAYOS/message-extraction-pipeline), particularly `app/privacy.py`, `app/pipeline.py`, `app/order_task.py`, `app/order_safety.py` and `app/providers.py`. The reviewed approach uses regex/explicit identifiers for masking, per-batch opaque tokens and a local mapping, structured model output, and task-specific restoration/validation. This was not an exact final packaged-revision or jurisdictional legal analysis.

| Patent / application | Relevant claim feature and screening result |
| --- | --- |
| [US9563915B2](https://patents.google.com/patent/US9563915B2/en), related [US9508054B2](https://patents.google.com/patent/US9508054B2/en) (Nielsen) | Template-derived grammar/parsers for message extraction; the reviewed LLM-based pipeline does not appear to generate such grammars. Lower-priority lead, not a non-infringement determination. |
| [US12579311B2](https://patentsgazette.uspto.gov/week11/OG/html/1544-3/US12579311-20260317.html) (Kyndryl, granted 2026-03-17) | Granted claim 1 specifically uses translation into other languages and untranslated fields to identify sensitive data before replacement/restoration; the reviewed regex/identifier approach does not use this translation procedure. Assess granted claims, not just the broader earlier application. |
| [US12566889B2](https://patents.google.com/patent/US12566889B2/en) (Aracor) | Claim 1 involves intercepted document upload, user questions and redaction/restoration of answers through a GUI. The reviewed message-extraction workflow differs. |
| [US12737499B2](https://patents.google.com/patent/US12737499B2/en) (SAP, granted 2026-09-15) | Claims 1, 8 and 15 involve receiving an anonymization template specifying data profiles/types and tools, replacing data with tag structures, LLM preservation and restoration. **Priority US review:** compare all claim elements with actual masking configuration, token handling and output restoration; similarity alone does not establish infringement or claim coverage. |
| [US12818053B2](https://patentsgazette.uspto.gov/week48/OG/html/1553-1/US12818053-20261201.html) (Tata Consultancy Services, granted 2026-12-01) and [EP4664336A1](https://patents.google.com/patent/EP4664336A1/en) (European application) | US claim 1 combines masking/filtering, model/unmasking, further filtering and a contextual correctness score. No such specific scoring algorithm was identified in the reviewed source. The published European claim 1 is broader in its alternative filtering mechanisms; **priority European monitoring**. The indexed EP25175897.5 record showed an examination request, not a grant. The [EPO Register](https://register.epo.org/application?number=EP25175897) could not be verified directly (HTTP 429); confirm current status and any subsequently granted claims. |

Jurisdiction note: the US records are not automatically enforceable in Spain; the identified European application merits separate monitoring. Publication of a European application can have provisional effects subject to local conditions (see [EPC Article 67](https://www.epo.org/en/legal/epc/2020/a67.html) and [Spanish Patent Act Article 154](https://www.boe.es/buscar/act.php?id=BOE-A-2015-8328#a154)); whether those conditions have been met was not verified. Patent family coverage and legal status require confirmation in the relevant official registers.

**Disposition:** no infringement conclusion or blanket clearance. Prioritize a claim-by-claim freedom-to-operate review of SAP before US distribution and Tata's European application before relevant European public availability; also reassess other claims if the implementation changes. Spain-first preparation is a provisional risk-management option, not clearance or a change to the authorized markets; limiting Store availability alone does not resolve questions arising from existing public source distribution. No implementation change, name change, market restriction, build, submission or release is authorized by this record. Reopen on material changes to masking/templates/tokenization, model output handling and filtering, patent grant/status or claims, intended territories, or the actual candidate release scope. Do not repeat an unchanged generic search solely for a handoff.

## Win32 app-local CRT review

- [ ] Verify the actual redistribution entitlement under the developer's applicable Visual Studio license. The runner's installation and successful Authenticode validation do not establish this right. Review the REDIST list for the actual product generation ([2022](https://learn.microsoft.com/en-us/visualstudio/releases/2022/redistribution) or [2026](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution)) and its referenced license terms; no debug or preview binaries may be distributed.
- [ ] Resolve the applicability of the [Desktop Bridge framework requirement](https://learn.microsoft.com/en-us/troubleshoot/developer/visualstudio/cpp/libraries/c-runtime-packages-desktop-bridge) to the explicit [Win32 application model](https://learn.microsoft.com/en-us/windows/msix/desktop/desktop-to-uwp-behind-the-scenes). A successful WACK result alone does not establish an exception.
- [ ] Review the unmodified REDIST signatures and hashes, actual manifest, and the notice of modified third-party binaries (including Apache-2.0 obligations for PyArrow). Check the original upstream notices remain present, and review exact native dependency provenance and source obligations.
- [ ] Verify the actual final inventory excludes the redundant UCRT/API-set copies and the supported Windows baseline supplies the required system symbols; retain the build-host resolution report and check an actual clean consumer device.
- [ ] Validate the installed numerical workflows, actual runtime loading and writable data locations; review the final WACK report, warnings and optional findings. Do not use any experimental fingerprint as an approval.

For TNE, the r120 exact official Community 2022 reference match is recorded in [the private handoff](docs/TNE_PRIVATE_BUILD.md#exact-community-2022-reference-matched-r120). The remaining release/license conditions are distinct from binary comparison. Do not repeat it or infer a license for other app/runtime versions. The [submission preparation](docs/TNE_SUBMISSION_PREPARATION.md) records the proposed limited deployment, servicing responsibility, notice review and draft metadata; none authorizes a submission.

## Application-specific checks

| Application | Additional checks |
| --- | --- |
| RegressionLab and DifferentialLab | Verify Python, Tcl/Tk, NumPy/SciPy native binaries and all packaged licenses for the actual desktop build. |
| PickCounter (if published) | Check OpenCV wheel's third-party licenses and FFmpeg build, including any LGPL source and replacement/relinking requirements. |
| sunny-places (if published) | Display OpenStreetMap and Open-Meteo attribution as applicable; ensure the selected API terms permit the intended use and traffic. |
| Sun-Glare-Aware-Router (if published) | Verify OSM attribution and the terms of each routing, tile and geocoding service; a public demo endpoint is not necessarily suitable for production. |
| Marketing Web Analytics (if published) | Review bundled sql.js/WASM notices, other third-party assets, optional model terms, and authorized data/API usage. |

For references, start with the actual upstream license texts and [OpenStreetMap copyright and attribution](https://www.openstreetmap.org/copyright), [Open-Meteo terms](https://open-meteo.com/en/terms), and [FFmpeg legal information](https://ffmpeg.org/legal.html). Check the current terms at release time.

This checklist is an operational gate, not evidence that any application or installer has already passed it. No new GitHub Actions workflow is required.
