# CP314 RL/DL recipe staging — do not run a build yet

For the two applications only. Neither this runbook nor a PASS from any
preflight authorizes construction, installation, signing or publication.

## Current integration

Use the [single integrated materializer](INTEGRATED_RECIPE.md) instead of
the earlier sequential overlays. The approved target versions are
1.2.0.0 (RL) and 1.1.0.0 (DL), matching source 1.2.0 and 1.1.0.
Provisional source PR pins and all patch pre/postimages are recorded.
App-local Microsoft CRT is the preferred technical route, pending
rights/actual compatibility. The old draft workflow is replaced by a
manual package-free source-preparation workflow; private construction
uses the phased commands below only after authorization. Earlier
preparation history below is retained for traceability, not an
instruction to apply the old overlays or invoke the historical pipeline.

## Latest package-free validation

Full exact GitHub source materialization and the revised portable validator
passed for both apps; no Windows-specific build, package or dependency
installation. Follow the [integrated recipe](INTEGRATED_RECIPE.md) and
[license review](STORE_LICENSE_REVIEW_20261226.md) for updated source-only
validation and mandatory pack notice integrity. The final review checks
the actual staged notice bytes and allows verified missing notice
additions without repeating PyInstaller. Do not confuse these fixture
tests with actual frozen notice or legal clearance.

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
- The three sequential overlays under `recipe-drafts/{App}/` are bound to
  the exact original adapters and Git postimage hashes. Apply
  `sqlite-exclusions.patch` first, then `cp314-builder.patch` on an
  isolated temporary checkout, then apply freeze-only-stage-metadata.patch.
  Verify each patch SHA-256 and exact Git preimage/postimage before and after.
  The second overlay requires conventional CP314.11, checks the exact
  notice-preview index fingerprint and file roster/hashes, preserves the
  source notices, adds Pillow analysis exclusions, keeps RL's web
  exclusions and preserves existing monotonic version guards. It is
  additionally blocked unless construction is explicitly authorized.
  The draft notice index identifies conservative conditional source
  notices; reconcile actual collected components before distribution.
  Historical CP312 helper retained solely for old compatibility tests,
  not selected by the new notice path. The third overlay removes packing
  from the builder CLI; it requires an explicitly selected freeze-only,
  listing-assets-only or stage-metadata mode. Stage metadata uses the
  reserved identity, new stable version and win32App/mediumIL; optional
  Desktop VCLibs is never selected by default.
- New passive [exclusion gate](verify_frozen_exclusions.py) checks later
  actual onedir before MSIX packaging. No frozen payload exists now.
  Exact wheel alias report and provider/rights [decision record](NATIVE_RELEASE_DECISIONS.md)
  define the CRT staging gates.

## Earlier integration checklist (superseded where noted above)

1. Confirm final integrated source heads and release versions; the
   approved source/Store pairs are 1.2.0/1.2.0.0 and 1.1.0/1.1.0.0.
   The current draft pins are provisional, not released tags. Keep reserved
   identities; verify changelog, source branches, notices and exact pins.
2. Select final Pillow route: official compatible fixed wheel preferable;
   otherwise the scoped proposed exclusions and final absence review.
   Existing source audit still reports the affected version. Do not disable
   Dependabot or pip audit. Final dependencies undergo a fresh advisory check.
3. Complete the Microsoft provider decision and OpenBLAS source/material/
   rights review in the decision record. Confirm actual official provider
   references, terms and scopes. Source evidence and notices are not an
   affirmative redistribution approval. The one-pack staging path is now implemented as a dormant draft. Use
   reviewed PE normalization or VCLibs binding only if selected; concrete
   provider and scoped native staging changes are still open.
4. Materialize the exact approved integrated source and single adapter
   in an isolated Windows checkout. Do not apply earlier overlays again. Lock wheel filenames and hashes;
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
Pack the validated staging directory once with the new independent
[pack-only gate](cp314_pack_only.py). It checks reserved identity,
activation, version, capabilities, provider selection, exact SHA-256 of
the reviewed stage and MakeAppx.exe, and verifies all staged bytes
in the unsigned MSIX. It permits only SDK-created block map and content
types entries, rejects missing/extra/changed payload, and verifies both
raw and staged trees remain unchanged. No retries or freezer calls. Do not invoke the freezer
again to package an unchanged onedir. Verify exact payload and installed
tests, WACK and licensing before separately authorized Store distribution.
No public artifact retention for unpublished executables/MSIX.

### Recover an existing unsigned MSIX after an archive-verifier failure

Microsoft AppX/MSIX uses ZIP-based OPC packaging. The archive comparison
recognizes the SDK spelling `%2B` (or `%2b`) for a literal plus sign in
a staged path. It rejects all other percent escapes pending explicit
review, including encoded separators, double encodings and collisions
after decoding. Each decoded path must still match the exact stage
name, size and SHA-256; only the two expected SDK metadata entries are
allowed. This is intentionally not general URL decoding.

If MakeAppx succeeded but the subsequent byte-comparison gate failed,
preserve the existing private package. Investigate the failure before
using this read-only recovery command with independently reviewed exact
fingerprints, in the same reviewed Windows Python environment:

```powershell
python preflight/RLDLInputs/cp314_pack_only.py review-package --raw RAW --stage FINAL --raw-sha256 RAW_SHA --stage-sha256 FINAL_SHA --app APP --version VERSION --route ROUTE --package EXISTING_UNSIGNED_MSIX --package-sha256 MSIX_SHA --output NEW_PRIVATE_REPORT_JSON
```

The command reruns the stage and exclusion gates, rechecks every archive
entry and all three fingerprints, and writes a new report only on
success. The output must be a new private report file outside the raw,
stage and package locations. It records that MakeAppx was **not**
invoked. Preserve the prior failed attempt and SDK evidence separately;
the report neither reconstructs historical success nor attests a new
SDK signature, installation, WACK or legal approval. Never repeat a
pack solely to recover evidence; stop if any mismatch remains.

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

## Later authorized private candidate command order

Documentation only; do not execute now. Bind exact approved integrated
source pre/postimages, locks, notice reference, version and CRT selection first.
All paths are private, separate disposable locations, never WindowsApps.

1. With explicit construction authorization only, invoke the adapted
   `scripts/build_store.py --freeze-only`. The third overlay prevents
   the old initial-pack path.
2. Run `cp314_pack_only.py inventory --root RAW`; retain report outside RAW
   and record the full raw SHA-256. Run independent frozen exclusion, PE
   closure and representative functional checks at the exact raw bytes.
3. Run `cp314_pack_only.py copy-stage --raw RAW --stage NEW_STAGE --raw-sha256 RAW_SHA`.
   The stage preserves the two exact OpenBLAS licenses and stages the
   four verified MinGW/winpthreads notice references; no binary files
   are modified by this command.
   The copy has no hardlinks and checks both exact OpenBLAS DLLs and
   stages verified upstream notices under distinct ABI attributions.
   A changed, missing or additional OpenBLAS DLL stops staging.
4. `scripts/build_store.py --stage-metadata NEW_STAGE` generates assets and
   win32App metadata without calling the freezer/SDK. For an explicitly
   validated Desktop VCLibs route only, supply
   `--vclibs-min-version REVIEWED_VERSION`. Do not infer this minimum
   from the arbitrary installed framework version. On the proposed
   app-local route, the separate [CRT stage helper](stage_app_local_crt.py)
   requires the exact official provider bytes, the original stage
   fingerprint and separate native staging approval:
   `stage_app_local_crt.py --source NEW_STAGE --destination NEW_NATIVE_STAGE --redist APPROVED_REDIST --app APP --version SELECTED_VERSION --stage-sha256 REVIEWED_INITIAL_STAGE_SHA`
   with STORE_CP314_NATIVE_STAGE_AUTHORIZED=1 only for this authorized
   operation. It preserves NEW_STAGE and the raw freeze, checks exact
   consumer preimages and existing guarded import/export normalization,
   and prepares the native stage and exact binary modification notice.
   Inspect provider, system-copy removal, changed bytes and remaining
   dynamic references before accepting. Final notice reconciliation
   and subsequent review/pack steps refer to NEW_NATIVE_STAGE instead
   of NEW_STAGE. Actual future Windows execution is still required.
5. Run `cp314_pack_only.py review-stage --raw RAW --stage NEW_STAGE --raw-sha256 RAW_SHA --app APP --version SELECTED_VERSION --route ROUTE`
   (APP rl/dl; ROUTE app-local/vclibs). This also rejects missing or
   altered toolchain notices and unreviewed, missing, duplicate or aliased
   CRT files before the independent pack approval. Review every added, removed or
   altered file, full PE imports/exports, redistribution rights, manifest,
   notices and exclusion results on the exact stage; record stage SHA-256.
6. Only with separate approval for packaging set
   `STORE_CP314_PACK_AUTHORIZED=1` for one operation, then run
   `cp314_pack_only.py pack --raw RAW --stage NEW_STAGE --raw-sha256 RAW_SHA --stage-sha256 REVIEWED_STAGE_SHA --app APP --version SELECTED_VERSION --route ROUTE --makeappx SDK_EXE --makeappx-sha256 REVIEWED_SDK_SHA --output NEW_PRIVATE_OUTPUT`.
   Verify official SDK provenance/signature first. New output must not
   exist. No automatic retry. On failure inspect evidence before
   authorizing replacement. Output is unsigned private bytes, not a
   signed/certified package or final rights approval. SDK block-map
   semantics, WACK and installed acceptance remain separate.

Both third overlays applied to exact isolated preimages; checks of resulting
blobs, syntax, app-specific Ruff and refusal of unauthorized freeze passed.
Nine synthetic pack/stage and two source archive verifier tests passed;
the SDK call was mocked. No actual Windows SDK layout verified, no real
MSIX, PyInstaller or workflow construction. The historical workflow remains unactivated. The proposed source-only
workflow and integrated materializer replace that draft execution route.

### Owner-relayed Windows preflight result

Both apps passed the exact earlier draft preflight at
22c01dbeb6297c74c1665a0dd778aa0640999c16, conventional CP314.11 x64,
19/14 runtime and nine tool wheels; identical reviewed reference
notice index SHA-256 fba88a043af25338166ff52cb7802f455627e7e29620542bdf271cc5b18fc0d5.
No dependencies installed or packages built. See the [sanitized exact
report](windows-redist-reference.json). The original checkout had
CRLF-translated locks; the operator used unmodified committed bytes.
New scoped attributes keep byte-addressed input data from translation;
a synthetic checkout with core.autocrlf=true kept all six exact
lock/inventory artifacts unchanged. No weakened checks or broad repeat
Windows preflight needed. The official VS Community 2026 REDIST candidate
14.52.37029.0 was signature/hash/symbol checked by the owner; the actual
stage tool was tested only with four synthetic tests, not on Windows
candidate binaries. The selected provider remains conditional on rights,
full closure and final runtime evidence.
