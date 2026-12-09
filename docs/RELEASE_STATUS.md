# Current release checkpoint

Checkpoint: 2026-12-09, based on verified r30 local evidence and completed CI run 48407864815. Update this document when the state changes. Read [Store release playbook](STORE_RELEASE_PLAYBOOK.md) for the durable process. This public record deliberately excludes private contracts, local paths, private repositories' content and unsigned binaries.

## Current state

- RegressionLab 1.1.4.0, x64, source `93febf553db4e404ce768859ee9cfb799feba17d`, Store ID 9MWSB69HRS4R.
- DifferentialLab 1.0.1.0, x64, source `7fdbe76883232a09e786b662d0f2e3d077c0b125`, Store ID 9NMFN3JQW7N9.
- [PR #6](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/6) open and draft at `c054e8d6cf56ae106242713e374773ff8cf8fe5d`, PR base reported `72f0800d76bef407d4374d4a12142e524a7a72a1`; actual main before this documentation update `c96aef0e4320a7b46db4264af4f9189d60399a63`. Its packaging code is not merged. Refresh remote state before integration. Developer authorized integration and controlled local preparation, not public distribution of an arbitrary artifact.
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

## Latest CI acceptance: run 48407864815 (2026-12-09)

[Both jobs](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/48407864815) completed successfully on Windows Server 2025 Datacenter, build 26100. Both actual installed scientific smoke tests passed. 50 central tests passed in each job; RegressionLab source tests: 318 passed. Both evidence ZIPs independently SHA-256 and CRC checked, canonical scope fingerprints recomputed, and all 145/89 retained notice hashes verified. No raw unsigned MSIX retained; its reported digest is not independently recomputed here.

| CI evidence | RegressionLab | DifferentialLab |
| --- | --- | --- |
| Job | 148675012973 | 148675012445 |
| Evidence artifact | 16337956027 | 16336842439 |
| Evidence archive SHA-256 | `101ded68c429e134ebe906a186e4758f075a113ba1e4951df4a258ce88f22d85` | `baf3a878b21f5f382b535797511cf9dcebd98fac92af901be635d25f8048e2b8` |
| Unsigned candidate SHA-256 (reported) | `fffa3f5b89ba25accf9b7bba8a21ee6e20915fb7af242c1ebeafea3472965dc4` | `16293f2161e5523106a5c45ec39f96f2a04deed61f378b34a4d5f9729a21bfda` |
| License fingerprint (NOT approved) | `32cf7b43463d8485d076b0516c46cda593049ad25c57a7a931888d97d27cbd96` | `fd06462f228ef1ec3b9dbd8e175ecf2fb4540cfddcae36c894f666592bd3b277` |
| Install/start/uninstall | passed | passed |
| Installed numerical smoke | passed: slope 2.0, intercept 3.0; fresh copied result Text widget | passed: 1000 Riccati solution and derivative samples |
| WACK (XML inspected) | 12 mandatory PASS, 1 DPI WARNING; 9 optional PASS, 2 optional FAIL | same |

RegressionLab generated plot SHA-256 `4e418ababccb16c8e1bb9923c812c5f1e55befdbaf003cffb466a20b0aa5e6e9` (27230 bytes). DifferentialLab exported exact synthetic CSV (56914 bytes; SHA-256 `a0744bbe2ca5b7fb26668f1af24cb8fb41f2d734d126a27631bd0d5e8fbee564`). Independently decoded and revalidated every row: x,f0,f1 are domain, solution, derivative; 1000 finite ordered samples on [0,5]. Maximum absolute solution error 1.893512395767516e-7; derivative error 1.3346991512008799e-8; both within 0.002. Endpoint 5.963542355189126. The prior transient-window issue and CSV schema mismatch are resolved. Keep these observed results, not just green job status. Both actual installed processes had expected app-local CRT hashes; two empty TCP/UDP snapshots per app are not exhaustive network tracing.

Compared with r30: all final native DLL/PYD hashes match both local packages. Scope changes are packaging inputs, original NumPy RECORD and removed system-runtime path list; RegressionLab additionally resolved narwhals 2.31.0 vs local 2.30.0 and protobuf 7.37.0 vs local 7.36.2. Their versioned license paths changed but notice content hashes match. RegressionLab has two removed/two added license paths, and changed EXE, base_library.zip, NumPy RECORD, package metadata and build-environment notice. DifferentialLab dependency and license-file lists match, and only the five previously recorded package paths differ in hash. No byte-identical build or exact local-candidate installed acceptance claim. Do not copy CI fingerprints to r30.

All retained authentic screenshots are below the current desktop listing minimum of 1366x768 (largest functional captures: RegressionLab 1044x706, DifferentialLab 937x691). They are functional evidence, not listing-ready assets. Obtain genuine adequately sized captures of the same desktop UI (a normal source development session is acceptable for representative listing images, not proof of installed MSIX behavior). Do not enlarge or fabricate screenshots. Confirm actual locale/listing fields.

## Next action: prepare restricted Store submission, not another equivalent CI

The maintainer uses Windows Home and approved evidence-only GitHub Actions followed by Store-signed private-audience consumer testing. The bounded installed recipe smoke now passes for both apps; no equivalent build needed merely to repeat it. Retain the exact r30 unsigned bytes privately and verify their hashes/identity before upload. The legacy gated manual public artifact delivery path is not authorized by this plan. No distribution approval has been granted. Close remaining publisher/REDIST terms review, privacy notice review, actual IARC and listing assets. Microsoft's [private audience guidance](https://learn.microsoft.com/windows/apps/publish/publish-your-app/msix/visibility-options) requires selecting Private audience at the first submission, specifying a known group with the maintainer's personal Microsoft account, and not scheduling public release; Public audience cannot later be changed back to Private. Use manual publishing hold, verify portal before any submission, then obtain certification and explicitly publish only to that private audience. After installing the Store-signed packages on consumer Windows, finish [consumer acceptance](FUNCTIONAL_ACCEPTANCE.md), then request separate approval to broaden audience. Private audience does not eliminate redistribution/license/Store obligations. A local VM is not mandatory under this route. Never weaken SAC or signing policy.

The r29 local bootstrap and r31 Sandbox procedure are historical. Recovery r30 succeeded on the maintainer's machine. Do not rebuild existing local candidates merely to repeat the application-control block.

## Remaining release gates

1. Private build completed; static delta reviewed. Exact distribution authorization, actual candidate validation and applicable downstream terms remain pending. Visual Studio Community entitlement route documented; exact VCLibs applicability not definitively settled. A Store rejection may require a different supported runtime solution.
2. Both bounded installed CI numerical smoke tests passed, including actual DifferentialLab CSV export. Exact local Store candidates still need consumer acceptance, additional workflows, settings, DPI, accessibility and privacy checks. Obtain listing-valid screenshots before submission; document untested configurations.
3. Refresh current PR head, base, rules/protections and reviews; integrate only after actual prerequisites are satisfied or authoritatively reconciled. Main protection summary and repository rulesets were queried successfully during r30 (no protection/visible rulesets); refresh at integration, and never bypass required checks or reviews. Keep prior private Desktop repositories until unique work is checked.
4. Final privacy URLs and actual IARC answers; verify Partner Center drafts, package identity, language listings and manual publication control. Use the reviewed exact unsigned package; certification is pending.
5. Record certification/publication evidence and version in this file and README; consolidate private build automation and simplify duplicated scripts only after first release parity.

No additional support request is required by default; no support response exists. No approved release fingerprint, no submitted MSIX, no published app. Prior generic integration approval is not exact distribution approval. Current estimates are in the playbook, not guarantees.
