# Current release checkpoint

Checkpoint: 2026-12-09, based on the verified r29 handoff and remote PR #6 snapshot. Update this document when the state changes. Read [Store release playbook](STORE_RELEASE_PLAYBOOK.md) for the durable process. This public record deliberately excludes private contracts, local paths, private repositories' content and unsigned binaries.

## Current state

- RegressionLab 1.1.4.0, x64, source `93febf553db4e404ce768859ee9cfb799feba17d`, Store ID 9MWSB69HRS4R.
- DifferentialLab 1.0.1.0, x64, source `7fdbe76883232a09e786b662d0f2e3d077c0b125`, Store ID 9NMFN3JQW7N9.
- [PR #6](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/6) open and draft at `f7d356216fb2c69c41ecbc79b0fc1624d1cca26b`, base at inspection `72f0800d76bef407d4374d4a12142e524a7a72a1`. Its packaging code is not merged. Refresh remote state before integration. Developer authorized integration and controlled local preparation, not public distribution of an arbitrary artifact.
- [Run 48064589648](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/48064589648): both jobs completed successfully on Windows Server 2025. Evidence artifacts 16169616903 and 16168998288 were retained and their SHA-256 values verified in r23; artifact retention is finite. Original unsigned MSIX bytes were **not** retained. No certification, delivery or publication has occurred.

| Evidence | RegressionLab | DifferentialLab |
| --- | --- | --- |
| Artifact SHA-256 | 8061eb0194ad5c59df422c9e5137866ed569d719b2a5ecd8e1b82a6e47eb3089 | e5c6799cae3329700ccfdb4d1de830314667eb14eb83a8caeccff686dfea9bde |
| Historical candidate MSIX SHA-256 | a83fdf0930172ece27d6963ebed5dbc112dba49642a1db2e81bb6ce8adc25c50 | e3ea43cf2a72202bbc1a0dc27e8b8b5eb91db730bc6084109aa66be8f92b64d7 |
| Historical review fingerprint (NOT approved) | f0e8a907300276827c1bc68c14c7333dfbc2c9e3da3481a0ff4fe39b8d074aeb | 3582c4cb4236a465fb7ff8df2d9f4a2aa6003987679886b38d8f6e080056e6fb |
| Reviewed license files/notice checks | 145 | 89 |
| Reviewed DLL/PYD count before → after | 274 → 230 | 192 → 148 |
| WACK mandatory | 12 PASS, 1 DPI WARNING, 0 FAIL | same |
| WACK optional | 9 PASS, 2 FAIL | same |
| Install/start/responsive/uninstall | passed | passed |
| Installed numerical workflow | not verified | not verified |

44 redundant UCRT/API-set copies removed from each package. Actual loaded OS UCRT and original signed app-local REDIST were observed, version 14.52.37029.0, from stable REDIST 14.52.37025 x64 (four DLLs for RegressionLab, three for DifferentialLab). Other DLL/PYD hashes unchanged in the scoped comparison; EXE, base_library.zip, RECORD and package metadata hashes also changed, so no byte-identical build claim. Two network snapshots per process found no TCP/UDP endpoints; not an exhaustive privacy test. Optional WACK findings are archive usage and blocked-executable references, not proof of actual invocation; Microsoft describes optional Desktop Bridge tests as informational for Store onboarding ([official test documentation](https://learn.microsoft.com/en-us/windows/uwp/debug-test-perf/windows-desktop-bridge-app-tests#required-versus-optional-tests)). DPI warning requires consumer scaling review. Authentic startup screenshots are below listing dimensions (872x555 and 520x488).

## Next action: prepare privately on Windows

Use the verified handoff r29, `support/build_private_r29.ps1` and the two matching constraints files, or the byte-identical [repository snapshot](local-build-r29/build_private_r29.ps1) with [RegressionLab constraints](local-build-r29/RegressionLab-constraints-r29.txt) and [DifferentialLab constraints](local-build-r29/DifferentialLab-constraints-r29.txt). Download all three files into the same local directory. This is a pinned bootstrap snapshot, not a general reusable build recipe or a Windows-tested script. It checks CPython 3.12.10 x64, Git, PowerShell 7, exact Visual Studio REDIST 14.52.37025 and MakeAppx 10.0.26100.0; it uses the reviewed PR head, 54/22 version constraints and local output under LOCALAPPDATA by default. It runs builds/tests and reports, and does not upload, sign, install or submit MSIX. Its report may launch a frozen executable. The build host is not the clean acceptance device. Version pins do not lock wheel bytes, SDK or isolated build inputs.

Open PowerShell 7 in the directory containing the three files (the extracted handoff's support directory or the repository snapshot):
```powershell
.\build_private_r29.ps1
```
Return `private-build-summary.json` or the exact error. Do not send binaries or disable protections; if a prerequisite is missing, identify it before installing anything. Review paths for personal data before public posting. If fingerprints differ, investigate exact differences; no automatic approval. Then test the exact reviewed candidate in a clean Windows environment using [functional acceptance](FUNCTIONAL_ACCEPTANCE.md). The script is not yet executed on Windows. Do not redo equivalent CI or seek a support response just to repeat settled documentation.

## Remaining release gates

1. Private build and fresh artifact review; verify actual runtime, licenses/source obligations, relevant downstream terms and publisher authorization. Visual Studio Community entitlement route documented; exact VCLibs applicability not definitively settled. A Store rejection may require a different supported runtime solution.
2. Actual installed numerical, export, settings, DPI, accessibility and privacy checks. Capture valid screenshots. Document untested OS configurations and risks.
3. Refresh current PR head, base, rules/protections and reviews; integrate only after actual prerequisites are satisfied or authoritatively reconciled. The current connector cannot establish branch protection configuration; never bypass it. Keep prior private Desktop repositories until unique work is checked.
4. Final privacy URLs and actual IARC answers; verify Partner Center drafts, package identity, language listings and manual publication control. Use the reviewed exact unsigned package; certification is pending.
5. Record certification/publication evidence and version in this file and README; consolidate private build automation and simplify duplicated scripts only after first release parity.

No additional support request is required by default; no support response exists. No approved release fingerprint, no submitted MSIX, no published app. Prior generic integration approval is not exact distribution approval. Current estimates are in the playbook, not guarantees.
