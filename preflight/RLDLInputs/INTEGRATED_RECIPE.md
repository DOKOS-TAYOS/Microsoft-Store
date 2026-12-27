# Integrated RL/DL Store recipe — package-free checkpoint

**Integrated canonical source pins — private preparation only.** The owner
approved integrating RegressionLab 1.2.0 and DifferentialLab 1.1.0,
without constructing packages. Store versions are reviewed separately.
Both source PRs were squash-merged through their protected paths; the
resulting commit trees are identical to the already reviewed PR heads.
The pins below refer to the merged commits on main, not released tags
or authorization to build or publish. Retain the
[maintenance checkpoint](../../docs/RL_DL_MAINTENANCE_CHECKPOINT.md).

**Not authorized for construction or distribution.** This is the selected
technical direction for a future private Windows candidate. It replaces
manual overlay application and the old CP312 build-and-repack sequence;
published packages remain unchanged. The canonical source changes are now integrated.

> **Superseding 2026-12-27 worker correction.** The current DL adapter and pack gate integrate the source-validated hidden worker proposal at `80d58182e02298f07d9ec13d51fe7763b5c23297`. It does not alter scientific source or dependency locks; RL is unchanged. Earlier raw/stage/package instructions below are historical for DL's original failed installed candidate. Do not stage or pack that entry with the new manifest. Retain the original gate at `e2c3ce860d12d63dbd668f114ea04187d900fb8b` for historical review only. Actual installed worker activation (including cancellation, startup failure and cleanup) remains a decisive gate. The owner explicitly approved a Store-only increment to 1.1.1.0; canonical source and its display version remain 1.1.0. This permits testing an in-place update rather than forcing an uninstall, without guaranteeing installation success. Separately authorize a single new private DL freeze before invoking construction. No automatic retries or new RL freeze. The new package-free CI checks both recipes and synthetic pack tests only. See the [current-state summary](../../docs/RL_DL_MAINTENANCE_CHECKPOINT.md#current-state-summary--2026-12-27-worker-correction).

| App | Exact canonical source | Proposed Store version |
| --- | --- | --- |
| RegressionLab | `781b6f4a5183e9f1d7032b9d3ece26830fef9d71` | 1.2.0.0 |
| DifferentialLab | `f75c04a6196cb587ba916f584a365a4b1bea9c96` | 1.1.1.0 |

The [integrated RL](integrated/RegressionLab/source.json) and
[integrated DL](integrated/DifferentialLab/source.json) manifests bind
each merged canonical commit, its reviewed PR head and tree, original/preimage and adapted/postimage
Git blobs, patch SHA-256, earlier component-patch digests and prospective
version. Earlier overlays are traceability references, **not additional
patches to apply**. Project metadata, display version, citation and changelog now come from
the integrated canonical source. Shared improvements are not patched
a second time. Only Store-specific code and metadata are adapted.

## Package-free preparation

From a clean checkout of this Store draft's reviewed commit, using Git
and Python 3.12 or later (materializer only):

```powershell
python preflight/RLDLInputs/materialize_integrated_source.py --app rl --destination NEW_RL_SOURCE
python preflight/RLDLInputs/materialize_integrated_source.py --app dl --destination NEW_DL_SOURCE
```

The destination must not exist. Fetch only the exact public source commit,
verify preimages, patch bytes and all resulting blobs, changed paths and
working file hashes. The result is a detached checkout with the adapter
staged; no commit/tag, dependency installation or program execution.
If a step fails, retain evidence and investigate; do not reuse partially
prepared directories or relax checks. Four synthetic materializer tests and the prior sparse
exact-blob reconstructions passed. **Earlier full public GitHub source fetch and
materialization passed twice per app**: the prior adapter and the
revised 34 RL / 22 DL-path adapter. The current draft reduces these to
28 RL / 20 DL paths, reusing the shared upstream improvements. Used the execution environment's
configured trusted CA (GIT_SSL_CAINFO pointing to SSL_CERT_FILE), no
disabled verification. The new revisions clarify Store-only notice scope,
bind exact trademark/artwork inputs and isolate the stage XML writer.
Both exact full revised source checkouts passed 20 existing manifest and
activation tests each. No Windows execution of the new materializer yet.

Run the portable [integrated recipe validator](validate_integrated_recipe.py)
on the exact materialized checkout before installing anything:

```powershell
python preflight/RLDLInputs/validate_integrated_recipe.py --app rl --source NEW_RL_SOURCE
python preflight/RLDLInputs/validate_integrated_recipe.py --app dl --source NEW_DL_SOURCE
```

It verifies source/postimage, project notice and artwork hashes, exact
lock-root coverage and separation, actual XML for app-local and VCLibs
against the pack manifest contract, invalid framework rejection, and the
PyInstaller command and authorization refusal with subprocess and output
creation mocked. Both current staged source checkouts passed. Fresh public GitHub
materialization from the exact merged canonical pins and a second validator
pass also succeeded (both apps; four materializer fixture tests PASS). Targeted Linux/Python 3.12.16 tests passed: RL 47
(manifest, activation, release metadata and logs), DL 21 (manifest,
activation and release metadata); Store materializer/pack-only fixtures
17. Ruff lint/format and staged diff checks passed on both adapted trees.
No actual freezer invocation; no final Windows candidate or license claim.
The proposed central workflow performs this validation after materialization
and is manual source preparation only. It
requires explicit confirmation and main, and never invokes the old
CP312 builder, PyInstaller, MakeAppx or public artifact retention.
The separate lightweight workflow validation can run on a workflow PR.
No Store workflow dispatch or Store PR merge is authorized here.

## Preserve all original distribution channels

The canonical source stays MIT and continues to declare Python >=3.12;
the canonical main integration is independent of Store adaptation. Tags and public releases have not been created. Canonical RegressionLab retains Streamlit as a normal
runtime dependency and its CLI, local shell/batch launchers and hosted
service documentation. The Store copy alone omits Streamlit from desktop
runtime dependencies/entry points, retaining it in the dev extra, and
excludes Streamlit, SQLite and the two Pillow ImageMath modules during
freeze. DifferentialLab's SQLite/Pillow exclusions also apply only to
Store. No source audit suppression.

Earlier source PR heads #50 (RL) and #39 (DL) passed functional GitHub CI;
review fresh CI on the current heads before integration.
Earlier Windows source tests covered RL desktop CSV/XLSX/fit/export and
Streamlit same-name file replacement, clearing stale results and loop
history; DL defaults, GUI, cancellation and corrected numerical models.
Intentional source changes (web result validity, default equation and
solver behavior, etc.) remain independently reviewable. This is not a
guarantee for every platform, deployment or path. The hosted service
itself and all alternate-platform combinations have not been retested
here. Source audits still report Pillow; do not confuse package-specific
exclusion with resolution for the public pip environment.

## Future private phase order, only with separate authorization

Follow [CP314 private recipe](CP314_PRIVATE_RECIPE_DRAFT.md), substituting
the single integrated source materialization above for the three overlays:

1. Approve current source/versions, exact conventional CP314.11 runtime,
   official installer provenance, locked wheel/tools and refreshed
   advisory review, and explicit app-local CRT decision. Resolve
   [native rights/material gates](NATIVE_RELEASE_DECISIONS.md); record
   the actual approved terms and required source delivery.
2. Run the package-free CP314 wheel/notice preflight (prior Windows
   evidence: both apps passed). Use the verified notice preview digest.
3. With authorization for private freeze, install exact offline
   wheels/tooling as documented, verify dependency and notice inventories,
   install adapted local project metadata and freeze **once**. Raw tree
   remains immutable; inspect modules, PE closure, notices, behavior.
4. Create separate stage; verify both unchanged original OpenBLAS DLLs
   and preserve exact upstream notices, including the four corroborated
   MinGW/winpthreads reference texts and exact rwlock.c attribution
   added by copy-stage, and the
   exact source/wrapper attribution and readable source references. Generate
   version/manifest/assets.
   Use authorized app-local CRT stage helper for the exact official
   REDIST reference; review alias modifications and final provider
   compatibility. Never modify Microsoft DLLs. Pack review independently
   verifies the final official app-local CRT file hashes and roster.
5. Reconcile all final dependency/notice/rights/exclusion and stage checks;
   the pack review now verifies the exact project, runtime and wheel notice
   references and preservation of raw notice bytes, allowing exact missing
   notice supplements without a new freeze. See the [Store license review](STORE_LICENSE_REVIEW_20261226.md).
   approve exact fingerprint. Separate authorization for one private
   SDK pack; audit actual unsigned MSIX. No automatic retry.
6. Run installed acceptance, WACK and required listing/terms/privacy
   review; separately authorize any Store submission and publication.

No package was created to prepare this recipe. If the selected inputs
change (e.g. a fixed Pillow wheel), rederive the relevant manifests and
retest only affected gates. Keep earlier historical evidence intact.


## Focused Pillow update before freeze

As of 2026-12-26, the upstream fix is merged
([Pillow #10641](https://github.com/python-pillow/Pillow/pull/10641)).
[Release planning](https://github.com/python-pillow/Pillow/issues/10276)
targets 2027-01-02 for 13.1.0; this is not a published or verified fixed
wheel. The [canonical advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
still identifies 13.0.0 as affected and contains no fixed event.
Prefer the fixed wheel if it is available when the other gates are
ready. The owner permits proceeding without it **only if** the exact
new Store candidate is shown not to contain the affected implementation.
Keep the existing Store-only ImageMath exclusion and final frozen
verification. See the conditional path below; do not waive source audits.

Once the official stable Windows CP314 x64 wheel is published, obtain
only that wheel without installing it. Reuse the previously verified
13.0.0 reference wheel and existing review environment with packaging
available. From this directory:

```text
python review_pillow_delta.py --old-wheel OLD_WHEEL --new-wheel NEW_WHEEL --output NEW_PRIVATE_REPORT.json
```

The read-only checker verifies PyPI artifact metadata and the canonical
advisory's explicit fixed boundary; checks the exact old inventory and
both locked dependency graphs with only Pillow substituted; compares
native PE and notice hashes. It refuses incompatible dependencies,
changed/ambiguous advisory ranges, nonofficial artifacts and a missing
fixed boundary. A result is a delta review, not build authorization.
If advisory data lags the release, resolve it by official evidence;
do not silently waive the gate.

Review new native versions and notices and fresh applicable advisories,
then update both production locks, wheel inventories, PyPI/target
verification, wheel-notice gate, exact recipe references and preview
digests. Update source constraints only after verifying availability
across the supported Python versions, and rerun required current-head
CI/audits and affected package-free gates. Preserve prior evidence
and unchanged wheel/toolchain/runtime references. No automatic freeze,
tag or release.

## Conditional release without waiting for Pillow

The owner selected a candidate-specific applicability decision, not a
general version-level security exemption. The installed prior Store
versions lacked both vulnerable modules; the new adapter explicitly
excludes them, and the reviewed source/wheel lexical searches found
no relevant references. None proves the contents of a future freeze.

If the other pre-build gates are ready before the official fix, seek
private freeze authorization for the unchanged reviewed 13.0.0 input.
After the one authorized freeze, run the existing
[exact frozen exclusion verifier](verify_frozen_exclusions.py) against
the actual raw onedir and record the full report and hashes. Reconcile
the evidence with the final stage and actual MSIX, including archive
and native rosters. Verify normal Windows startup, plotting, PNG and
other representative supported image/export paths. Required result:
both affected implementations absent, no unexplained additional
archives/native material, no reachable affected path, and complete
evidence for the exact release bytes. If found or indeterminate,
stop; no automatic deletion, rebuild or release.

For each exact Store version document the advisory ID, selected input
version/hash, payload and report hashes, review of actual applicability,
decision owner, date, and servicing trigger. Record non-applicability
only for the verified distribution. Do not mark the installed full
Python package, source environment, Streamlit or unrelated versions as
unaffected. Keep source dependency audit alerts visible; separately
resolve the canonical source PR's required checks and release risk
decision using the repository's normal protections (no bypass or
automatic dismissal). If a source release remains blocked, do not tag
or use the Store appraisal as a source audit waiver. When the official
fix is available, review and adopt it in the next appropriate
maintenance release; do not reconstruct an already verified product
merely to repeat the present assessment.

The [source and redistribution closeout](SOURCE_AUDIT_AND_REDISTRIBUTION_CLOSEOUT.md)
records the actual default-branch rulesets and exact job results.
Both visible required `required-pr-ci` checks passed; the dependency
audit is not configured as a required check in either active ruleset.
This permits a documented owner decision on the distinct residual
source risk without altering rules or concealing the audit. Source integration was subsequently explicitly authorized and completed; recheck current CI and obtain the separate source release risk decision. No tag or distribution authorization is inferred.

## Coordinated final review and publication gates

These gates concern only the two approved source releases and matching Store
versions. The owner wants personal review with the final candidate before
closing and submitting; a source check is not substituted for that review.
Reuse prior PASS evidence for unchanged inputs. A failure at a gate is a
reason to investigate, not to retry a build automatically.

| Gate | Prepared evidence | Remaining condition |
| --- | --- | --- |
| Canonical source versions | RL `1.2.0`, DL `1.1.0`: pyproject, citation, changelog, source functional CI pass; no conflicting remote version tag found. | Check dates on actual release day, current main SHA/post-integration CI and source audit disposition. Review readme, release notes, public source entry points and web availability. |
| Source security | Pillow advisory presently unpatched; keep both red audits visible. Previous installed package evidence and targeted lexical source inspection are scoped. | Prefer an official patched wheel when available; the Store-only conditional route above is allowed with exact non-applicability evidence. Resolve the distinct source publication gate without suppressing a real alert. If an applicable required source gate is still failing, do not tag. |
| Licensing and inputs | MIT originals, exact wheel/notice references, official CP314 and reviewed CRT, OpenBLAS source crosswalk, Store draft terms. | Focused decision on linked material/recipient agreement and actual listing fields; final payload inclusion, exclusions, native compatibility, notice/source availability. No blanket clearance. |
| Candidate | Exact merged source pins and unchanged adapter recipe validated without construction. | Require current post-integration CI and separate authorization for one private freeze each. Do not tag yet. Approve raw/stage identities and actual rights evidence before a single private pack. |
| Installed and personal review | Existing scoped Windows source checks and previous installed-version evidence. | Use actual candidate, safe signed test copy / authorized test channel on Windows, not the current Store listing or source checkout as proof of the new package. Complete WACK and the focused visual/functional review below. |
| Publication | Source release notes in each changelog; no tags or releases created. | Owner confirms final review. Verify source still matches the candidate provenance, fresh current-SHA CI and required release checks before tags/releases, final license/Store declarations and separate submission approval. Never publish or replace a tag automatically for a later fix. |

**Final owner-assisted review (when actual private candidate exists).**
Provide one copyable Codex inspection prompt at that point, binding the
actual source commit(s), package identity/hash and approved Windows test
route. Open one item at a time; the owner decides if the outcome is
acceptable. No new build or publication authorization is implied.

- Open both original GitHub release-facing README pages, changelog/release
  summary, license/third-party notices and documented install/run paths;
  confirm source versions, scientific documentation, original desktop
  workflow, and RL local/hosted Streamlit distinction. Show the Store
  catalogue, proposed store versions, privacy/support and listing terms
  in the available languages; do not claim a draft is live.
- Launch actual RL candidate and inspect normal fit with synthetic
  CSV/XLSX, slope/intercept, prediction, plot/export, settings/restart
  and normal exit. In a separate canonical source/localhost session
  inspect the Streamlit upload-replacement/refit/download behavior;
  hosted service is not assumed updated by this.
- Launch actual DL candidate: Riccati, Lorenz and Laplace 2D (surface,
  polar); show normal and narrower window controls, series, proportions,
  MathText and labels. Demonstrate N-body 3D including nonplanar setup,
  four phase-space panels and separated five diagnostics; exercise real
  frozen Cancel/X, immediate worker cleanup, retry and close. Reuse 125
  default-case source results unless a related input changes. See the
  existing [installed acceptance oracles](../../docs/FUNCTIONAL_ACCEPTANCE.md).
- Identify whether each visible check is source, local web, private
  frozen, or installed MSIX. Record PASS/FAIL/NOT TESTED, user feedback
  and any necessary changes. No Store submission, public release, security
  policy change or rebuild merely to demonstrate a screen. Reassess
  whether a correction needs only documents/stage or a new freeze;
  request explicit authorization for the latter.

The owner approval and exact release-gating checks remain prerequisites;
this checklist is not that approval. No further broad source, wheel or
runtime audit is necessary without a changed input or a material gap.

## First-attempt recovery and enforced dry-run (2026-12-26)

The first authorized attempt for each app is consumed. RL has no EXE;
DL has a preserved PyInstaller onedir with incomplete notices. Do not
retry either freeze automatically. See the latest maintenance checkpoint.

From the same isolated candidate venv, first install the exact adapted
local project **non-editably**, if absent, using the existing locked
build backend, `python -m pip install --no-build-isolation --no-deps --no-index .`
from the verified materialized checkout (not the production source).
Check metadata and pip check. Generate a new canonical wheel-notice
preview with stage_wheel_notice_preview.py from the verified wheelhouse;
LF index bytes must match the existing reference. Runtime preview must
match the confirmed reference. No need to fetch unchanged wheels again.

```powershell
python preflight/RLDLInputs/private_candidate_preflight.py --app rl --source RL_SOURCE --runtime-preview RL_RUNTIME_PREVIEW --wheel-preview WHEEL_PREVIEW
```

The same command for dl is package-free. It verifies source, environment
and actual builder notice-copy operation in a temporary directory, including
the complete exact notice reference. Use the existing DL venv/source
and exact partial IDs, without changing the original:

```powershell
python preflight/RLDLInputs/private_candidate_preflight.py --app dl --source DL_SOURCE --runtime-preview DL_RUNTIME_PREVIEW --wheel-preview WHEEL_PREVIEW --raw ORIGINAL_DL_PARTIAL --raw-sha256 8a70ae52dc90f31a39e1caf66239cb7cf4e65f45c2e1975239fb78c028aa0e3b --entry-sha256 ed3941f3b3544a199d72445ebd291f206b5ec7b8bca044588d7360a588ee335a --recover-to NEW_DL_COPY
```

Recovery does not execute the app or freeze; it preserves all original
files and checks notice additions and both exclusion scans. Retain the
new fingerprint and original as evidence; do not treat recovery as final
candidate approval. If any gate fails, retain evidence and stop.
For a future separately authorized RL retry, prefer this same guard with
`--freeze-once --attempt-record NEW_PRIVATE_RECORD` only after all
preflight/CI/security gates and owner authorization (set
`STORE_CP314_CONSTRUCTION_AUTHORIZED=1` for one operation). It supplies
the exact runtime preview variables to the child builder and records the
attempt before invoking it. No automatic retry or pack.

### Independent exact app-local native delta gate

The reviewed postimages of the three exact locked wheel consumers are
recorded in `crt-consumer-postimage-reference.json`. They were computed
in memory with the existing guarded PE import-name rewrite, only from
hash-verified wheel members; no original wheel or DLL was modified.
The independent pack/stage review now checks those pre/postimages,
the precise selected provider and reviewed Windows system-copy changes,
the binary-modification notice, and rejects other unexplained payload
differences. This gate complements, not replaces, native loader checks,
signature/provenance, exact final exclusions and licensing/functional
review. It is not assembly or pack authorization.

Owner authorized one additional RL freeze attempt after the above
preflight and current CI/security checks. The already-running dry-run
and DL recovery remain bound to the previously reviewed
`0d69fcf073fbcd5336fff894f781275da0476e0f` Store recipe; the subsequent
stage-review-only changes do not alter either freeze command or source.
Do not start a new DL freeze. No pack or signing authorization.

### Recovered DifferentialLab baseline — owner-relayed Windows evidence

The notice-only recovery passed: 1045 original files unchanged, 139
new license files, exclusion scan NOT_FOUND. Preserve the partial
separately. Its recovered raw-equivalent fingerprint for any later
authorized stage is
`0bb118062681787f5b5506912370019eef9f5c019a10133b04b9bc1fb6645e44`.
The entry EXE SHA-256 remains
`ed3941f3b3544a199d72445ebd291f206b5ec7b8bca044588d7360a588ee335a`.
Recheck both exact fingerprints before any stage operation; use the
newest reviewed native/pack gate and the same adapted source pins.
The first isolated GUI smoke was only partial; actual numeric/plot
validation, native stage and licensing remain. No further DL freeze.
The RL-only dry-run passed and one conditional retry is in progress
according to the owner; do not initiate an additional attempt.

### Unified private app-local stage readiness (no new freeze)

Use `private_stage_preflight.py` from the exact reviewed hub commit,
with the same conventional Windows x64 CP314.11 per-app venv and
adapted source checkout, exact runtime and wheel notice preview roots,
official reviewed x64 REDIST directory and owner-reviewed raw/entry
fingerprints. Run **without** `--stage` initially; this is read-only
and checks source, metadata, notices, actual exclusions, both OpenBLAS
DLLs, CRT provider and exact aliased consumers:

```powershell
python preflight/RLDLInputs/private_stage_preflight.py --app dl --source SOURCE --raw RAW --redist REDIST --runtime RUNTIME_PREVIEW --wheels WHEEL_NOTICE_PREVIEW --raw-sha256 RAW_SHA256 --entry-sha256 EXE_SHA256
```

Replace placeholders with private actual paths and reviewed hashes;
use `--app rl` with that app's own venv and inputs. Preserve the raw
(especially recovered DL) and report. Do not copy or pack if any gate
fails. For the later, explicitly authorized **staging only** operation,
repeat the exact command with `--stage --initial NEW_INITIAL --final
NEW_FINAL`, two separate unused directories outside raw/source, and
temporarily set `STORE_CP314_NATIVE_STAGE_AUTHORIZED=1`. Clear the
variable immediately after the operation, including on failure. The
wrapper rechecks every input, copies the raw, adds exact missing
notices, runs only the adapted `--stage-metadata` branch, normalizes
the new copy, verifies the full native delta and repeats the passive
exclusion scan on the final stage. Retain the report and both copies;
no automatic retry, no pack, no signing, no application execution.
Absence of the scoped exclusions does not constitute overall security,
ABI, legal or release approval.

Separately review native loader/ABI and functional evidence, rights,
security status and exact final stage fingerprint before any pack
authorization. The existing `cp314_pack_only.py pack` gate additionally
repeats the actual exclusion scan on the exact approved stage bytes
before creating its output or invoking MakeAppx. The archive comparison
then binds the same reviewed payload bytes to the one private unsigned
MSIX. No build/pack/sign/publish authorization inferred from either
preflight or staging. Do not start another RL freeze or repeat DL.

### RegressionLab raw baseline and limited staging authorization

RL final authorized freeze succeeded on Windows (owner-relayed evidence);
no further freeze. Use exact raw fingerprint
`b05654a972109191bbf368fa9e450b711ec3b42ce8a4397fd78ce084c61a1598`
(1263 files) and entry EXE SHA-256
`b87f1f971c6799bb39a45540d7354eb707bd49f07c47b9194034998123ba7f7b`.
The original RL source and Store freezer pins are unchanged. CSV fit,
PNG export and exit passed; XLSX interaction remains indeterminate.
The locked SciPy wheel has no standalone `_cdflib` extension although
the pinned PyInstaller hook requests it. No speculative freeze retry;
confirm relevant non-exact fit confidence intervals and Hermite behavior
when reviewing the staged copy. See maintenance checkpoint for details.

Owner has now explicitly authorized one private stage invocation per app
**only after its read-only preflight passes**; not a pack authorization.
Use the reviewed RL/DL baselines and unchanged inputs above, independent
new initial/final dirs per app; preserve the raw and all private logs.
Redirect stdout and stderr separately (wrapper emits JSON on stdout,
builder diagnostics on stderr). If any stage fails, preserve evidence and
stop that app, no retry. Repeat exact stage and raw fingerprints after
inspection; do not launch the accepted stage itself if a separate smoke
copy can be used. Actual rights, functional/native/loader evidence and
specific stage SHA review precede any separate MSIX pack authorization.

### Retained stage follow-up — 2026-12-27

Both stage invocations succeeded (owner-relayed Windows reports).
The exact initial/final hashes and reports are bound in
[maintenance checkpoint](../../docs/RL_DL_MAINTENANCE_CHECKPOINT.md).
Both stage authorizations consumed; do not re-stage. Since the operator
could not find the physical raw paths for the subsequent recount, recover
them from prior private task context and compare the exact expected
ledger. New passive report-only utility (same per-app CP314 venv and
wheel roots, no builder or application invocation):

```powershell
python preflight/RLDLInputs/review_retained_stage_materials.py --app rl --raw RAW --stage FINAL --report STAGE_JSON --wheel-root WHEEL_PARENT --raw-sha256 RAW_SHA --stage-sha256 FINAL_SHA --entry-sha256 EXE_SHA --report-sha256 REPORT_SHA
```

All hashes are the owner-relayed immutable references in the checkpoint.
The utility refuses a different physical raw, stage or report, maps native
PE hashes (including exact reviewed import-name postimages) to locked
wheel members, the selected installed Python runtime or official CRT,
and lists unmatched files explicitly. Matching installed runtime bytes
are not independent component version/linked-source proof. Preserve the
private report; share only bounded sanitized summaries or unresolved
rows. Use a separate smoke copy for manual GUI checks and loaded-path
observations; never modify/re-stage the accepted final tree. No pack
authorization yet.
