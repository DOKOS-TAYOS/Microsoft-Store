# CPython 3.14 candidate recipe — package-free review, not authorized for construction

Date: 2026-12-26. Scope: RegressionLab and DifferentialLab Store desktop only.
The historical active recipes keep their Python 3.12 and new-version guards. This
plan does not edit them or approve a freeze, MSIX, signing, upload or publication.

## Historical exact inputs and static inspection

For the latest coordinated version and adapter pins, see
[Integrated recipe](INTEGRATED_RECIPE.md). The following scan evidence
is retained against its original input commits and is not a scan of
the new source release heads.

- RegressionLab source: `49b751ea304409cb49e8ee1e3a1e8c9c761328a1`;
  adapter SHA-256 `ab5a292caccfa44059511d0cb64fcc6594f24eed98e6a22b775d25a5c592f065`.
- DifferentialLab source: `13cae397465bbafa1bba4dfed28a1640ae9a3027`;
  adapter SHA-256 `4bf20550bc56f1ae11d05f03a11938037235c79e14291707646412001886ba46`.
- Reference CPython 3.14.11 conventional Windows x64, 19 RL and 14 DL
  desktop dependency wheels and 9 tools (27 distinct wheels). These are
  diagnostic locks only. Provenance and notices: see the existing reference
  documents and corresponding wheel inventories.

The checker inspected all 65 RL and 132 DL source Python files against their
Git blob IDs, 27 wheel SHA-256 digests and 218 PE import tables (normal and
delay imports) within the distinct wheels. None of the targeted SQLite,
ImageMath or LZMA identifiers occurs in those application source files.
Neither adapter patch contains those identifiers. Four dynamic module
import sites remain; this is a lexical/static input review, not a closed
module graph or a proof of runtime reachability. Wheel text hits include
tests, documentation strings and optional paths, not just live imports.
The tool reads source and wheel bytes without installing or importing the
applications or wheel native libraries.

The two `*-source-tree.json` files pin the reviewed source file inventory;
`static-review-sources.json`, `static-review-groups.json` and
`static-review-wheels.json` record results (the last summarizes import counts
and retains exact hashed-alias consumers and text hit paths). The full
deterministic report SHA-256 was
`4c3067745e775bb0cf569de5ac3df99f59e94805db1e858b0494b69ac40eb4ce`.
To reproduce, use the exact source checkouts and verified wheel-only inputs:
```text
python inspect_candidate_static.py --reference . --source-root SOURCE_PARENT --wheel-root WHEEL_PARENT --output review.json
```
The wheel parent must contain `rl`, `dl` and `tools` directories; source parent
must contain `RegressionLab` and `DifferentialLab`. Use the verified
diagnostic pefile wheel as the inspection tool; no target package import is
necessary. The focused synthetic checker tests pass (3).

## Collection decisions to evaluate before selecting a candidate

| Component | Evidence | Proposed treatment (not active) |
| --- | --- | --- |
| Pillow | Wheel contains PIL/ImageMath.py and native _imagingmath; neither was in the two published frozen products. No fixed compatible official wheel was found in the prior advisory review. | Prefer an official fixed compatible release. Review explicit exclusion of PIL.ImageMath and PIL._imagingmath if no application feature needs them. Test representative images/plots; inspect all final CArchive/PYZ and loose binaries for absence. Do not waive the source audit or silently suppress the advisory. |
| SQLite | No direct app reference. RL pandas exposes SQL APIs and imports sqlite3 within SQL functions; DL has no pandas root. PyInstaller has a sqlite3 hook. | Representative Windows source probes passed for both apps; RL used all 19 exact diagnostic wheels. Draft analysis-time exclusions sqlite3 and _sqlite3 are prepared, not active. Verify final sqlite3.dll, Python module and extensions are absent and run installed acceptance; never just delete a required DLL post-freeze. If collected, continue native security review. |
| XZ/LZMA | Wheel references include NumPy datasource, pandas compressed I/O, Pillow TIFF plugin and packaging license data. | Keep supported functionality, do not remove LZMA simply to clear a version match. Review actual collected native implementation and affected API reachability. |
| MSVC | NumPy and pandas each ship the exact same 575,056-byte renamed msvcp140 DLL, SHA-256 a4c2229bdc2a2a630acdc095b4d86008e5c3e3bc7773174354f3da4f5beb9cde. NumPy _multiarray_umath and _pocketfft_umath plus pandas window/aggregations import that renamed DLL. PyInstaller NumPy/pandas hooks support collection of wheel private DLL directories. | A VCLibs framework supplying conventional DLL names does not automatically satisfy an import under a hashed filename. Do not rename, delete, patch PE imports or substitute binaries blindly. Determine exact providers and redistribution basis (including wheel-vendored CRT) before using framework or app-local files. Preserve wheel vendored binaries until a supported, validated alternative exists. |

The CRT count also includes build-only PE inputs; it is not the final product
inventory. The same alias bytes in both wheels do not imply that there is
one copy in a final product or that its legal redistribution is established.

## License and native material staging

See the [exact wheel license review](WHEEL_LICENSE_REVIEW.md). The desktop
wheel notice preview is complete for the reviewed candidate filenames and
metadata declarations, separate from the tool notice preview and the CP314
runtime reference. Full-hash OpenBLAS crosswalk and the wheel-vendored MSVC
alias version identify the remaining provenance/source/rights gates. The
source documentation patches are held until the Windows checks complete.
Do not treat any preview as approval or a final notice inventory.

## Current CP314 native notice reference and workflow guard

The [native notice closure](CP314_NATIVE_NOTICE_CLOSURE.md) records the
exact 35,407-byte Windows LICENSE.txt aggregate matching the owner's
installed runtime hash, the Windows-specific mpdecimal/XZ source selection,
and conditional LibTomMath reference. Reuse these exact files rather than
repeat the source/reference audit. The draft RL/DL candidate workflow now
requires a single app and explicitly authorized manual dispatch on main;
automatic construction on app/script/license PR paths is removed. Historical
3.12 build recipe remains unactivated for CP314. No candidate authorized.

## Changes staged for a later explicitly authorized recipe

1. Bind exact final source commit/version, reviewed adapter and conventional
   Windows x64 CP314 patch; keep the version monotonicity check against
   1.1.5.0 (RL) and 1.0.2.0 (DL). Final versions are not yet selected.
2. Install only reviewed exact, hash-locked wheels offline for the selected
   target; keep tooling separate from the desktop runtime closure.
3. Replace historical Tcl/Tk fallback with a CP314-specific checked notice
   input. Preserve the actual CPython LICENSE and the verified reference
   notices; close remaining actual native dependencies, bundled Tcl
   extensions, modifications and wheel-vendored CRT rights. No preview-only
   notice directory is sufficient for a real recipe.
4. Configure only evidence-backed exclusions alongside RL's existing web
   exclusion. Use the actual provider identity and architecture if an
   MSIX framework dependency is chosen; verify all PE imports and names.
5. Before any construction, validate the recipe, current vulnerability
   data and licensing decision, exact locks, selected versions and explicit
   authorization. After that gate, inspect exact final private payload
   and perform the existing installed acceptance checklist.

## Package-free Windows source checks complete at the reviewed scope

[Owner-relayed Windows checks](WINDOWS_SOURCE_CHECKS_20261226.md) close
the two focused DL adapter DPAPI/frozen-path source tests and both
representative SQLite-block probes. Both apps' equivalent adapter settings
checks passed. RL's follow-up used all 19 hash-locked Windows CP314.11
diagnostic wheels; pip check, CSV/XLSX ingestion, fit and PNG passed.
This does not prove complete dynamic compatibility or frozen inclusion.

The exclusion-only patches in
`recipe-drafts/{RegressionLab,DifferentialLab}/sqlite-exclusions.patch`
bind the current exact adapted `scripts/build_store.py` files through
their accompanying JSON preimage/postimage and patch hashes. They add
two PyInstaller analysis exclusions and leave RL's existing web exclusions,
all version guards, and the historical runtime notice logic intact. Both
patches passed git apply --check, actual application to isolated copies,
Python syntax parsing and Ruff check/format with the respective source
project's configuration. No invocation of PyInstaller, an executable or
MSIX. They must be integrated into the later reviewed CP314 recipe, not
applied to the old active CP312 recipe.

Current-user VCLibs 140 Desktop x64 14.0.33728.0 is present; do not infer
exact provider suitability or a manifest minimum from that inventory.
Do not repeat previous DPAPI, SQLite or Tcl/Tk checks without material
change. Next: finish CP314 actual recipe and native/rights/security
choices; retain the final frozen evidence gate and explicit construction
authorization. No further source-only Luna task is presently needed.

## Later CP314 implementation drafts (2026-12-26)

See [private recipe staging](CP314_PRIVATE_RECIPE_DRAFT.md) and [native decisions](NATIVE_RELEASE_DECISIONS.md). The new builder overlays, exact runtime/lock checked notice preflight and frozen exclusion gate are draft-only, tested without construction. Retain the current source, exact input, provider, rights and separate authorization gates. Owner confirmed individual Community 2026 route and asset rights; final distribution/terms and actual selected provider not cleared.

The later [one-pack draft](CP314_PRIVATE_RECIPE_DRAFT.md) implements explicit
freeze-only plus independent immutable raw/stage ledger, OpenBLAS notice
insertion, stage metadata and reviewed hash-gated one-pack validation.
The final CRT/provider adjustment remains conditional; no workflow
activation or construction.
