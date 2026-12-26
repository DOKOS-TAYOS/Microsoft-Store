# RL/DL native release decisions — 2026-12-26

This is package-free preparation, not a decision to construct or distribute.
The two previously published packages remain unchanged. Preserve MIT for the
publisher's own code, no charge for Store distribution, and the respective
third-party licenses. No blanket legal clearance is claimed.

## 1. Pillow: conditional exclusion, not an audit waiver

On 2026-12-26 the [canonical advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
still identified releases through 13.0.0 as affected and no patched release.
[PyPI](https://pypi.org/project/pillow/) still lists 13.0.0, including the
reviewed conventional CP314 Windows x64 wheel. A source fix is referenced
by the advisory, not a published fixed wheel. Prefer official fixed wheel
when available; rederive wheel locks, notice and compatibility evidence if
selected. Do not construct a local Pillow fork or suppress the advisory.

The already-inspected installed Store releases omitted both affected
modules. The new draft CP314 overlay explicitly excludes PIL.ImageMath and
PIL._imagingmath during analysis (plus SQLite and RL's web exclusions).
The exact wheel remains affected in the diagnostic build/source environment.
The pinned PyInstaller Pillow hook collects image plugins; ordinary Pillow
and Matplotlib functionality must remain tested. Later use the
[RL/DL frozen verifier](verify_frozen_exclusions.py) against the exact
candidate onedir, not a substitute tree. It checks named loose and
CArchive/PYZ/base-library entries, recognized exact CP314 Tcl/Tk ZIP
containers (including appended ZIPs in DLLs), and normal/delay SQLite PE
imports. Unknown archive structures or changed inputs stop the gate.
If the affected modules are found, stop; do not delete files after freeze.
Absence plus representative installed behavior can support a **package-
specific** non-applicability decision, not a source-environment exemption,
and not a waiver of other advisories.

## 2. OpenBLAS: prefer upstream exact wheels and scoped license review

Reuse [wheel review](WHEEL_LICENSE_REVIEW.md) and original native provenance
instead of another diagnostic compilation. The two apps share both exact
OpenBLAS binaries. The full digest and source identities in this table
must be matched again to final actual collection.

| Input | Upstream material identity | Limit |
| --- | --- | --- |
| NumPy ILP64 DLL SHA-256 `4e39871015dc1470c682dc512497ee22cc0dd189fc35aac1d6767605843f2a7a` | `scipy_openblas64-0.3.34.237.2`, publishing wheel SHA-256 `a9115196d496c31db5065144b214d2906835843bd150b25ea175051993f0c44d`; [publishing configuration](https://github.com/MacPython/openblas-libs/tree/596ed7c42625e6a85b03cd1112b019d2e4c4b350); [exact source](https://github.com/OpenMathLib/OpenBLAS/tree/1ad90fb122f1e5d06646c40d807c7d48f38f7d9b), tree `e7f527d234c6d020962007ecf039ea72203a569f` | Exact published artifact/attestation matched; original map and compiler output missing. |
| SciPy LP64 DLL SHA-256 `197ee2fc9b4d071f7e048078cac741151a6585d871061cf5f88c0c73e31963a5` | `scipy_openblas32-0.3.31.22.0`, wheel SHA-256 `c45f36fbfd6a20245c4a0dc18ef95ed4557e28089736c6aa51b40f8bb9a3405f`; [source reference](https://github.com/OpenMathLib/OpenBLAS/tree/5ffbf38b41a1fe494d038efcb09cf22f4d527c22), tree `e516cf1a43009760c60dbf0cb6254c83bb6afa1c` | Source tree verified; exact originating job/toolchain/linked objects not established. Separate diagnostic build is not proof of original provenance. |

Both source trees' LICENSE blob `22745000fc9132da66655b83e0a1659155db4f51`
was checked directly at the immutable GitHub commits. The wheel notices
retain full OpenBLAS/LAPACK and GCC runtime wording. The [GCC Runtime
Library Exception](https://spdx.org/licenses/GCC-exception-3.1.html)
is a conditional permission for combined target code from an eligible
compilation process, for covered runtime files and independent modules;
it is not a blanket requirement to relicense every consuming MIT app,
nor permission for unrelated standalone or differently licensed runtime
materials. The known standard GCC/OpenBLAS pipeline is a reasonable
technical route to evaluate, not conclusive legal proof for every linked
object. Do not treat scipy/numpy metadata as a legal waiver or the
diagnostic LP64 map as the original.

Recommended path: retain unchanged upstream wheel/DLL bytes and the
exact wheel and applicable component notices. Record the scoped exception
assessment (including any non-exception-covered GCC/libquadmath/MinGW/
winpthreads or generated materials actually linked), whether a source or
other material obligation applies, and the actual reviewed way of meeting
it. If an obligation applies, make the actual corresponding source,
patch/build material and necessary instructions available for the exact
delivered material, not a moving URL or a generic GPL text. Existing
[shared source recovery](../../docs/TT_NATIVE_SOURCE_REFERENCE_CLOSURE.md)
and [delivery design](../../docs/TT_SOURCE_MATERIAL_DELIVERY.md) may be
reused only for identical input bytes and verified applicable scope.
Proposed recipient channel: separate versioned materials-only release
for each actual RL/DL package (no additional charge where required),
immutable SHA-256 manifest and accessible retention/instructions. No
public source offer, release tag or uploaded material is created now.
If material provenance/rights remain insufficient, seek upstream or
qualified review before distribution, or separately approve a supported
controlled alternative; don't silently replace numerical libraries or
rebuild just to replicate already-known tests. The unresolved original
LP64 runtime provenance remains a distribution gate, not evidence that
the MIT objective is impossible.

## 3. Microsoft runtime: eligible owner route and exact alias requirements

The owner confirmed on 2026-12-26 that both apps use the individual
Visual Studio Community 2026 licensing route and that the icon/logo
variants are authored by the owner or have redistribution rights.
This is publisher confirmation, not evidence of every asset's underlying
provenance, independent EULA interpretation, or final provider clearance.

Microsoft's [REDIST guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files)
and [2026 distributable list](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution)
condition app-local distribution on a validly licensed edition,
eligible unmodified files and its [actual terms](https://visualstudio.microsoft.com/license-terms/vs2026-ga-community/).
The publisher must review those applicable terms and servicing and
downstream protection requirements. The [Desktop Bridge framework
guidance](https://learn.microsoft.com/en-us/troubleshoot/developer/visualstudio/cpp/libraries/c-runtime-packages-desktop-bridge)
favors the Microsoft Store-serviced framework for applications in
scope. Confirm applicability to the actual win32App mediumIL model;
the installed VCLibs identity/version alone cannot prove compatibility.

New [exact wheel input report](crt-alias-requirements.json) checks all
19 RL desktop wheels (DL is a subset), including the alias ASCII/UTF-16
literal search. Two identical 14.40.33810.0 DLL copies export all
three distinct requested symbols; only three unsigned/unbound x64
consumer inputs reference the alias using ordinary imports:
NumPy _multiarray_umath and _pocketfft_umath (both apps), and RL pandas
window/aggregations. The two additional occurrences are historical
wheel RECORD rows, not executable loader references. No delay alias
imports or literal alias strings in other runtime wheel members were
found. These are wheel input facts, not final frozen import closure.

Technical preference:
1. Use a single compatible Microsoft-maintained provider, VCLibs if
   applicable and actual exact import/loader requirements can be met.
   Do not copy the installed framework's DLLs or assume their names
   satisfy hashed wheel imports.
2. If the permitted win32App route requires app-local deployment, choose
   only eligible, authentic, unmodified conventional x64 REDIST files
   from the publisher's licensed Visual Studio installation or another
   documented permitted official route. Record exact versions, hashes,
   signatures, full export/import closure and servicing policy.
3. If an alias must be removed, reuse the existing
   [guarded normalization](../../scripts/probe_win32_runtime.py) principles
   **on a separate later authorized staging copy**, not on the original
   wheel, signed package or WindowsApps. Confirm actual consumers,
   original bytes, all symbol and dynamic/embedded references, no bound/
   signed/delay edits, and no ABI conflicts. Only the exact third-party
   consumer import strings may be edited if reviewed and necessary;
   never edit a Microsoft DLL, simply rename the alias or remove needed
   DLLs blindly. Retain before/after hashes and the exact binary
   modification notice. Use one final pack after staging is reviewed,
   not an initial MSIX plus repeated repacks. The existing generic
   normalizer still needs a scoped pre-pack adaptation/validation.

A compatible provider, exact current REDIST references or VCLibs
binding, manifest and actual runtime/installed numerical tests remain
open. For the alias, only three symbols need the additional specific
check; compare all other CRT imports/exports too. A signature and
symbol match alone do not prove ABI, legal entitlement or minimum-OS
behavior. No binaries changed this step.

## 4. Scoped Store terms / asset notices

Record explicit rights confirmation for all selected logo/icon variants
in the release evidence and extend RL NOTICE attribution to identify
actual selected files without inventing their creator. Use the already
prepared third-party documentation drafts when selecting source heads.
Microsoft Store's [Additional license terms field](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/add-additional-information)
can hold a reviewed URL or additional terms. Before distribution,
review actual Standard Application License Terms, applicable Store/EEA
contract and consumer rules and the selected component-specific terms.

Suggested content for later review (not operative customer terms):
- Free Store distribution and MIT for the publisher's identified own code;
  third-party components retain respective licenses and notices, including
  any required source access/recombination/modification rights.
- Only identified Microsoft redistributables are subject to applicable
  Microsoft-specific protective restrictions, as required and permitted
  by actual terms and law; these restrictions do not extend to MIT or
  other open-source components.
- Provide actual versioned material/support link and applicable recipient
  access duration if required, preserve mandatory consumer rights and
  accurately state maintenance/security policy.

Do not publish this draft, represent conditional terms as legal advice
or infer that free price/Store certification establishes compliance.

## Exact source archives and separate notice recovery

The [reproducible reference](openblas-source-reference/source-and-notice-evidence.json)
includes exact public archive URLs/bytes/SHA-256, Git trees,
wrapper submodule pins, consumer/publisher wheel crosswalk and
per-notice hashes. Both corresponding upstream source archives and both
wrapper archives were retrieved, without compilation. Every source file
and mode was independently hashed to reproduce the pinned Git trees
(ILP64: 12,622 files; LP64: 12,550; wrappers: 49 and 41 blobs).
[Verifier](verify_openblas_source.py) reads tar archives without extraction
and reconstructs Git trees including wrapper Gitlinks; two synthetic
tests passed. Both official standalone wheels were retrieved as data
and their DLL bytes exactly match those in the locked NumPy/SciPy wheels.

Both standalone wheels include the same 46,462-byte
[Windows notice](openblas-source-reference/openblas-win-amd64-LICENSE.txt),
SHA-256 `7317b3a9eb806cc83a0cc6b1c7c2fbe6018eed556daa9996e6e3a727a2a5bfbe`.
Reconstructed independently from the wrapper LICENSE.txt and
tools/LICENSE_win32.txt (CRLF conversion and documented separator),
it matches both original wheel notices byte-for-byte. The new
[pack staging helper](cp314_pack_only.py) requires exactly the expected
two DLLs, matches both hashes and copies the original notice under
separate ILP64/LP64 attributions without modifying raw payload. The notice
is protected from Git line-ending conversion. This preserves exact
upstream notices, rather than relying solely on consumer-wheel metadata.

This closes recovery of the public tree and combined notice bytes.
The LP64 source/wrapper remain **corroborating references** rather than
proof of the original publication job. Exact linked compiler/runtime
members, exception applicability and whether/how corresponding materials
need to be provided remain separate release decisions. No claim of
sufficient rights, original link map or final inclusion. Archive references
and verifier are durable here; large source/wheel archives themselves
are not committed or published as a recipient source offer. Reacquire by
exact hash if actual material delivery is required.

The stage/pack separation is now implemented. A scoped pre-pack adaptation
and validation of the generic native normalizer remain conditional on
the actual CRT provider selected from the pending Windows preflight.

## Windows provider evidence received

The [sanitized operator report](windows-redist-reference.json) confirms
the exact 19/14 runtime + nine tool wheel preflight, and reference notice
roster, for conventional CPython 3.14.11 x64 at the earlier draft. All
ten files in the official VS Community 2026 VC145 x64 REDIST directory
reported valid Microsoft Authenticode and PE file/product version
14.52.37029.0. Their exact SHA-256 and the three required alias symbols
were recorded; the symbols matched. This is stronger technical provider
evidence than assuming the installed VCLibs framework is sufficient.
The publisher's previously confirmed individual licensing route and
existing win32App model support evaluating this app-local path. This
does not determine independent legal eligibility, ABI, policy or final
provider suitability.

The dormant [app-local staging helper](stage_app_local_crt.py) reuses the
existing guarded PE normalization, exact import/export and system-copy
checks, and modification notice, without running the legacy initial
pack/repack CLI. It hash-checks all ten provider files, validates the
required exports, refuses changed/unknown alias consumers, copies only
actual chosen unmodified official DLLs and checks the exact file changes
on a new independent stage. The input stage is preserved. No Windows
candidate exists; four synthetic tests passed, including authorization
refusal, hash and export gates, and expected app-specific alias consumer
sets. Actual normal/delay/dynamic import compatibility, system DLL
resolution on minimum supported Windows and applicable REDIST terms
remain mandatory before distribution. The framework route remains
unselected, not proven impossible.


## 2026-12-26 — selected technical routes and remaining explicit gates

**Pillow:** current [upstream advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
and [release index](https://pypi.org/project/pillow/) were checked again.
13.0.0 remains the latest listed release and the advisory has no patched
version. Prefer the fixed official wheel as soon as available. Until
then the integrated Store-only exclusion is a conditional route; source
audits remain active and currently fail on Pillow. Never label the whole
version secure or remove ordinary Pillow/plotting features. Final frozen
absence and representative image/plot behavior must be demonstrated.

**Microsoft:** the preferred technical route is unmodified official
app-local REDIST in the explicit `win32App` / `mediumIL` model, using the
exact ten-file official Windows reference and guarded consumer alias
normalization. Do not select VCLibs merely because an installed framework
exists. Microsoft's [activation manifest schema](https://learn.microsoft.com/en-us/uwp/schemas/appxpackage/uapmanifestschema/element-application)
distinguishes win32App from packagedClassicApp; the
[Desktop Bridge guidance](https://learn.microsoft.com/en-us/troubleshoot/developer/visualstudio/cpp/libraries/c-runtime-packages-desktop-bridge)
is scoped to Desktop Bridge. This supports evaluating the app-local
route, not a categorical Store exemption.

Retrieved and read the actual official
[Community 2026 license document](https://visualstudio.microsoft.com/wp-content/uploads/2026/07/Visual_Studio_2026-License-Community_ENU-2-1.docx)
from the [license terms page](https://visualstudio.microsoft.com/license-terms/vs2026-ga-community/).
The document identifies Community 2026, last updated October 1, 2025;
retrieved 2026-12-26, 69,066 bytes, SHA-256
`02ac07637f4a513a807cd3721c7620433fc483bc049d25784b0c10c54b05e1fb`.
The individual license covers developing/testing one's own applications.
Its distributable-code section permits listed object code, including
third-party distribution with the app, conditional on substantive
application functionality, downstream agreement to appropriate protective
terms, and publisher indemnity (subject to its stated exception).
It prohibits prerelease distribution, Microsoft endorsement implications,
and specified relicensing of Microsoft distributable source. Component
specific terms may also control. The numerical apps provide substantive
independent functionality. Publisher has confirmed individual licensing.
Preserve official Microsoft binary signatures and original files; modify
only narrowly reviewed third-party alias consumer bytes. No change of
MIT source license follows from the Microsoft-specific terms. Before
distribution, review the actual installed component agreements, applicable
Microsoft Store/EEA terms and method of obtaining the required downstream
agreement. The existing scoped additional terms draft must be adapted
to the exact selected files and verified legal obligations; it is not
customer terms yet. Servicing and native ABI/loader compatibility remain
actual staged and installed checks.

**OpenBLAS:** preserve the two original official wheel DLLs, exact
reconstructed upstream combined Windows notice, original source/wrapper
tree hashes and original wheel evidence. No new native compilation is
necessary just to repeat earlier evidence recovery. Added nine exact
[compiler notice references](openblas-source-reference/compiler-notices/reference.json)
from the pinned GCC 10.3.0 and MinGW-w64 source references: GCC exception,
GPL and library GPL texts, MinGW root and component terms, disclaimers
and winpthreads notices. Each raw Git blob and SHA-256 was checked.
These are conditional source references, not proof every text applies;
they must not be blindly copied into the candidate or represented as a
complete corresponding-source offer. The exact upstream OpenBLAS/LAPACK
BSD text and combined Windows notice already have verified staging code.

Two distinct decisions still prevent unconditional distribution clearance:
(1) applicability of compiler exceptions and any other linked-source or
relink obligations, particularly MinGW/gfortran/libquadmath where
applicable; (2) whether the LP64 origin and actual compiler/link member
evidence suffice. The original source/wrapper archives are available by
exact URL/hash and verified Git tree; original LP64 build-job provenance
and precise original link membership are missing. ILP64 publication
attestation is not a map. A qualified review can use the existing evidence;
if actual additional materials are required, obtain exact versioned source,
patches, build instructions and recipient access before distributing.
Should a supplier clarification be needed, ask the wheel publisher for
the original LP64 publishing job, compiler/runtime archive identities,
link map or equivalent attribution, and corresponding-material/exception
references for the identified wheel SHA-256; separately ask for ILP64
linked runtime attribution. No inquiry sent, no rebuilt OpenBLAS selected.
Do not infer that a missing link map by itself is a license violation or
that the MIT/free objective is incompatible with the upstream wheels.


## 2026-12-26 — license and recipe follow-up

See [STORE_LICENSE_REVIEW_20261226.md](STORE_LICENSE_REVIEW_20261226.md):
the current public Store App Developer Agreement 8.11, FOSS section,
custom terms/EEA SALT and Usage Rules were reviewed. Prepared scoped
bilingual draft terms limited to Microsoft components, **not approved
customer terms**. Publisher is asked only to inspect existing Additional
license terms and actually accepted agreement version; no new submission,
acceptance or modification.

Full GitHub materialization now passed on amended recipes: 34/22 paths,
exact source blobs and three app notices/assets, staged manifest routes,
mocked freeze/authorization checks, 20 existing focused tests per app.
[verify_release_notices.py](verify_release_notices.py) is enforced by
pack review. It rejects loss or alteration of already collected notice
bytes and checks exact reviewed project/runtime and wheel notice entries.
The notice-only fixture reconstructed the identical previous Windows
runtime index from the exact constituent texts (Tcl/Tk LF to CRLF
matches owner-observed hashes; index CRLF digest
fba88a043af25338166ff52cb7802f455627e7e29620542bdf271cc5b18fc0d5).
This is an independently verified text fixture, not a Windows runtime
inspection. 69/44 runtime wheel notice candidates and two PyInstaller
input notices passed. Thirteen synthetic pack gate tests passed. No
actual package exists; legal source-material and downstream terms gates
remain distinct from notice integrity.

## 2026-12-26 — exact wheel toolchain evidence and final-stage guards

**OpenBLAS:** rechecked both published reference wheels and their exact
NumPy/SciPy consumer wheels against the locked SHA-256 values. The DLL
bytes are identical within each ABI. The new
[passive PE/toolchain report](openblas-source-reference/toolchain-evidence-20261226.json)
records 14 normal Windows DLL imports per ABI (Kernel32 and UCRT API
sets only), no delay imports, zero COFF symbols, and 10,064 ILP64 / 9,547
LP64 export entries as counted by the locked pefile reader.
Both DLLs contain source-path fragments for GCC 10.3.0 libgfortran and
MinGW-w64 winpthreads (rwlock.c). Neither DLL has a detected ASCII or
UTF-16LE quadmath marker. These are positive attribution clues and
negative import/string observations, not proof of no statically linked
quadmath or a substitute for the original link map.

The two exact wrapper recipes select Chocolatey Rtools 4.0.0.20220206
and UCRT64 for x64. Both reject libquadmath.a member use in their linker
map at build time. The
[Rtools40 toolchain documentation](https://github.com/r-windows/docs)
and newly checked [dated UCRT recipe commit](https://github.com/r-windows/rtools-ucrt/tree/c5344cc8c7e310ee4eee513b2381af2e75d65cb9)
corroborate the compiler and MinGW source identities: GCC 10.3.0
(package release 9804) and MinGW-w64/winpthreads 9.0.0.6214.acc9b9d9
(source commit acc9b9d9eb63a13d8122cbac4882eb5f4ee2f679; CRT package
release 1, winpthreads package release 9800). The dated recipes are
the latest default-branch revision before 2022-02-07, not an
independently attested binary installer assembly. Their package recipes,
source hashes and patch trees are identified in the JSON record.
They match the existing compiler notice references, so no speculative
alternative compiler version or new numerical build is needed.

The two Rtools MinGW PKGBUILDs install four distinct license texts.
The copy-stage gate now includes those exact upstream MinGW/winpthreads
texts in licenses/native/OpenBLAS/toolchain/, in addition to the two
unchanged composite OpenBLAS/GCC license copies. The stage review
rejects missing or modified supplemental notices. The four source
references, byte hashes and existing raw notices remain immutable.
This is conservative attribution of the corroborated toolchain; it
does not assert that every component of MinGW or GCC is included.
The existing source archives, wrapper patches, dated Rtools PKGBUILDs
and original GCC archive checksum provide the bounded inputs for any
additional material review. Do not promise complete corresponding
source until precise additional obligations and material coverage are
established. Under the [GCC runtime exception](https://gcc.gnu.org/onlinedocs/libstdc%2B%2B/manual/license.html)
an eligible combination can remain under independent module terms;
the [Fortran link documentation](https://gcc.gnu.org/onlinedocs/gfortran/Link-Options.html)
separately identifies LGPL requirements for static libquadmath. Thus
retain the official DLLs and staged notices as the selected technical
route, with final material/rights review still required, not a blanket
OpenBLAS license issue or an automatic reason to rebuild. Request
supplier clarification only if a material linked-component/exception
question remains unresolved after that review.

**Microsoft CRT:** keep the existing verified official app-local
reference as the proposed route; do not copy installed VCLibs files.
The prior official-file report and reviewed alias-consumer roster are
unchanged. The final pack review now independently checks all CRT file
names/locations and hashes against the selected REDIST reference,
requires msvcp140 and vcruntime140, rejects unreviewed alias/duplicate
or substituted files, and refuses app-local CRT files on a VCLibs
stage. This prevents a final stage fingerprint from approving an
unreviewed runtime provider. It does not replace the exact Windows
native stage helper, all PE import/export and loader checks,
Authenticode validation, modification notice, actual recipient terms,
or minimum-OS/ABI tests. App-local servicing remains publisher
responsibility: use Microsoft's
[latest-supported redistributable guidance](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist/)
and [deployment guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files)
at each relevant vendor/security update. A new sanctioned provider
requires fresh hashes/exports and an applicability decision, not a
blind package rebuild. The actual Windows reference and licensing
route need not be rechecked until those inputs or terms change.

**Pillow:** current [canonical advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
still has no published patched version; keep the source audits active
and the existing official-wheel release watch. Exact current source PR
heads were rechecked with a targeted search of src for ImageMath,
_imagingmath, lambda_eval and unsafe_eval: no matching source references
in RL or DL. In RL the direct Pillow imports are Image/ImageTk and
generated-plot/logo image rendering. A targeted scan of the 18 other
locked RL desktop wheels' Python source/stub members found no such
tokens; DL's desktop closure is a subset. This is scoped lexical
evidence, not a proof of all dynamic or standalone Streamlit paths.
It supports keeping the existing package-only exclusion strategy
pending final frozen module and representative behavior checks; it
does not justify claiming a fixed public dependency or dismissing
the audit. Both current source functional CI runs passed, audit
failures remain. No official patched wheel or new lock selected.

**Verification:** 26 focused synthetic tests (pack/CRT, OpenBLAS
source checks and frozen exclusion fixtures) passed on Python 3.12.16;
one existing pytest plugin deprecation warning. The four real
reference notice bytes matched; both exact integrated source recipe
validators passed. Ruff and diff checks on changed code passed. No
Windows candidate was frozen, modified, installed, packed or published.

### Additional linked-source notice corroboration (2026-12-26)

The GCC reference commit
[`f00b5710a30f22efc3171c393e56aeb335c3cd39`](https://github.com/gcc-mirror/gcc/tree/f00b5710a30f22efc3171c393e56aeb335c3cd39)
has GPLv3-or-later headers with GCC Runtime Library Exception 3.1 in
`libgfortran/io/read.c`, `libgfortran/io/unit.c` and
`libgfortran/runtime/error.c`. The reviewed composite wheel notice
contains both complete normalized `COPYING3` and `COPYING.RUNTIME`
reference texts. The MinGW reference
[`rwlock.c`](https://github.com/mingw-w64/mingw-w64/blob/acc9b9d9eb63a13d8122cbac4882eb5f4ee2f679/mingw-w64-libraries/winpthreads/src/rwlock.c)
has a permissive MIT-style header with a 2011–2016 copyright range,
more specific than the generic 2011 notice. Preserve that exact header
as a fifth supplemental compiler notice; stage and pack check its
SHA-256 alongside the four previously reviewed files. This is
conservative attribution for observed binary indicators, not proof
of the precise linked object/source inventory. The GCC exception's
eligibility conditions and any separately linked-source obligations
remain subject to actual product/material review.
