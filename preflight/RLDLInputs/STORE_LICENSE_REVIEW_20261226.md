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

Certain identified, unmodified Microsoft Visual C++ redistributable
components are included solely as part of this application. Microsoft
retains its rights in those components. The recipient may use them with
the application and must preserve their notices. Do not distribute them
as a standalone offering, circumvent their technical limitations or
attempt to derive their source code unless separately authorized or
permitted by applicable law or governing third-party license terms.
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

Se incluyen determinados componentes redistribuibles identificados de
Microsoft Visual C++ sin modificar, como parte de esta aplicación.
Microsoft conserva sus derechos sobre ellos. El destinatario puede
utilizarlos con la aplicación y debe conservar sus avisos. No puede
redistribuirlos por separado, eludir sus limitaciones técnicas ni intentar
obtener su código fuente, salvo autorización independiente o permiso de
la ley aplicable o de las licencias de terceros que los rijan.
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
