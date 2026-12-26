# Integrated RL/DL Store recipe — package-free checkpoint

**Coordinated version draft — provisional source PR pins.** The owner
approved RegressionLab 1.2.0 and DifferentialLab 1.1.0, with matching
four-part Store versions. These are exact source PR heads, not released
tags or authorization. Refresh the pins after integration if the commits
change; retain the [maintenance checkpoint](../../docs/RL_DL_MAINTENANCE_CHECKPOINT.md).
The prior integrated recipes remain in Git history.

**Not authorized for construction or distribution.** This is the selected
technical direction for a future private Windows candidate. It replaces
manual overlay application and the old CP312 build-and-repack sequence;
published packages and canonical source main branches remain unchanged.

| App | Exact canonical source | Proposed Store version |
| --- | --- | --- |
| RegressionLab | `4d8138ffb8a7519056be0eadc95f6fbf907e35ab` | 1.2.0.0 |
| DifferentialLab | `0e467332520112c97489b0790cb14ed1534713af` | 1.1.0.0 |

The [integrated RL](integrated/RegressionLab/source.json) and
[integrated DL](integrated/DifferentialLab/source.json) manifests bind
each unchanged canonical commit, original/preimage and adapted/postimage
Git blobs, patch SHA-256, earlier component-patch digests and prospective
version. Earlier overlays are traceability references, **not additional
patches to apply**. Project metadata, display version, citation and changelog now come from
the canonical source release drafts. Shared improvements are not patched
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
materialization from the new provisional pins and a second validator
pass also succeeded. Targeted Linux/Python 3.12.16 tests passed: RL 47
(manifest, activation, release metadata and logs), DL 21 (manifest,
activation and release metadata); Store materializer/pack-only fixtures
17. Ruff lint/format and staged diff checks passed on both adapted trees.
No actual freezer invocation; no final Windows candidate or license claim.
The proposed central workflow performs this validation after materialization
and is manual source preparation only. It
requires explicit confirmation and main, and never invokes the old
CP312 builder, PyInstaller, MakeAppx or public artifact retention.
The separate lightweight workflow validation can run on a workflow PR.
No workflow dispatch or merge is authorized here.

## Preserve all original distribution channels

The canonical source stays MIT and continues to declare Python >=3.12;
the repository main branches, tags, and launchers have not been changed
by Store adaptation. Canonical RegressionLab retains Streamlit as a normal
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
   MinGW/winpthreads reference texts added by copy-stage. Generate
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
