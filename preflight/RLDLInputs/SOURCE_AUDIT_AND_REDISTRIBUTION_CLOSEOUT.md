# RL/DL release decision preparation — 2026-12-26

This is a package-free closeout for the approved RegressionLab 1.2.0
and DifferentialLab 1.1.0, respectively Store 1.2.0.0 and 1.1.0.0.
No source merge, release, change to branch protections, audit dismissal,
construction or distribution is authorized here.

## 1. Source security and actual GitHub protections

Fresh GitHub checks on the exact draft heads give the following:

| App | Exact head | Functional required check | Dependency audit |
| --- | --- | --- | --- |
| [RegressionLab #50](https://github.com/DOKOS-TAYOS/RegressionLab/pull/50) | `4d8138ffb8a7519056be0eadc95f6fbf907e35ab` | [required-pr-ci PASS](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/51961278956/job/160655567886) | [Python 3.14 FAIL](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/51961278980/job/160654904522) |
| [DifferentialLab #39](https://github.com/DOKOS-TAYOS/DifferentialLab/pull/39) | `0e467332520112c97489b0790cb14ed1534713af` | [required-pr-ci PASS](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51961305845/job/160657026680) | [Python 3.12 FAIL](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51961305843/job/160654989976), [3.14 FAIL](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/51961305843/job/160654989509) |

Read the three audit job logs, not just their conclusions. All dependency
installation steps succeeded. Each pip-audit 2.10.1 run reported exactly
one known vulnerability in one package, Pillow 13.0.0 CVE-2026-137940,
and no fixed version. The current [canonical advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
still lists no patched version. This is the observed result for those
resolved environments on those exact runs, not exhaustive security
certification. RL's audit exercises 3.14; DL's exercises 3.12 and 3.14.
The wider functional test matrices do not constitute dependency audits
on their additional interpreter versions.

The actual GitHub active default-branch rulesets were retrieved:
[RL 19849866](https://github.com/DOKOS-TAYOS/RegressionLab/rules/19849866)
and [DL 19849875](https://github.com/DOKOS-TAYOS/DifferentialLab/rules/19849875).
Both require a non-stale `required-pr-ci` check, resolved review threads,
PR/squash integration and linear history; neither lists dependency-audit
as a required status check and the returned bypass list is empty.
Branch metadata identifies main as protected, with classic protection
status reported disabled/no classic required checks. The privileged
classic protection endpoint returned 403; do not claim access to every
administrative setting. Current PRs are draft, open and mergeable;
the observed aggregate check is green. Main/base and head identities
are recorded in the accompanying JSON. No settings were changed.
Recheck rules and actual GitHub merge availability at integration.

**Therefore the visible GitHub required checks are not presently
blocked by the audited CVE.** This does not make the audit PASS or grant
permission to ignore a vulnerability. Keep the existing workflows,
Dependabot and Store surveillance active. The original source includes
its full Pillow dependency; the supported mathematical expression paths
do not expose a documented ImageMath operation, and previous exact
tracked-source and desktop-wheel lexical checks found no references.
RL's normal image helper uses Image.open/convert/resize/ImageTk. The
source also has intentionally extensible Python callable/plugin
resolution and numeric expression evaluators; lexical checks are not
a whole-program proof for custom extensions, dependencies, Streamlit
or arbitrary source users. The affected implementation can be present
in a source installation. Do not equate no known direct route with
the stronger frozen-distribution absence result.

**Proposed source release decision (pending owner approval)**: if the
official fix is available by integration, prefer the reviewed update.
If not, only proceed on the exact checked source heads with normal
required checks green, a fresh audit showing no additional unresolved
release-blocking findings, and an explicit documented owner decision
about the limited residual full-source environment risk. Make release
notes accurately state the known dependency advisory, scope and
planned maintenance update if relevant. Keep the audit red and
disclosed; no ignore flag, severity reduction, exception to branch
rules, or claim that the source environment is unaffected. Reassess
on a fixed upstream release, changed source/dependency, new advisory,
or changed evidence. The Store decision independently requires
actual candidate evidence of absent affected implementation and
normal functionality, as documented in [INTEGRATED_RECIPE.md](INTEGRATED_RECIPE.md).
If new reachable exposure, new blocking finding, or required check
failure appears, stop and investigate.

## 2. OpenBLAS selection and remaining rights question

The unchanged reviewed input identities and notices are in
[NATIVE_RELEASE_DECISIONS.md](NATIVE_RELEASE_DECISIONS.md) and
the wheel/source crosswalk. The two exact wrapper commits' Windows
workflow and build script were reread from GitHub:

| ABI | Wrapper commit | Windows workflow blob | build_steps_windows.sh blob |
| --- | --- | --- | --- |
| ILP64 | `596ed7c42625e6a85b03cd1112b019d2e4c4b350` | `303c422f76bda95de1c203267d7013ac36975dd7` | `7fbb9ae83a62a6a83f7bb1950fab762b1cb316c1` |
| LP64 | `7e852506b8b5bbc36a19e3da4e57b81241b73174` | `c2b34608aaa48d251281a5cc635316863d97660e` | `5ae3cc36786d544b1fa4e679ca7deca03bde7dfe` |

Each workflow pins Rtools 4.0.0.20220206 and the x64 configuration
uses static GCC linkage; each Windows build script checks the linker
map and rejects selected static libquadmath.a members. These are
positive evidence for the standard GCC combination and intended
libquadmath exclusion, consistent with the previously checked actual
DLL indicators and composite notice. The original ILP64 publishing
artifact was bound; LP64 original publishing job/map and precise final
linked-object membership remain unavailable. Neither absence of string
markers nor a policy in the wrapper proves absence of every object.

Under the [GCC runtime exception](https://gcc.gnu.org/onlinedocs/libstdc%2B%2B/manual/license.html),
the qualifying combined Target Code may retain terms of independent
modules. Covered Fortran source headers and complete exception texts
were corroborated; the observed winpthreads source reference has a
permissive header, now included in the guarded notices. We have no
affirmative evidence of a conflicting non-exception library in these
inputs. Replacing the official OpenBLAS DLLs, relicensing the apps,
adding a speculative source offer or performing a diagnostic rebuild
is not justified by the known evidence.

Select **unchanged upstream DLLs** for private candidate preparation.
Retain exact license texts, source/wrapper/toolchain reference links
and hashes. At actual payload review, match identities and investigate
any new/unexplained native component. A qualified final rights
assessment must decide whether any actual distinct source/relink duty
exists; if there is a material unresolved exception/linked-source issue,
seek a narrow upstream clarification (questions already in
[STORE_LICENSE_REVIEW_20261226.md](STORE_LICENSE_REVIEW_20261226.md))
or qualified advice before distribution. Do not claim a complete
corresponding-source offer from the references alone. No issue or
support request sent, no repeated compiler or package construction.

## 3. Microsoft CRT route

The public [Visual Studio REDIST list](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution)
and the [Community 2026 terms](https://visualstudio.microsoft.com/license-terms/vs2026-ga-community/)
support the selected unmodified official app-local object-file route
subject to license terms. The owner confirmed individual Community
eligibility; the exact candidate reference path and version/hash roster
were already reported and validated as preparation. Actual provider
authenticity, loader/ABI and required library closure must be checked
for the exact later candidate. No Microsoft DLL should be modified.

The current Microsoft [packaging distinction](https://learn.microsoft.com/en-us/windows/apps/get-started/intro-pack-dep-proc)
identifies a Desktop Bridge/Centennial app with `packagedClassicApp`
and other Win32 apps with `win32App`; the
[manifest schema](https://learn.microsoft.com/en-us/uwp/schemas/appxpackage/uapmanifestschema/element-application)
recognizes `win32App` with `mediumIL` separately. [KB 3176696](https://learn.microsoft.com/en-us/troubleshoot/developer/visualstudio/cpp/libraries/c-runtime-packages-desktop-bridge)
specifically discusses the Desktop Bridge framework/container model.
The two reviewed MSIX recipes use the other Win32 activation
combination. This provides a concrete basis for proposing continued
app-local REDIST in this model, rather than automatically applying
the legacy bridge-specific mandate or copying framework DLLs. It
does not amount to a definitive Microsoft ruling that all mediumIL
MSIX products are exempt or that the exact future product is eligible.
Retain vendor clarification if a material contractual ambiguity remains.

The hashed wheel alias is not automatically supplied by VCLibs; the
existing selected official REDIST and guarded alias-consumer
normalization are the appropriate technical plan for the known inputs.
Do not change the app model or preemptively rebuild to test framework
substitution. Review the actual loader resolution and WACK on the
authorized candidate. Independently of the provider, Microsoft code
embedded in CPython Windows binaries still invokes downstream
protection requirements. Compare actual localized Additional license
terms and effective agreement delivery against the prepared terms
before distribution. Portal fields remained unverified, not absent.
The owner or Luna can retry this focused read-only Partner Center
check when service is functioning; no rechecking the already
confirmed account agreement version unless it changed.

## 4. Next action / stop condition

No more repetition of unchanged reference inputs is required to
prepare private construction. The outstanding pre-build decision is
owner approval of the source risk disposition if the fix is still
unavailable, the explicit native distribution preparation choices,
and the exact source integration/repin through the normal protected
PRs. The actual license-recipient and native material obligations
remain distribution gates; obtain focused clarification if still
materially uncertain, not blanket clearance. Do not construct yet.
After approval, separately authorize one private freeze each and
one pack each only after the actual stage is approved; verify
candidate-specific applicability, source/material and notice rights,
WACK and installed functional checks. Then give the owner the
copyable personal review prompt before final tags/releases/submission.
