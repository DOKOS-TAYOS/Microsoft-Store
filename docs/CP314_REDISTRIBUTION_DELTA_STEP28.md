# CP314 redistribution delta — TNE and TransTools

Preparation only; no approval to distribute, sign, install or publish. This
supplements the existing rights/source work and the step-27 native-only
derivations, without replacing their reviewed plans or modifying either
upstream repository.

## Resolved supplemental materials (TT)

- CPython's public [Tcl/Tk 9.0.5.0 binary tree](https://github.com/python/cpython-bin-deps/tree/tcltk-9.0.5.0/amd64/bin)
  contains the exact x64 LibTomMath and zlib1 DLL Git blob identities recorded
  in the [supplemental manifest](evidence/tt-cp314-supplemental-notices-step28.json).
  Both were matched against the frozen binaries. Their source licenses and
  version references are from the pinned Tcl source-deps tag. zlib 1.4 is
  separate from CPython's zlib-ng 2.2.5. SQLite 3.50.4 is separately
  attributed to the [public-domain SQLite project](https://sqlite.org/copyright.html).
- The already-reviewed Cryptography 51.0.1 wheel has the same Rust extension
  identity. All 20 distinct public source license texts for the 51 required
  registry-crate reference rows in the r167 ledger are recovered exactly by
  size/SHA-256. Preserve component/version/original member attribution;
  record excluded/build-only scope as an audit decision, not a proven absence
  of all generated output. Proposed self_cell choice is Apache-2.0, not GPL-2.0;
  keep the alternative available for review. Unicode-3.0 remains separate.
  The C OpenSSL 4.1.1 license matches the already retained exact text, but
  it receives its own attribution rather than being conflated with CPython
  OpenSSL or the Rust openssl crate.
- Run locally from the selected hub checkout with the retained Python:

  ```powershell
  python preflight/CP314Runtime/collect_tt_extra_notices.py --hub . --output <NEW_PRIVATE_DIRECTORY>
  ```

  This writes 54 files under `licenses/supplemental/` (53 exact texts
  including distinct attribution paths plus the index), and a separate
  manifest. All 54 generated files independently hash-verified in a local
  dry materialization. Do not copy the report into the payload. Merge the
  reviewed files into a *new* final assembly, not an existing raw/native-only
  candidate, and verify the full final inventory. No wheels, source builds
  or private archives are needed for this delta.

## Remaining release decisions, in order

1. **Both:** obtain the actual already-installed CPython 3.14.11 base
   LICENSE.txt once, with hash and relative identity (not a new installation);
   use the retained source corpus and include applicable actual provider
   notices. Keep the four selected VC145 x64 REDIST providers unmodified.
   Reuse the reviewed Community 2026 terms and existing servicing commitment;
   confirm the current eligibility/acceptance covers both apps. The official
   [REDIST list](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution)
   is not by itself a license. Keep MIT code, independent OSS licenses, and
   Microsoft proprietary components distinct.
2. **TNE first:** carry forward the exact previously approved TNE EN/ES
   terms and ILP64 OpenBLAS source/patch/notice route where the component
   identity and applicable rights remain unchanged. Preserve the recorded
   limitation: historical full linked-object map unavailable; GCC runtime
   exception is conditional, not a blanket grant. Verify the exact recovered
   WebView2 SDK license and applicable SDK terms; the Evergreen runtime is
   not bundled. Do not repeat freeze or source research. Once final notices,
   owner/qualified review of the remaining material scope, selected version/
   identity and candidate inventory pass, use the existing private packer.
3. **TT:** keep the step-27 candidate as an immutable functional reference.
   Carry forward exact certifi covered-source reference and MPL access
   instructions, PortAudio non-ASIO references, native and wheel notices.
   For libsndfile/SoXR and BLAS, select exact original material delivery only
   if adequate source/link/recombination material actually exists; otherwise
   use the already reviewed controlled source routes, without repeating
   feasibility diagnostics. Retain the actual new unmarked production
   source/patch/generated/link/build inputs and selected outputs at first
   build; no diagnostic marker DLL. Select replacements and new native
   projection independently before packing (the current packer must reject
   a different projection). Repeat only affected runtime checks. For the
   LGPL combined-work route, verify usable recipient source/recombination
   material, applicable installation information, and versioned no-charge
   delivery under the existing source-material plan. No live offer until
   the actual reviewed materials are accessible; no public-source or package
   publication authorized here.

## TT additional terms — draft, not effective

Use the TNE approved pattern, scoped solely to Microsoft's unmodified
redistributables, and retain LGPL rights. Definitive terms and recipient
access information require the actual selected component/license and
publisher review; add the actual versioned material URL only when it is
available and approved. Do not treat this draft as a source offer.

**EN:** TransTools' original software is licensed under the MIT License.
Third-party components retain their own licenses and notices, supplied with
the application. This Windows distribution includes unmodified proprietary
Microsoft Visual C++ redistributable runtime files for use with this
application. For those Microsoft components only, to the extent allowed by
applicable law, do not modify, separate for independent distribution, or
reverse engineer, decompile or disassemble them except as allowed by their
applicable license or mandatory law. Authorized downstream distribution must
respect Microsoft's applicable redistribution conditions and equivalent
protections for those files. These restrictions do not apply to independent
open-source components, the user's recordings or exports, or any rights
granted by the applicable open-source licenses, including modification of
LGPL-covered libraries, recombination/relinking with modified versions and
reverse engineering for debugging such modifications. Microsoft Store usage
rights and mandatory consumer rights are not restricted.

**ES:** El software original de TransTools se distribuye bajo licencia MIT.
Los componentes de terceros conservan sus propios términos y avisos,
incluidos con la aplicación. Esta distribución para Windows incorpora
archivos propietarios redistribuibles de Microsoft Visual C++ sin modificar
para su uso con esta aplicación. Solo respecto a dichos componentes de
Microsoft, en la medida permitida por la ley aplicable, no los modifiques,
separes para distribución independiente ni sometas a ingeniería inversa,
descompilación o desensamblado, salvo lo permitido por su licencia aplicable
o la legislación imperativa. Cualquier distribución posterior autorizada
deberá respetar las condiciones aplicables de redistribución de Microsoft y
otorgar protección equivalente a esos archivos. Estas restricciones no se
aplican a componentes independientes de código abierto, grabaciones ni
exportaciones del usuario, ni a los derechos otorgados por las licencias
libres aplicables, incluida la modificación de bibliotecas cubiertas por
LGPL, su recombinación o reenlace en versiones modificadas y la ingeniería
inversa para depurar dichas modificaciones. No se restringen los derechos de
uso de Microsoft Store ni los derechos imperativos de los consumidores.

See the existing [TNE terms](TNE_SUBMISSION_PREPARATION.md), [TT source
delivery](TT_SOURCE_MATERIAL_DELIVERY.md), [TT native build
runbook](TT_PRIVATE_WINDOWS_BUILD_RUNBOOK.md), and
[LGPLv3 section 4](https://opensource.org/license/lgpl-3-0).
