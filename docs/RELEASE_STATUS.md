# Current release checkpoint

Checkpoint: 2026-12-09, based on verified r30 local evidence and CI run 48396586403. Update this document when the state changes. Read [Store release playbook](STORE_RELEASE_PLAYBOOK.md) for the durable process. This public record deliberately excludes private contracts, local paths, private repositories' content and unsigned binaries.

## Current state

- RegressionLab 1.1.4.0, x64, source `93febf553db4e404ce768859ee9cfb799feba17d`, Store ID 9MWSB69HRS4R.
- DifferentialLab 1.0.1.0, x64, source `7fdbe76883232a09e786b662d0f2e3d077c0b125`, Store ID 9NMFN3JQW7N9.
- [PR #6](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/6) open and draft at `cf3a22259a53e9e239c82091ff945cdbcdd8d823`, PR base reported `72f0800d76bef407d4374d4a12142e524a7a72a1`; actual main before this documentation update `cf9700bce731f0d4b77d4f9f114389c82c12f7bb`. Its packaging code is not merged. Refresh remote state before integration. Developer authorized integration and controlled local preparation, not public distribution of an arbitrary artifact.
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

## Current local candidates (r30, 2026-12-09)

The private build was executed on Windows with PowerShell 7.7.1 and RemoteSigned; the original script was verified by SHA-256 and individually unblocked. RegressionLab built and normalized successfully but the unpackaged startup smoke failed at subprocess.Popen with WinError 4551 (application-control policy). No host protection was changed. Recovery r30 reused its existing MSIX and built DifferentialLab, collecting static evidence without launching either frozen executable. The maintainer returned a complete 17-entry evidence ZIP (SHA-256 `591aad332bda99ab2c46c706ab56e689144f9ad35be8f3870c9746fe3c9f72ea`); archive CRC checked. Raw packages remain private and were not transferred. Do not rerun the historical r29 bootstrap merely to reproduce the block.

| Local evidence | RegressionLab | DifferentialLab |
| --- | --- | --- |
| Unsigned MSIX SHA-256 (reported) | `13b33a5595157d2886ecbf7b1192714fbda97ad25f4e08e6cc4316b538f2e777` | `bc52333824b2f2302a4313cb9eb15c18e55910280a715d92549233802ace952e` |
| Review fingerprint (not approved for distribution) | `6e086b969b581825b3b0427e231046b8e74e7fa42a5c70a549da5dafc2353aca` | `32e3a794f0d0422fcb099f77bde63885343084eab6c864cb28b1fbdbe5039c97` |
| Package file inventory | 2763 | 1996 |
| Native DLL/PYD files | 230 | 148 |
| Retained review notice files | 145 | 89 |
| Startup | blocked (4551) | not run |
| Installed GUI, WACK on these exact candidates | pending | pending |

Independently recomputed both canonical JSON scope fingerprints and verified all retained license archive entries against their recorded SHA-256 values. Compared with run 48064589648: same source recipe/patch, Python, dependency version list, all final native DLL/PYD and review notice hashes, manifest, packaging input scope, binary modification notice, modified consumers and original REDIST identity/signature hashes (14.52.37029.0). Both scopes differ only in original NumPy wheel RECORD hash (same alias row) and the removed runtime path list: 41 rather than 44, three paths absent from the initial local payload relative to CI (`api-ms-win-core-fibers-l1-1-1.dll`, `api-ms-win-core-kernel32-legacy-l1-1-1.dll`, `api-ms-win-core-sysinfo-l1-2-0.dll`). All are absent in both final payloads. Normal/delay import resolution and reviewed dynamic reference reports are identical across the two environments. The complete reported final package inventories have no added/removed paths; exactly five changed hashes per application: its EXE, `_internal/base_library.zip`, `_internal/numpy-2.5.5.dist-info/RECORD`, `AppxBlockMap.xml`, and `[Content_Types].xml`. No byte-identical build or unexplained RECORD root-cause claim. This is a favorable static delta review, not new license approval or installed behavior evidence. MSIX digests are reported by the local collector, not independently recomputed from raw bytes here.

## Latest CI acceptance: run 48396586403 (2026-12-09)

Both jobs completed successfully on Windows Server 2025, and the 35 central tests passed in each. RegressionLab source tests: 318 passed. Downloaded both evidence ZIPs and verified SHA-256 and archive integrity; no MSIX uploaded. Recomputed canonical license scope fingerprints. Exact unsigned package digests are recorded in the reports, not independently recomputed from package bytes.

| CI evidence | RegressionLab | DifferentialLab |
| --- | --- | --- |
| Job | 148634521441 | 148634520746 |
| Evidence artifact | 16333161512 | 16331043504 |
| Evidence archive SHA-256 | `760c39778cdcc6dc390898ca52e649306409fb5fc5da7c582c7427a38d20de21` | `f6941517d7d0b87475e017b4f65ff594eee10d3f559f1c1ce88dc74ba1120c6d` |
| Unsigned candidate SHA-256 (reported) | `6f880da39126bd84dbd491d967924b035a8c0fd3121a3d6b3c65edc0529a3edd` | `e3e3ec1d8c5b2ec528bf2621f7901af1f63018fe94cbcbea53253909e4fb2aa5` |
| License fingerprint (NOT approved) | `0dbdcdb088ed0bfbf4a276cf3e553b8a37973e41b3dab436d587e3e64c91a0a4` | `8dcc1531a3245c04eebbb9b662b20b5ac4968dacbcb5b9f5b3bb64f1cd0e1b46` |
| Install/start/uninstall | passed | passed |
| Installed numerical smoke | passed: slope 2.0, intercept 3.0; fresh copied result Text widget | solver succeeded: RK45, 1000 points, 188 evaluations; independent CSV oracle not verified |
| WACK | 12 mandatory PASS, 1 DPI WARNING; 9 optional PASS, 2 optional FAIL | same |

The actual RegressionLab result equation is y=2.0x+3.0. Generated plot `fit_store_acceptance_linear.png`, 27230 bytes, SHA-256 `4e418ababccb16c8e1bb9923c812c5f1e55befdbaf003cffb466a20b0aa5e6e9`. This passes the bounded installed smoke, not the entire consumer acceptance protocol. DifferentialLab solved the default Riccati equation with rtol 1e-8, atol 1e-10 and displayed Results; the automation selected an early visible results window (HWND 328372, not foreground, no owner), then failed to establish foreground. Later diagnostics show the same titled result as HWND 66444 with the expected owner and foreground. This is direct evidence of a transient-window/handle transition; wait for stable eligible matching foreground and reacquire by title/process before capture and Export CSV. Do not relax the independent oracle. Both apps had two empty TCP/UDP snapshots, not full network tracing. WACK findings are unchanged from prior run.

Compared with r30: all native DLL/PYD hashes and source recipe/patch, Python, manifest, original REDIST identity and modified consumers match for both. DifferentialLab dependency and license-file lists match; five package paths have changed hashes (EXE, base_library.zip, NumPy RECORD, AppxBlockMap.xml, [Content_Types].xml), none added or removed. RegressionLab resolved narwhals 2.31.0 vs local 2.30.0 and protobuf 7.37.0 vs local 7.36.2; corresponding license path versions changed but their contents' SHA-256 values match. The build-environment notice also changed, in addition to the five paths above. Both scopes differ in installed_workflow.py hash, NumPy RECORD and removed system-runtime path list; RegressionLab additionally in dependency versions and license inventory. These differences are not evidence of byte-identical builds or exact local-candidate acceptance. Do not transfer a newer CI fingerprint to an older local package.

## Next action: evidence-only CI, then Store-signed private consumer acceptance

The maintainer uses Windows Home (no Windows Sandbox) and explicitly approved using public GitHub Actions for evidence-only validation instead of a local VM. Keep existing r30 unsigned bytes private and unchanged. No public binary delivery, including the gated workflow_dispatch delivery path. Finish DifferentialLab's Riccati CSV validation with bounded stable foreground/handle reacquisition; avoid rerunning RegressionLab solely to repeat its successful scientific smoke. The current PR trigger builds both; prefer a scoped evidence-only validation if supported and justified, without weakening required CI. Review actual package/dependency differences. Then close exact distribution/terms/privacy/Partner Center gates, submit the reviewed local candidates via the authorized Store private-audience route with manual publication control, and test the Store-signed installations on consumer Windows Home before broader publication. Verify applicable current Store audience settings and terms before submission; no actual submission authorized/executed at this checkpoint. A separate local VM is not mandatory under this strategy. Never disable SAC or other protections.

The r29 local bootstrap and r31 Sandbox procedure are historical, not next actions. Recovery r30 succeeded on the maintainer's machine. Do not rebuild existing local candidates merely to repeat the application-control block.

## Remaining release gates

1. Private build completed; static delta reviewed. Exact distribution authorization, actual candidate validation and applicable downstream terms remain pending. Visual Studio Community entitlement route documented; exact VCLibs applicability not definitively settled. A Store rejection may require a different supported runtime solution.
2. RegressionLab bounded installed CI smoke passed; DifferentialLab solver completed but independent CSV validation remains pending. Both exact local Store candidates still need consumer acceptance, settings, exports, DPI, accessibility and privacy checks. Capture valid listing screenshots and document untested configurations.
3. Refresh current PR head, base, rules/protections and reviews; integrate only after actual prerequisites are satisfied or authoritatively reconciled. Main protection summary and repository rulesets were queried successfully during r30 (no protection/visible rulesets); refresh at integration, and never bypass required checks or reviews. Keep prior private Desktop repositories until unique work is checked.
4. Final privacy URLs and actual IARC answers; verify Partner Center drafts, package identity, language listings and manual publication control. Use the reviewed exact unsigned package; certification is pending.
5. Record certification/publication evidence and version in this file and README; consolidate private build automation and simplify duplicated scripts only after first release parity.

No additional support request is required by default; no support response exists. No approved release fingerprint, no submitted MSIX, no published app. Prior generic integration approval is not exact distribution approval. Current estimates are in the playbook, not guarantees.
