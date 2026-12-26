# CP314 RL/DL recipe staging — do not run a build yet

For the two applications only. Neither this runbook nor a PASS from any
preflight authorizes construction, installation, signing or publication.

## Preparation completed here

- Reviewed conventional Windows x64 CPython 3.14.11: exact aggregate
  LICENSE and Tcl/Tk embedded ZIP member hashes from the owner reference.
  `cp314_recipe_preflight.py` rejects a different platform/patch,
  free-threaded Python, changed wheel/lock/inventory and reference hashes,
  and validates exact installed LICENSE and Tcl/Tk DLL/member bytes.
  It stages **14 reference notice texts** (11 checked public source license
  texts in `cp314-native-reference/`, plus 3 actual runtime texts) in
  a new directory, marked NOT_APPROVED_FOR_BUILD. The source subset is
  committed verbatim to avoid repeatedly retrieving all 13 source
  archives. This is not a final payload license bundle.
- The two sequential overlays under `recipe-drafts/{App}/` are bound to
  the exact original adapters and Git postimage hashes. Apply
  `sqlite-exclusions.patch` first, then `cp314-builder.patch` on an
  isolated temporary checkout. Verify each hash before and after.
  The second overlay requires conventional CP314.11, checks the exact
  notice-preview index fingerprint and file roster/hashes, preserves the
  source notices, adds Pillow analysis exclusions, keeps RL's web
  exclusions and preserves existing monotonic version guards. It is
  additionally blocked unless construction is explicitly authorized.
  The draft notice index identifies conservative conditional source
  notices; reconcile actual collected components before distribution.
  Historical CP312 helper retained solely for old compatibility tests,
  not selected by the new notice path.
- New passive [exclusion gate](verify_frozen_exclusions.py) checks later
  actual onedir before MSIX packaging. No frozen payload exists now.
  Exact wheel alias report and provider/rights [decision record](NATIVE_RELEASE_DECISIONS.md)
  define the CRT staging gates.

## Remaining integration before any private candidate

1. Confirm exact selected source heads and release versions; current
   source 1.1.4 (RL) and 1.0.1 (DL) cannot pass old Store version guards.
   Proposed next package versions 1.1.6.0 and 1.0.3.0 respectively; not
   selected or bumped yet. Keep package identities; reconcile source
   version/display and changelog, source branches, notices and exact pins.
2. Select final Pillow route: official compatible fixed wheel preferable;
   otherwise the scoped proposed exclusions and final absence review.
   Existing source audit still reports the affected version. Do not disable
   Dependabot or pip audit. Final dependencies undergo a fresh advisory check.
3. Complete the Microsoft provider decision and OpenBLAS source/material/
   rights review in the decision record. Confirm actual official provider
   references, terms and scopes. Source evidence and notices are not an
   affirmative redistribution approval. Prepare the eventual one-pack
   staging path: use reviewed PE normalization or VCLibs binding only
   if selected; ensure exact provider and imports before packing.
4. Materialize the exact approved adapter plus sequential overlays in
   an isolated Windows checkout. Lock wheel filenames and hashes;
   use separate verified runtime and tooling wheel sets (19/14 and 9,
   27 distinct, shared packaging version). The helper performs a
   package-free validation; the owner can verify it on Windows before
   construction. If inputs changed, rederive rather than relax hashes.
   For an authorized future clean environment: capture existing venv
   baseline, install only reviewed runtime wheels from local wheelhouse
   with `--no-index --no-deps --require-hashes`, verify/snapshot dependency
   versions, then install the separately reviewed exact tool lock with
   the same controls. Install the selected local app metadata from
   exact source using pinned build backend with `--no-build-isolation
   --no-deps --no-index` only during an authorized build, since it can
   create a local project wheel. No third-party sdist, implicit network
   resolution or arbitrary tools; check `pip check` and runtime snapshot
   after tool installation. Keep source validation independent of this
   runtime/build environment. Match actual installed wheel notice bytes
   with the existing wheel notice review. Use the new notice-preview
   index SHA-256 only after reviewing the verified output.
5. The historic workflow is not migrated: it still installs old inputs
   and initially packs before CRT normalization. Integrate the reviewed
   CP314 builder, exact locks/project metadata, selected notices, guarded
   native provider and pack-only step **before** dispatching any workflow.
   Do not call existing workflow with the diagnostic locks. The draft
   manual-only workflow policy remains unmerged; do not touch active
   apps/scripts/legacy runtime paths to trigger unintended builds.

## Later explicitly authorized private construction: one freeze, one pack

Obtain explicit per-app authorization and retain exact input/review
fingerprints. Freeze once using the reviewed builder's existing
`--freeze-only` mode. Keep the raw onedir immutable; capture exact
inventory, PE imports/providers/signatures, module indexes and notices.
Run the exclusion gate with the actual entry SHA-256. Test representative
numerical, plotting and settings flows. Stage a separate copy only for
approved CRT/provider adjustment, final notices and manifest/assets.
Verify the altered files and full native closure; preserve raw evidence.
Pack the validated staging directory once with packaging-only logic
reusing the existing manifest/MakeAppx/validation routines (implementation
of the pack-only integration is still pending). Do not invoke the freezer
again to package an unchanged onedir. Verify exact payload and installed
tests, WACK and licensing before separately authorized Store distribution.
No public artifact retention for unpublished executables/MSIX.

## Optional Windows preflight only

From a disposable checkout of this Store draft's exact reviewed commit,
use the existing conventional CP314.11 x64 interpreter and existing
wheel cache when available. Put exactly the matching wheel files into
`WHEEL_PARENT/rl`, `WHEEL_PARENT/dl` and `WHEEL_PARENT/tools` (re-use or
copy verified files, no installation needed for this preflight).
Run twice for each respective app with distinct new output directories:

```powershell
python preflight/RLDLInputs/cp314_recipe_preflight.py --app rl --wheel-root WHEEL_PARENT --output NEW_RL_PREVIEW
python preflight/RLDLInputs/cp314_recipe_preflight.py --app dl --wheel-root WHEEL_PARENT --output NEW_DL_PREVIEW
```

All reference text is in GitHub; no handoff ZIP or repeated full source
archive download is necessary. A changed hash, missing wheel or unexpected
runtime layout is a review signal; do not relax checks. No need to run
the draft builders or PyInstaller. Record only PASS/FAIL, exact interpreter,
counts and PREVIEW_ONLY.json hashes; do not upload private local files.
