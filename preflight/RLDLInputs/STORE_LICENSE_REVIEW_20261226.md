# RL/DL Store license review — not operative customer terms

Preparation only. No acceptance, notification to the vendor, Store listing
change, authorization to build, or determination of final redistribution
rights. The publisher's source remains MIT, the Store price remains intended
to be zero, and separate third-party rights stay intact.

## Official Microsoft terms checked

- [App Developer Agreement, version 8.11](https://learn.microsoft.com/en-us/legal/windows/agreements/app-developer-agreement#page=39),
  published 2026-03-17, effective 2026-04-17: sections 4(b), 4(c), 4(i),
  5(a–c), and the applicable market's Standard Application License Terms.
  FOSS is expressly acknowledged and publisher ownership is not transferred.
  The publisher remains responsible for licenses, source availability
  where required and the rights Microsoft needs to distribute the app.
  The publisher can supply its own agreement via the listing; customer
  install/use rights must remain at least as broad as applicable Microsoft
  Usage Rules. Store certification and gratis price do not waive rights.
- [MSIX Additional license terms instructions](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/add-additional-information):
  blank selects default SALT; a single URL or up to 10,000 characters of
  separate text is supported. Confirm the publisher's *actual* accepted
  agreement and listing field in Partner Center before deciding how
  Microsoft-specific protective terms reach recipients. Do not silently
  add customer restrictions, accept new agreements, or publish draft URLs.
- [Usage Rules](https://support.microsoft.com/en-us/windows/apps/usage-rules-for-digital-goods-rules.)
  and EEA SALT: retain the applicable usage rights and mandatory national
  consumer and interoperability rights. The manifest's `win32App`
  designation is not the same as the externally hosted EXE/MSI program:
  actual products are MSIX. Confirm actual Store market/listing and terms;
  do not apply EXE/MSI-specific distribution assumptions to these apps.
- [Visual Studio Community 2026 terms](https://visualstudio.microsoft.com/license-terms/vs2026-ga-community/)
  and [REDIST list](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution):
  previous exact DOCX evidence and owner confirmation are in
  [native decisions](NATIVE_RELEASE_DECISIONS.md). Individual license,
  substantive functionality and eligible official signed object files
  support the technical app-local route. Microsoft redistributables
  have separate downstream protection and servicing conditions. Review
  any terms specific to the installed VC components and actual agreement
  mechanism before public distribution. A generic MIT license should
  not purport to license Microsoft binaries.

## Proposed scoped terms (draft, EN/ES; not ready to paste)

The review should preserve the existing applicable Store SALT/Usage Rules
for obtaining and using the app, and all mandatory statutory rights.
Resolve actual accepted terms, selected components and evidence first.
This is proposed supplemental scope rather than a complete replacement
for customer terms; obtain review of the downstream-agreement mechanism
and any component-specific conditions. Do not link the public listing
to this internal draft.

**English working text**

The application is offered free of charge. The publisher's own source
code is distributed under the MIT license at the corresponding original
RegressionLab or DifferentialLab repository. This grant does not cover
third-party components that have their own licenses. The distribution
includes the applicable third-party license notices; any applicable
source access and related rights are provided as required by those
licenses. The application's Microsoft Store installation and usage
rights remain at least those applicable under Microsoft's Usage Rules.

Microsoft Distributable Code includes the identified unmodified Visual
C++ redistributable components and the Microsoft code embedded in the
Windows Python binary build, as identified by its license notice.
Microsoft retains its rights in that material. The recipient may use it
with the application on supported Microsoft platforms, must preserve
its notices, and must not imply Microsoft endorsement or use it for an
unlawful purpose. Do not distribute that Microsoft material as a standalone
offering, circumvent its technical limitations or attempt to derive its
source code unless separately authorized or permitted by applicable law
or governing third-party license terms.
Any separately authorized distributor of the application including the
Microsoft material must require its distributors and external end users
to agree to protections at least equivalent to these. This clause does
not independently confer a right to redistribute that Microsoft material.
By downloading, installing or using the Store distribution, the recipient
agrees to these terms to the extent lawful; the actual delivery and assent
mechanism must be verified before publication.
These component-specific conditions do not limit the MIT rights or any
other open-source license rights. No provision limits non-waivable
statutory rights, including applicable consumer or interoperability
rights.

**Texto de trabajo en español**

La aplicación se ofrece gratuitamente. El código propio del editor se
distribuye bajo licencia MIT en el repositorio original correspondiente
de RegressionLab o DifferentialLab. Esta autorización no abarca los
componentes de terceros que tengan sus propias licencias. La distribución
incluye los avisos de licencia aplicables y se facilitarán el acceso al
código y los demás derechos que procedan conforme a esas licencias.
Se conservan como mínimo los derechos de instalación y uso aplicables
según las reglas de uso de Microsoft Store.

El código redistribuible de Microsoft incluye los componentes identificados
sin modificar de Visual C++ y el código de Microsoft incorporado en la
compilación binaria de Python para Windows, según su aviso de licencia.
Microsoft conserva sus derechos sobre ese material. El destinatario puede
utilizarlo con la aplicación en plataformas Microsoft compatibles, debe
conservar sus avisos y no debe insinuar el respaldo de Microsoft ni
utilizarlo con fines ilícitos. No puede redistribuir ese material de
Microsoft por separado, eludir sus limitaciones técnicas ni intentar
obtener su código fuente, salvo autorización independiente o permiso de
la ley aplicable o de las licencias de terceros que lo rijan.
Cualquier distribuidor autorizado por separado para distribuir la
aplicación con el material de Microsoft debe exigir a sus distribuidores
y usuarios finales externos que acepten protecciones al menos equivalentes
a estas. Esta cláusula no concede por sí misma el derecho a redistribuir
dicho material de Microsoft. Al descargar, instalar o utilizar la
distribución de Store, el destinatario acepta estas condiciones en la
medida permitida por la ley; el mecanismo efectivo de comunicación y
aceptación debe comprobarse antes de publicar.
Estas condiciones específicas no limitan los derechos de la licencia MIT
ni de otras licencias abiertas. No se restringen los derechos legales
irrenunciables, incluidos los de consumo e interoperabilidad que procedan.

Review not an executed agreement: insert the exact component list and
versioned source/material links only after actual stage review; confirm
that the distributor and end-user agreement is sufficient under the
applicable Community/REDIST terms. Do not promise source materials not
yet prepared. The publisher indemnity and other publisher-only
obligations belong to the publisher, not a gratuitous blanket consumer
indemnity. Preserve existing privacy/support disclosures and actual
listing rights.

## OpenBLAS decision — no unnecessary native replacement

The exact standalone NumPy ILP64 and SciPy LP64 DLLs and matching
upstream composite notices remain verified. The exact wrapper archives
for each ABI have Windows recipes that explicitly reject selected
static libquadmath link members; the ILP64 original publishing job and
wheel artifact were previously bound. A repeated attempt to retrieve its
original job logs was not accessible (transport error); the original
LP64 wrapper commit query returned no accessible Actions runs.
These are limitations, not proof either that libquadmath is present or of
non-compliance. The original source/wrapper trees, compiler reference
texts and hashes are already recoverable in the repo. Do not substitute
the TransTools diagnostic map for the original wheels. Review the
[GCC Runtime Library Exception](https://gcc.gnu.org/onlinedocs/libstdc%2B%2B/manual/license.html)
for the actual linked runtime portions and eligible compilation route,
including separately governed MinGW/winpthreads/libquadmath if present.

A missing original link map is not by itself a license condition. For
qualified review, determine which precise obligations apply to the
unchanged official wheel binaries, which notices suffice and which
additional source or build/relink material must be provided. If source
delivery is required, use exact source/wrapper and applicable compiler
materials, a versioned immutable delivery channel, and verified access
instructions. Existing known sources are genuine references; do not
represent them as complete corresponding source of an unverified build.

If clarification from the wheel publisher is necessary to decide,
the narrow technical inquiry is: for the exact
`scipy_openblas32-0.3.31.22.0-py3-none-win_amd64.whl`
(SHA-256 `c45f36fbfd6a20245c4a0dc18ef95ed4557e28089736c6aa51b40f8bb9a3405f`)
and `scipy_openblas64-0.3.34.237.2-py3-none-win_amd64.whl`
(SHA-256 `a9115196d496c31db5065144b214d2906835843bd150b25ea175051993f0c44d`),
is original linked-runtime attribution, compiler configuration/provenance
or equivalent source/patch material available, including confirmation of
the libquadmath rejection on the publishing builds? No inquiry was sent.

## Concrete gate progress

- Owner has confirmed individual Community 2026 license and rights for
  logo/icon variants. Adapted NOTICE files now identify the relevant
  Store artwork; source MIT and original repositories are unchanged.
- Exact candidate notice integrity is now enforced in the pack review.
  The preparatory fixture uses only actual notice text bytes, verifies
  project notices (3), CP314 reference notices (14 / prior index digest),
  runtime wheel text candidates (69 RL / 44 DL) and two PyInstaller/hook
  input notices. All existing raw notice bytes must be preserved; exact
  missing reference notices may be added to the independent staging
  copy instead of re-freezing. This is intentionally conservative and
  does not assert these are all or exactly the final applicable texts.
- Final notice provenance and native closure/reachability, qualified
  OpenBLAS source/material review and actual Microsoft terms/recipient
  mechanism remain distribution gates. The public source audit remains
  active for Pillow 13.0.0 (no upstream fixed version as of this review).
  No package reconstruction is justified just to repeat source checks.

## Public historical baseline

Use the repository's existing [release history](../../docs/RELEASE_STATUS.md)
(r67, r83, r86, r94–r95) as a baseline for the terms comparison,
rather than treating the working EN/ES draft above as a new replacement
for previously reviewed listing terms. The final review is a focused
delta against the actual candidate, native provider and source/notice
obligations. Historical terms evidence cannot confirm current exact
fields or downstream assent. Keep any private account and portal
evidence outside this public document.

The current candidate desktop wheel locks exclude Certifi, requests and
Streamlit. Check the actual future frozen inventory before revising any
RL-specific Certifi source reference for the new version and preserve
source access for the existing distribution. No source or package
change is made here.


## Final scoped delta and delivery preparation

The exact, independently reconstructed CPython 3.14.11 Windows
[LICENSE.txt](cp314-license-reference/LICENSE.txt), section "Additional
Conditions for this Windows binary build", expressly extends the
Microsoft downstream protection question to linked code in Python EXE,
DLL and PYD files. Changing the separate CRT provider to VCLibs would
therefore **not** by itself resolve the agreement question. The EN/ES
working text above now scopes this material as well as the app-local
REDIST DLLs. Verify applicable protections and how external end users
and any distributors agree to them; the draft text is neither executed
terms nor evidence of assent. Do not copy publisher-only indemnification
to consumers or restrict independently licensed open-source code.
Use [the MSIX listing field guidance](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/add-additional-information)
and [ADA 8.11 section 4(i)](https://learn.microsoft.com/en-us/legal/windows/agreements/app-developer-agreement#page=12)
to decide whether a stable linked terms page or localized text is the
appropriate delivery route. Actual existing per-language listing fields
remain to be checked; public storefront URLs could not be retrieved by
the available public reader. This does not imply the fields are empty.
No Store changes proposed for the currently distributed versions solely
because of inaccessible listing evidence.

For **OpenBLAS** the exact winpthreads `COPYING` contains a permissive
MIT-style grant and attribution/disclaimer conditions for incorporated
Lockless code. The four exact MinGW/winpthreads notices already cover
these references. The composite upstream wheel license includes GCC
runtime exception material; the exception expressly permits eligible
Target Code combinations with independent modules under their own
terms. It is not a blanket exemption for other linked components.
The two wrapper recipes reject static libquadmath link members; the
original map remains unavailable, so that is evidence of build policy,
not proof of physical absence. Do not require a separate compiler source
offer merely for the existence of a GCC runtime exception or treat the
lack of a map as a demonstrated violation. If a distinct source/relink
obligation is found, collect and make the required material available at
no charge before distribution, or stop for an approved alternative.

The future copy-stage now automatically places an exact machine-readable
wheel/DLL/source archive crosswalk and a readable `SOURCE_REFERENCES.md`
under `licenses/native/OpenBLAS/`. Both ABI source and build-wrapper
archive URLs are immutable commit references; the separate OpenBLAS
archive complements each wrapper gitlink. The four previously recovered
archives were re-hashed against the verified reference and matched;
the exact DLL identities also passed. The pack review rejects a missing,
altered or mutable source-reference record. These references improve
recipient access and attribution, but do not claim to satisfy any
additional corresponding-source/relink duties. A full reference archive
or new native build is not needed merely to produce this crosswalk.

See the [coordinated final review gates](INTEGRATED_RECIPE.md#coordinated-final-review-and-publication-gates)
for the exact remaining approval order. No final assent, legal clearance,
source offer, application build, or publication was performed.

### Focused remaining evidence

The specific GCC and winpthreads source-header corroboration and
additional exact attribution are recorded in
[NATIVE_RELEASE_DECISIONS.md](NATIVE_RELEASE_DECISIONS.md).
No new demonstrated rights blocker was found in those reference
headers; this does not establish exact linked-object coverage or
eligibility for the runtime exception. Reuse checked reference
materials and review only remaining material questions for the actual
candidate. Historical published-recipe records describe protective
Microsoft terms and acceptance by download/install/use; these are not
proof of what the current localized listing fields contain. Verify
actual delivery and recipient terms when Partner Center is available.
No private account evidence is included here.

## Practical closeout checklist (before candidate and before submission)

A refreshed reading of the official REDIST list confirms that eligible
unmodified files under Visual Studio's VC/redist directory may be
distributed with the program, subject to the applicable license terms;
debug_nonredist directories are excluded. The reported conventional
x64 VC145.CRT reference is in that permitted directory category. The
owner's individual-license confirmation and authentic-file report
support that selected route. This is not a finding of a separate Store
framework exemption, nor an independent signature or ABI validation.

| Condition | Reference / preparation | Required remaining evidence |
| --- | --- | --- |
| Publisher's own source/artwork | MIT and owner's rights confirmation; unchanged source and desktop/web channels. | Match actual staged project license, NOTICE, and selected assets. |
| Microsoft permitted REDIST | Official list, Community terms, ten-file retained reference; actual app-local provider to select by native closure. | Match only required official files and validate signatures/compatibility; preserve notices and record any third-party consumer edits. No Microsoft binary modification. |
| Downstream protection | EN/ES scoped draft now explicitly addresses authorized distributors, their downstream acceptance, and recipient acceptance; keep MIT/OSS and mandatory rights intact. | Compare actual localized listing against these requirements; check effective delivery/assent under applicable terms; obtain owner approval. Do not assume the listing field alone proves assent. |
| OpenBLAS/Fortran/winpthreads | Exact wheel DLL identities, notices, wrapper and source references, compiler notices; source text corroborates GCC exception and permissive winpthreads attribution. | Match the actual DLLs; evaluate eligible combined target, distinct non-exception material, and any source/relink duty. The original LP64 build map/attestation is not available; this is bounded uncertainty, not demonstrated infringement. If material uncertainty prevents an affirmative rights decision, obtain upstream/qualified review of the particular unresolved point before distribution. |
| Required source access | Exact source/wrapper link and hash index, compiler/Rtools source references, no unsupported source offer. | Only if applicable license duty requires more: prepare immutable versioned accessible complete corresponding material, no added charge as required, retain old-release access. Do not label generic reference links complete corresponding source. |
| Native/other notices | Exact reviewed runtime/wheel/project references and guarded stage/pack verification. | Check actual inclusion, version, notices, modifications and exceptions against final frozen/staged payload; no rebuilding for notice-only stage corrections. |

No remaining pre-build work justifies speculative binary replacement.
Partner Center access is still required for actual terms verification,
and actual candidate bytes are necessary to complete the payload-specific
checks. The above is a technical/compliance checklist, not legal clearance.
