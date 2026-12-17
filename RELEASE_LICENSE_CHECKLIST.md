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
