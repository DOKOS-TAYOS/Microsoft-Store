# RL/DL candidate wheel licenses and redistributable materials

2026-12-26. Desktop candidate inputs only. No package has been built or
approved; neither current Store installation is changed. The application's
own MIT grant is distinct from third-party licenses and Microsoft's terms.

## Exact wheel notice preparation

The exact diagnostic wheel sets and original digests were reused. New
`stage_wheel_notice_preview.py` verifies the requirements/lock and wheel
digests, compares declared License-File metadata and existing exact member
hashes, detects new notice-like members and unsafe paths, and stages the
verbatim notice candidates into a new directory. No installation, target
module import, executable generation or source/publication offer.

| Scope | Wheels | Text notice entries | Metadata-declared entries matched |
| --- | ---: | ---: | ---: |
| RegressionLab desktop | 19 | 69 | 57 |
| DifferentialLab desktop | 14 | 44 | 33 |
| Tools (separate) | 9 | 68 | 31 |

The broadly matched Python source filenames (e.g. packaging's license
implementation, openpyxl comments author module) are recorded separately and
are not copied as if they were license documents. Their actual code notices
remain applicable if the code is distributed. The absence of more filenames
matching the scanner is not an exhaustive notice or copyright determination.
Each target wheel contains at least one selected text notice. Nine synthetic
tests and Ruff passed; the actual preview passed with all inputs. Full
preview digest and per-wheel summary: [wheel-notice-preview-summary.json](wheel-notice-preview-summary.json).

Reproduce locally with the verified wheel-only inputs:
```text
python stage_wheel_notice_preview.py --wheel-root WHEEL_PARENT --output NEW_PREVIEW_DIRECTORY
```
The wheel parent must have `rl`, `dl` and `tools` subdirectories. Output
has a NOT_APPROVED_FOR_BUILD manifest. No binary or notice archive is
published to GitHub. All inputs can be recovered using the existing wheel
inventory and the runtime notice reference tools.

## Exact native crosswalk — both applications

These matches are made using **full SHA-256 and length**, not the abbreviated
hash in a filename. Reused existing shared Store evidence only for identical
bytes, not another application's final conclusions.

| Component in reviewed wheels | Exact provenance and remaining scope |
| --- | --- |
| NumPy ILP64 OpenBLAS: 20,589,568 bytes, SHA-256 `4e39871015dc1470c682dc512497ee22cc0dd189fc35aac1d6767605843f2a7a` | Exact match to `scipy_openblas64-0.3.34.237.2` publishing wheel, SHA-256 `a9115196d496c31db5065144b214d2906835843bd150b25ea175051993f0c44d`. [Existing original publish artifact review](../../docs/TT_OPENBLAS_ILP64_ORIGINAL_PUBLISH_REVIEW.md) binds the wheel to MacPython/openblas-libs configuration commit `596ed7c42625e6a85b03cd1112b019d2e4c4b350`, OpenBLAS source `1ad90fb122f1e5d06646c40d807c7d48f7d9b` and verified GitHub build artifact. Original linker map and complete linked runtime source/flags not recovered. |
| SciPy LP64 OpenBLAS: 20,262,912 bytes, SHA-256 `197ee2fc9b4d071f7e048078cac741151a6585d871061cf5f88c0c73e31963a5` | Exact match to `scipy_openblas32-0.3.31.22.0` wheel, SHA-256 `c45f36fbfd6a20245c4a0dc18ef95ed4557e28089736c6aa51b40f8bb9a3405f`. [Existing passive r154/r155 review](../../docs/TT_AUDIO_NATIVE_SOURCE_REVIEW.md) identifies source reference `5ffbf38b41a1fe494d038efcb09cf22f4d527c22`, but PyPI lacks publication provenance tying these bytes to an exact build. A differently built diagnostic DLL is not evidence of original source/objects, and is not selected for RL/DL. |
| Renamed MSVC runtime in NumPy and RL pandas: 575,056 bytes, SHA-256 `a4c2229bdc2a2a630acdc095b4d86008e5c3e3bc7773174354f3da4f5beb9cde` | Checked both exact wheel PEs: version 14.40.33810.0, certificate directory present (not Authenticode validation). Existing shared Store evidence identified these same bytes in another wheel sourced from a JDK by that wheel's build. This corroborates binary identity but **does not** prove the provenance of NumPy/pandas acquisition or a transferable Microsoft redistribution grant. The 14.52 app-local files in published RL/DL are distinct evidence, not sufficient for this hashed alias. |

The NumPy and SciPy wheel text notices both explicitly describe OpenBLAS,
LAPACK and statically linked GCC runtime code, with GPLv3 and GCC Runtime
Library Exception 3.1 text. These notices do not identify every linked
object, prove conditions of the exception or establish the exact source
delivery scope. The exception permits qualifying combinations to retain
their own terms, not an unconditional exemption for all compiler runtime
material. Review the [GCC exception](https://spdx.org/licenses/GCC-exception-3.1.html)
and [GPLv3 section 6](https://gcc.gnu.org/onlinedocs/libstdc%2B%2B/manual/appendix_gpl.html)
with the exact provenance. If source delivery is required for the selected
material, retain/review the actual corresponding source, patch and build
materials and make it available through a compliant recipient-access route;
a bare upstream wheel or version URL does not establish that duty is met.
Do not declare a blanket GPL conflict with MIT, or a blanket GPL exemption.

### Microsoft CRT next decision

Microsoft's [Visual C++ redistribution guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files)
and [Visual Studio 2026 REDIST list](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution)
condition app-local rights on the applicable licensed copy, eligible
unmodified redistributable files and terms. The [Desktop Bridge VCLibs
guidance](https://learn.microsoft.com/en-us/troubleshoot/developer/visualstudio/cpp/libraries/c-runtime-packages-desktop-bridge)
directs framework use for applicable applications. The exact win32App model
interpretation remains open; a framework with conventional DLL names does
not resolve the hashed import name by itself. A future selection must bind
the actual framework or app-local provider, aliases, rights and servicing.
No replacement, renaming or binary import modification was performed.
The remaining owner/rights decision may require qualified advice or a
documented answer from the vendor; no additional Windows check beyond
the already requested read-only VCLibs inventory is needed now.

## Additional notice scope

- NumPy and SciPy: preserve full bundled wheel notices and selected nested
  attribution files; the separate OpenBLAS wheel notices and runtime/source
  evidence remain available via the exact upstream references above.
- Pillow: the notice is composite, including FreeType, Brotli and image
  codecs. Matplotlib's combined notice covers multiple components including
  fonts, color schemes and FreeType. Preserve complete matching notices;
  prefer permissive options only where the actual terms permit a choice,
  and preserve required FreeType attribution and font/asset conditions.
  The source-level Pillow license metadata is MIT-CMU, not a blanket
  license of every native library. Review actual embedded/font data and
  any external dependencies before final sign-off.
- PyInstaller 6.22.3: the exact wheel COPYING.txt includes bootloader
  exception and Apache 2.0 text. [Official docs](https://www.pyinstaller.org/en/stable/license.html)
  say bundled applications may use their own license subject to dependencies;
  review actual embedded loader and runtime-hook code separately.
  Preserve the selected notices conservatively; do not treat the whole
  PyInstaller tool, hooks-contrib, pip or setuptools as runtime solely
  because their notices were present in a build environment.
- CPython/native notices: keep the previously prepared runtime notice
  preview separate, and close actual runtime components before candidate
  distribution. See [runtime notice plan](runtime-notice-plan.json).
- Assets: the exact source notices and MIT files were checked against Git
  blobs. DL explicitly attributes the three app logo/icon files. RL NOTICE
  explicitly identifies only the web/general logo; the draft desktop recipe
  uses the distinct `RegressionLab_logo_app.png`, `RegressionLab_icon.ico`
  and `RegressionLab_icon.png` (the last for Store-derived assets).
  Record exact author/right confirmation for these variants before release.
  Documentation screenshots are not included by the draft desktop data
  allowlist. [Source notice/asset roster](source-license-asset-review.json)
  records Git identities; it does not establish independent ownership.

## Next recipe and source changes

The documentation-only drafts in `license-doc-drafts/` clarify desktop
versus web scope, transitive Pillow, standard-library native obligations
and native/bootloader terms in the two applications' THIRD_PARTY_LICENSES.md.
Both patches apply cleanly to the exact original documents; they are not
applied to the source branches while the Windows checks use those heads.
No changes to project MIT text or licenses are required by the evidence
so far.

For the future recipe, place reviewed exact notices inside the installed
app's readable licenses tree, with a binary-specific manifest/index, actual
CPython/runtime notices and applicable asset/modification/source delivery
information. Do not copy all tools as though they ran in production;
conversely, include notices for embedded bootloader/hooks where applicable.
Check final files and CArchive/PYZ, native PE providers and notice hashes
against the reviewed input records; require exact source-material/rights
decision and selected versions before distribution. The preview is never
an approved release notice kit; no candidate has been constructed.
