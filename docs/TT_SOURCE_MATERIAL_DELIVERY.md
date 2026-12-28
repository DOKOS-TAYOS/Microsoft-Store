# TransTools Store package 1.0.0.0 — proposed versioned recipient materials channel

**Preparation only, 2026-12-24 (r198); updated 2026-12-28 (step 80B).** Store version remains 1.0.0.0. The current privately projected application is 0.3.0, pinned to source commit `abcdc027bc306eb1e3a0f09365674914a6030d02` (step 75); the previous tested MSIX contained 0.2.2. The publisher confirms the intent
to use a free, durable, versioned delivery channel on this support repository
and identifies the individual Visual Studio Community 2026 licensing route,
subject to their actual terms review and confirmation. No source offer, live
download, release tag, asset upload, legal clearance, candidate or Store
action is authorized. This is a technical delivery plan, not legal advice.

## One channel, no new service

After the actual release-specific component/rights review and separate
publication authorization, use a dedicated materials-only GitHub Release in
this repository, proposed tag `transtools-1.0.0.0-source-materials`. Link
the exact versioned release from support, the app's applicable notices, and
any other location required by the reviewed terms. There is no live release
or download URL yet. Do not imply that GitHub's automatic source archive
contains the required native source, generated material, or application
recombination inputs. Use only separately reviewed asset bytes.

GitHub's [release storage rules](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases#storage-and-bandwidth-quotas)
permit up to 1,000 assets, each under 2 GiB. Keep component bundles small
enough for individual retrieval. The fallback if that channel is removed or
becomes unavailable is a publisher-maintained copy at a reviewed accessible
location, with the original version/checksum index and updated access
instructions. GitHub hosting alone is not a guarantee of duration.

## Per-version deliverable and access review

| Deliverable | Required binding before any asset publication |
| --- | --- |
| Version and checksums | Exact package version, selected candidate ledger/package identities and immutable index of actual file names, byte counts and SHA-256; no private paths, evidence logs or credentials. |
| Notices and rights | Exact reviewed component roster and original/amended notices; separately scoped MIT app rights and applicable native/third-party terms. Include the particular material offer/access instructions and any required installation information. Review effective ES/EN application/Store terms, including modification and reverse-engineering rights for covered libraries; do not extend Microsoft REDIST restrictions to open-source components. |
| libsndfile | Exact selected source, local MAT4 changes, codec/header notices, build configuration/commands, and necessary source or application/replacement material per the selected reviewed route. Demonstrate interface-compatible benign replacement with synthetic inputs in a user-owned independent directory. |
| SoXR | Exact unmarked wrapper/libsoxr/PFFFT/nanobind inputs, source and generated/build/recombination material required by the reviewed static-combination route, plus instructions and notices. r171 demonstrates a marker technique only; no original marker build is a deliverable. |
| OpenBLAS LP64 and ILP64 | Separate exact sources/patches, applicable GCC/GFortran/MinGW/winpthreads obligations and reviewed source/material/notice scope. Include only required/distributable materials; retain raw maps and compiler/archive evidence privately. A diagnostic map or a wheel URL alone is not a recipient material kit. |
| Other components | Candidate-specific attribution and any required source/material delivery for the actual CPython, embedded, wheel, bootloader/runtime and data contents. Do not treat identical text as a single attribution or automatically redistribute build tools. |

The [step 80B notice crosswalk](evidence/tt-cp314-notice-crosswalk-step80b.json) binds the retained step 75 source archive and 28 loose notice rows, 93 previously reviewed wheel-notice inputs, 27 retained replacement notices, and the 45 prior Python runtime witnesses plus the collected hooks-contrib runtime hook. The 0.3.0 source LICENSE is byte-identical to the earlier MIT text; select exact NOTICE and THIRD_PARTY_LICENSES.md from the pinned source TAR or Git blobs into the app notice directory at final assembly (2,696 additional bytes). These source-repository documents are attribution inputs, not a description of the entire Store payload. Preserve the full earlier notice rosters and applicable CPython/HACL*, native and font notices. Do not select or claim a final assembled inventory until the independent step 79 selected-component evidence and reviewed deltas are available.

Use the [component matrix](TT_COMPONENT_REVIEW_DECISION_MATRIX.md),
[private build runbook](TT_PRIVATE_WINDOWS_BUILD_RUNBOOK.md) and
[private source-material gate](../release/TransTools/source_materials.py).
The complete private retained tree is **not** the public bundle: separate
the approved deliverable subset, independently hash it, check redistribution
permissions, and review it for private data and accidental binaries before
export. Never publish the private MSIX or signing material, unrelated
runtime/toolchain binaries, raw private environment logs or real user data.
If a required proprietary compiler/SDK cannot itself be distributed, review
whether permitted acquisition instructions and actual reproducibility are
sufficient; stop on unresolved requirements.

Before public availability, independently download the exact approved
assets without publisher credentials and verify the checksum index;
demonstrate the applicable replacement/recombination route with synthetic
inputs on a user-controlled copy without changing the signed Store package,
WindowsApps or protections. Record the responsible publisher and actual
retention/access duration, old-version availability and servicing
commitments; confirm component-specific legal adequacy with qualified
review. A new release must get a new immutable version/checksum index,
retain earlier obligations, and update any affected materials and notices.
No assets or tags exist for this proposed release at r198.

## Microsoft runtime route is a separate gate

The publisher explicitly confirmed individual Community 2026 use and
acceptance of the applicable terms and related redistribution/maintenance
obligations on 2026-12-25 (see the [current checkpoint](RELEASE_STATUS.md)).
This is the publisher's confirmation, not a legal determination or final
candidate-specific redistributable approval. Effective scoped downstream terms,
selected binary identities, material review and servicing remain required. The
official [Visual Studio license directory](https://visualstudio.microsoft.com/license-terms/)
and [2026 REDIST list](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution)
identify applicable edition-specific terms and permit eligible redistribution
of selected unmodified redist files subject to those terms. The reviewed
technical route uses VC145 x64 `msvcp140.dll`, `vcruntime140.dll`,
`vcruntime140_1.dll` and `vcomp140.dll` from the exact selected redist, with
app-local aliases bound to the same reviewed bytes. Authenticode and hashes
identify files, not a license grant. Do not copy System32 or compiler files
into the materials channel. Review the actual tool/REDIST version, servicing
and scoped downstream terms independently of TNE.

## LGPL recombination and Store terms — working review route

2026-12-25; **proposed review route only**, not a license grant, final selected
license, qualified legal determination, customer terms, source offer or
approval to distribute. Reuse the exact r158/r159/r167/r171 evidence. Keep
the selected WAV application scope and existing tested native configurations;
do not change codecs, algorithms or package protections just to address
uncertain compliance. Stop if review identifies an actual incompatibility.

### Component and applicable-license review

- **libsndfile**: r158 verified the exact upstream `COPYING` (LGPL 2.1),
  `src/ALAC/LICENSE` (Apache 2.0) and `src/GSM610/COPYRIGHT`, and the Sun
  G72x and public C++ header notices. The observed 76 LGPL-2.1-or-later
  and two LGPL-2-or-later declarations and nine ALAC object names provide
  a concrete basis to evaluate the LGPLv3/GPLv3 combination; the Apache
  Software Foundation's [compatibility guidance](https://apache.org/licenses/GPL-compatibility.html)
  supports the Apache-2.0/GPLv3 direction, not a blanket determination for
  libsndfile. The [LGPLv3 text](https://opensource.org/license/lgpl-3-0)
  supplements GPLv3; its section 6 allows an indicated later-version
  choice. Confirm all actually included source/header/linked terms and the
  chosen branch, preserve both applicable GNU texts and original upstream
  declarations and notices (do not relicense upstream files or erase
  earlier attributions). The pinned [GSM610 notice](https://github.com/libsndfile/libsndfile/blob/9d22c2a71d06a2d23c6c2e1bf55a4b806368f25a/src/GSM610/COPYRIGHT)
  permits use subject to retaining the notice and disclaimers; its request
  for notification is courtesy. Retain the distinct Sun G72x terms and
  any applicable BSD-style header notices. Reconcile actual linked objects
  rather than equating reduced external formats with absence of internal
  ALAC/GSM610/G72x. Preserve the existing reviewed MAT4 patch and dated
  modification attribution. Exact references:
  [r158 review](TT_AUDIO_NATIVE_SOURCE_REVIEW.md#exact-notice-inputs-and-compliance-route-review),
  [r167 source closure](TT_NATIVE_SOURCE_REFERENCE_CLOSURE.md).
- **Python-SoXR/libsoxr**: source/notice evidence in r159 identifies both
  LGPL-2.1-or-later. The separately tested r171 unmarked-baseline route
  builds a statically combined extension, not a dynamically replaceable
  libsoxr DLL. Review the applicable LGPL branch explicitly; if choosing
  v3, apply the same source/recombination delivery route below, not the
  shared-library alternative. Preserve the original wrapper/license,
  libsoxr, PFFFT, nanobind and robin-map source and applicable notices,
  generated version/configuration, actual compiler/link material and
  rebuild instructions. Reuse the r171 marker test as feasibility evidence
  only; the candidate-specific independent demonstration must use the
  actual retained unmarked selected build. The marker is not a distributable
  material artifact. See [r171 review](TT_SOXR_CONTROLLED_SOURCE_PREPARATION.md).

### Conservative candidate-specific delivery and acceptance

If the selected LGPLv3 review permits the combined works, plan for section
4(d)(0) rather than asserting that section 4(d)(1) applies to a protected
Store installation. Supply the Minimal Corresponding Source and Corresponding
Application Code in a usable form under terms that allow recipient
recombination/relinking. This can include the MIT app source, the exact
selected freeze recipe and required material rather than infringing or
unnecessary proprietary tool binaries; qualified review must establish the
actual sufficient content. Preserve full selected source, exact modifications,
generated inputs, applicable object/relink material, locks, commands, and
notices; verify a user-owned independent build using a benign modified
library and synthetic WAV/resampling cases. Do not edit or bypass the signed
Store package or WindowsApps, assume a source repository URL is sufficient,
or treat a technical rebuild as legal clearance.

Review [GPLv3 section 6](https://spdx.org/licenses/GPL-3.0-only.html) for the
actual delivery model. Section 6(d) permits equivalent network access to
corresponding source without an extra charge, including a different server
with clear directions and continued required availability. The pre-agreed
versioned GitHub materials channel can be assessed for this route; its
actual accessible release, immutable version/checksum index and old-version
retention still need review and separate publication authorization. Confirm
whether the specific transaction triggers installation-information duties
under GPLv3 section 6 and LGPLv3 section 4(e); do not infer an exemption
from MSIX signing or from a successful independent rebuild. If the selected
license branch has different corresponding-source/application-code and
installation requirements, follow those instead. No unapproved downstream
restriction on applicable OSS rights; do not extend OSS permissions to
proprietary REDIST files.

### Spain-only Store listing and effective terms gate

The public [App Developer Agreement v8.11, p. 10](https://learn.microsoft.com/en-us/legal/windows/agreements/app-developer-agreement#page=10)
assigns third-party/FOSS compliance and necessary Store-distribution rights
to the publisher; [p. 12](https://learn.microsoft.com/en-us/legal/windows/agreements/app-developer-agreement#page=12)
allows publisher terms conveyed with listing materials, with usage rights
no narrower than Microsoft Usage Rules. Its [EEA standard terms](https://learn.microsoft.com/en-us/legal/windows/agreements/app-developer-agreement#page=39)
are the applicable default-market reference to review for Spain. The
[MSIX listing guide](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/add-additional-information)
permits supplying bespoke terms as a single URL or up to 10,000 characters
in Additional license terms. Do not leave this field blank solely because
the portal calls it optional; design explicit ES/EN terms for the reviewed
release and verify that the effective listing and accompanying notices
actually convey them. Those terms must:

- Preserve the MIT app license and applicable third-party license rights,
  including modification, redistribution and debugging/recombination rights
  as required by the selected LGPL terms; no global restriction on reverse
  engineering that cancels them.
- Protect the selected Microsoft REDIST code within the scope of its
  applicable EULA, not restrict OSS under that clause. Respect applicable
  mandatory consumer law and Store usage rights.
- Identify the actual versioned materials access path and required notices
  next to distribution, with no fictitious live URL/offer; provide needed
  rebuild/recombination and, where required, installation information.
- Receive final qualified review against the actual candidate, actual
  applicable account/market agreement and separately confirmed publisher
  conditions. Verify the customer-visible ES and EN terms before any
  authorized availability. No live terms or material assets prepared here.


## OpenBLAS compiler-runtime and MinGW conditions — scoped review

2026-12-25; no candidate or legal approval. Reuse the
[r164/r165 LP64 member attribution](TT_AUDIO_NATIVE_SOURCE_REVIEW.md)
and [exact ledger](evidence/tt-r165-openblas-lp64-runtime-attribution.json),
not a new diagnostic build. The retained LP64 map identified 314 non-OpenBLAS
archive-member pairs (133 source-like and 181 import-like), including
libgfortran, libgcc, MinGW CRT/extension, winpthreads and UCRT auxiliaries;
GCC and MinGW startup objects are also present. No libquadmath.a was in
that map. The original ILP64 has no equivalent retained member map; do not
transfer LP64's attribution to it.

- Preserve exact OpenBLAS/LAPACK BSD notices, sources/patches and the
  actual selected build recipe, separately for both ABIs. Review the
  pinned [GCC 10.3.0 runtime exception text](https://github.com/gcc-mirror/gcc/blob/f00b5710a30f22efc3171c393e56aeb335c3cd39/COPYING.RUNTIME)
  and [GCC Runtime Library Exception 3.1](https://spdx.org/licenses/GCC-exception-3.1.html)
  against the actual upstream file declarations. The exception permits
  eligible combined target-code conveyance for independent modules where
  the exception applies, subject to all target code being generated by
  eligible compilation processes. Verify actual markings, compilation
  route and the unmarked/other inputs separately. It is not a blanket
  exception for all GCC/Rtools material or a license to distribute the
  compiler/toolchain or uncombined archives. Do not infer either that
  TransTools must become GPL or that every linked input is exempt.
- Review [MinGW-w64's exact root](https://github.com/mingw-w64/mingw-w64/blob/acc9b9d9eb63a13d8122cbac4882eb5f4ee2f679/COPYING) and component-specific terms (ZPL-2.1,
  public-domain/BSD/LGPL portions as applicable), plus the distinct
  [winpthreads MIT and Lockless Inc. BSD notices](https://github.com/mingw-w64/mingw-w64/blob/acc9b9d9eb63a13d8122cbac4882eb5f4ee2f679/mingw-w64-libraries/winpthreads/COPYING). Retain appropriate
  copyright, disclaimers, applicable notices and dated modification
  attribution. Preserve exact member/startup/header/source attribution
  and the reviewed per-file source/relink obligations; relevant source
  and notice material must not be silently dropped just because the
  code is statically linked. Preserve the libbacktrace review separately.
  The historical winpthreads pkgrel recipe/archive mismatch and three
  multiple-candidate member mappings are evidence limits, not resolved
  provenance or automatic proof of a source-delivery obligation.
- For ILP64, retain the original only if the existing distinct evidence
  is accepted by the qualified reviewer; otherwise use the already
  prepared [r196 controlled ILP64 route](TT_ILP64_CONTROLLED_SOURCE_PREPARATION.md)
  after authorization. Bind the actual map/member, exact source,
  modifications, generated/build inputs and notice/relink disposition
  to the final selected candidate. Reuse the known LP64 and Rtools
  evidence where identities are unchanged; do not recompile merely to
  repeat diagnostics or ship Rtools archives. Any unsatisfied material
  or rights requirement is a stop, not a waiver.

## Draft bilingual additional-license clauses (internal review only)

2026-12-25. This is a working clause proposal, **not customer terms, a
published source offer, final legal conclusion or permission to distribute**.
Do not place it in Partner Center or link customers to this draft. Resolve
all bracketed values, review the actual seat/REDIST EULA, Store Usage Rules,
EEA terms, relevant mandatory consumer law and actual final component
licenses with qualified review. Preserve the MIT app license and source
notices; the Microsoft REDIST-specific clause needs confirmation against
the actual approved scope and must not extend to other components.
The original separate privacy draft remains private and is not included.

**ES — propuesta de cláusulas**

- Alcance. TransTools (paquete Microsoft Store 1.0.0.0; aplicación 0.3.0)
  se ofrece gratuitamente mediante Microsoft Store. El código propio identificado bajo licencia MIT conserva todos
  los derechos y condiciones de esa licencia. Los componentes de terceros
  se rigen por sus respectivas licencias y avisos, incluidos en la
  distribución o accesibles mediante [URL de avisos y materiales de la
  versión aprobada]. Estas condiciones adicionales no reducen los derechos
  otorgados por dichas licencias ni por las reglas de uso aplicables de
  Microsoft Store.
- Materiales de software libre. Se respetan los derechos de uso, copia,
  modificación y redistribución, y, cuando corresponda, de recombinación,
  reenlazado e ingeniería inversa necesaria para depurar modificaciones
  de las partes cubiertas por LGPL. Los materiales y las instrucciones
  correspondientes a la versión exacta se ofrecen en [URL definitiva
  versionada y accesible], sin coste adicional cuando así se exija, durante
  [periodo de acceso y conservación revisado], con la información de
  instalación que legalmente corresponda. Ninguna cláusula limita
  derechos concedidos por las licencias aplicables. La vía de reconstrucción
  independiente no presupone modificar el paquete firmado de la Store.
- Componentes de Microsoft. Solo para los componentes redistribuibles
  de Microsoft identificados como tales en los avisos, y sin limitar
  derechos legales, de Store o de una licencia propia aplicable, se
  prevé su utilización como parte de TransTools; no
  se autoriza su redistribución independiente, modificación, descompilación,
  desensamblaje ni ingeniería inversa salvo cuando esté permitido por
  la ley o por la licencia aplicable. Esta cláusula no se aplica al código
  MIT ni a los componentes libres/de terceros sujetos a sus licencias.
- Uso y derechos. TransTools ayuda a organizar información y hacer
  seguimiento personal; no diagnostica, prescribe ni sustituye el
  asesoramiento profesional. Nada en estas condiciones excluye ni limita
  derechos irrenunciables del consumidor, remedios legales, obligaciones
  de actualización aplicables ni derechos de uso de Microsoft Store.
  Para información de licencias, materiales y soporte: [canal aprobado].

**EN — proposed equivalent clauses**

- Scope. TransTools (Microsoft Store package 1.0.0.0; application 0.3.0)
  is made available free of charge through the Microsoft Store. The publisher's code identified as MIT-licensed retains
  all rights and conditions of that license. Third-party components are
  governed by their respective licenses and notices, included with the
  distribution or accessible at [approved version-specific notices and
  materials URL]. These additional terms do not reduce rights granted by
  those licenses or applicable Microsoft Store Usage Rules.
- Open-source materials. Rights to use, copy, modify and redistribute,
  and where applicable to recombine, relink and reverse engineer for
  debugging modifications of LGPL-covered portions, are preserved. The
  corresponding materials and instructions for the exact version are
  provided at [final versioned accessible URL], without extra charge
  where required, for [reviewed access and retention period], with
  installation information where legally required. No clause restricts
  rights granted by the applicable licenses. The independent rebuild
  route does not presume altering the signed Store package.
- Microsoft components. Only for Microsoft redistributable components
  identified as such in the notices, without restricting statutory rights,
  Store rights or any separately applicable license, their use as part of TransTools is contemplated; independent redistribution,
  modification, decompilation, disassembly or reverse engineering is not
  authorized except where permitted by applicable law or license. This
  clause does not apply to MIT code or open-source/third-party components
  governed by their respective licenses.
- Use and rights. TransTools supports personal organization and tracking;
  it does not diagnose, prescribe or replace professional advice. Nothing
  in these terms excludes or limits mandatory consumer rights, statutory
  remedies, applicable update obligations or Microsoft Store Usage
  Rules. For license, materials and support information: [approved
  channel].

**Review before adoption:** match the actual [Community 2026 EULA](https://visualstudio.microsoft.com/license-terms/vs2026-ga-community/)
and exact selected eligible REDIST (protect Microsoft code as required,
not other code; the publisher's contractual obligations are not transferred
to users by implication). Review actual LGPL version, source/application-code
and no-cost access, installation-information and recombination rights against
recipient deliverables after independent access verification. Preserve
applicable [Spain consumer-law mandatory protections](https://www.boe.es/buscar/act.php?id=BOE-A-2007-20555)
without asserting their applicability or extinguishing rights because the app
is free. Confirm effective ES/EN terms under applicable account/market
agreement, minimum Store Usage Rules and actual [Additional license terms field](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/add-additional-information);
resolve all placeholders, choose final text/URL, verify customer display and
separately obtain authorization. No operative terms or materials link exists.
