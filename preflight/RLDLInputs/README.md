# RegressionLab and DifferentialLab — candidate input review

These draft root requirements are for **preflight only**. They are not approved locks, final SBOMs, a new production recipe or a build request. Neither set is installed by CI. The canonical source head and pyproject blob are recorded in each file; rederive them if the source inputs change.

- RegressionLab desktop matches the canonical runtime roots except Streamlit. The historical freeze excludes the web edition; the future Store adaptation should also omit the web-specific dependency and console entry point, while preserving the original repository's web feature and full source tests. A Linux desktop-only probe is compatibility evidence, not proof of the Windows dependency closure.
- DifferentialLab uses the declared runtime roots plus explicit Pillow for historical Store artwork generation. Separate artwork/freezer tools from actual production inclusion when recording the closure. Pillow is also pulled in by Matplotlib. Do not waive the open advisory for a source environment.

## Required next preflight

1. Confirm the selected exact canonical commits, source tests, Windows interactions, fixed-wheel availability, and any changed Store patch contexts. Use a reviewed conventional x64 CPython 3.14 patch, initially the documented 3.14.11 reference; verify official installer provenance and actual native versions, not just the previously recorded reference SBOM.
2. Resolve a separate wheel-only Windows x64 closure for each app, with exact versions and SHA-256 for each downloaded artifact. Keep PyInstaller, its hooks and other tools separately classified. No sdists or local wheel builds; review incompatible/missing wheels rather than silently changing the runtime or dependencies.
3. Reuse the generic [wheelhouse recorder](../TransToolsMSIX/record_wheelhouse.py) and [passive wheel inspector](../TransToolsMSIX/inspect_locked_wheels.py) where their input formats fit. Record direct/transitive dependency relationships, wheel tags, provenance, licenses/notices and native member hashes/architecture. Use official upstream data for actual versions and rights; keep any new evidence scoped to these two apps. Do not change the other project.
4. Only after lock and artifact review, validate an isolated offline environment with pip check and targeted source tests, preserve original projects and installed Store data, and update the app-specific source adapter and actual runtime notice handling. The historical 3.12.10 and Tcl/Tk 8.6.15 paths in the current workflow are not valid CP314 defaults. Review current native/CRT rights and notices separately, including app-local deployment, relevant vendor obligations and actual frozen content. Do not infer legal clearance from the presence of a notice.
5. The draft Store workflow now proposes manual, single-app, explicitly authorized construction on main only. The active historical recipe is not migrated. A later exact recipe and each private candidate require their own approval, payload checks and release-specific compliance. Do not dispatch a package workflow solely to validate these draft lists.

See the [current checkpoint](../../docs/RL_DL_MAINTENANCE_CHECKPOINT.md) and [license checklist](../../RELEASE_LICENSE_CHECKLIST.md).

## Resumable preflight (2026-12-26)

Current coordinated versions: RL 1.2.0 / Store 1.2.0.0; DL 1.1.0 /
Store 1.1.0.0. Use the [integrated recipe](INTEGRATED_RECIPE.md) for
exact provisional pins and the single adapter. Earlier input evidence
below remains historical.

This directory is the durable, **public, package-free working copy** of the
reproducible RL/DL preparation. Do not copy its drafts into the active `apps/**`,
`scripts/**` or `licenses/runtime/**` paths until an actual build is authorized.
The PR is a checkpoint, not a production recipe. Private Windows reports,
installer bytes, wheels, machine paths, unpublished products and secret material
are not committed. The source adapters are derived from public source and
historical public Store patches. Version guards intentionally prevent a release
using already-published versions; the old CP312 runtime guard remains.

- `draft-adapters/{RegressionLab,DifferentialLab}/source.json` and `source.patch`:
  exact committed upstream head and expected adapted blob hashes, not a final
  candidate. RL `49b751ea304409cb49e8ee1e3a1e8c9c761328a1`, DL
  `13cae397465bbafa1bba4dfed28a1640ae9a3027`, both functional source CI PASS.
  Reapply only in a disposable checkout, with `git apply --check` and every
  expected blob checked. Do not run their build scripts yet.
- `rl.in`, `dl.in`, `tools.in`, corresponding `*-evidence/requirements.lock.txt`,
  `wheel-inventory.json`, `inspection-metadata.json`, `target-wheel-verification.json`
  and `verify_target.py`: exact historical Windows CP314.11 diagnostic inputs,
  hash metadata and dependency edges. RL 19, DL 14, tooling 9 wheels (27 distinct).
  The earlier root file bytes remain unchanged for their hash bindings: the DL
  later pyproject change only removed fixed Pyright venv settings. Not approved
  to build; both source audits flag Pillow 13.0.0, CVE-2026-137940. The detailed
  member metadata omits notice text; re-acquire the matching official wheel when
  actually required. Never infer final inclusion from wheel membership.
- `osv-wheel-version-matches.json`, `nvd-native-reference-matches.json`: historical
  version matches, not applicability assessments. See the current native review below.
- `cpython-3.14.11-amd64.exe.spdx.json`, `native-source-provenance.json` and
  `runtime-notice-reference/manifest.json`: official installer reference and
  exact verified source archive/member hashes. No private installer or actual
  runtime JSON. Run `python restore_runtime_notice_references.py NEW_DIRECTORY`
  only when the notices are needed; it retrieves matching official source
  archives and restores only the 52 reviewed notice candidates after checking
  size, hashes and paths. No extraction of whole archives; not a final notice
  bundle. The prior 52 local reference bytes matched the manifest.
- `inspect_cp314_runtime.py`: previous broad reference inspection, retained for
  reproducibility. The Windows operator observed CP314.11, OpenSSL 3.5.10,
  Expat 2.11.0, SQLite 3.50.4, zlib-ng 2.2.5, Tcl API 9.0.5 and Tk header 9.0.
  Missing loose Tcl/Tk scripts caused exit 1. This is not evidence that the runtime is missing.
- `inspect_tcltk_runtime.py`: **focused follow-up**, supports embedded DLL ZIP,
  companion ZIP and loose script layouts, without a GUI or extraction. Exact
  [Tcl](https://github.com/python/cpython-source-deps/blob/tcl-9.0.5.0/library/init.tcl)
  and [Tk](https://github.com/python/cpython-source-deps/blob/tk-9.0.5.0/library/tk.tcl)
  markers reviewed; [CPython 3.14.11 _tkinter](https://github.com/python/cpython/blob/v3.14.11/Modules/_tkinter.c)
  mounts the Tk DLL's embedded ZIP, and
  [PyInstaller 6.22.3](https://github.com/pyinstaller/pyinstaller/blob/v6.22.3/PyInstaller/utils/hooks/tcl_tk.py)
  detects zipfs (and must retain the DLLs). For a future changed runtime only, run with the **same existing**
  interpreter: `python inspect_tcltk_runtime.py NEW.json --prior-reference OLD.json`
  (omit the optional argument only if old JSON unavailable, then compare the
  DLL hashes with the previous report). Return only sanitized results. Targeted Windows report confirmed both embedded and companion script ZIPs and
  identical script/notice hashes. The earlier checker rejected CRLF and duplicate
  identical markers; both are corrected. Exact upstream Tcl/Tk script and notice
  bytes converted to CRLF match the four reported SHA-256 values. Local 9 inspector
  tests plus 5 restoration tests PASS. No new Windows check is needed.

- [Native reference review](NATIVE_REFERENCE_REVIEW.md) separates 25 initial NVD
  matches and documents normalized API-version checks (14 SQLite, 0 Tcl/Tk).
  Retain conditional review until exact product; no source/production audit waiver.
- [Runtime notice plan](runtime-notice-plan.json) and
  `stage_runtime_notice_preview.py`: validate and stage five verbatim matching
  reference notices from a restored reference directory. Run
  `python stage_runtime_notice_preview.py RESTORED_REFS NEW_PREVIEW` only for
  reference staging, not packaging. Output is marked NOT_APPROVED_FOR_BUILD.
  The actual five references staged locally; 5 new tests, 19 total tests PASS.
  Additional CPython/native/CRT obligations remain explicit in the plan.

**Remaining:** assess actual candidate native dependencies and Pillow corrected
wheel availability; select new versions and exact approved locks, update the
actual runtime notice integration; review redistribution,
capabilities and actual Store listing, authorize private candidate(s) separately. See the [roadmap and checkpoint](../../docs/RL_DL_MAINTENANCE_CHECKPOINT.md).

- [Windows source checks](WINDOWS_SOURCE_CHECKS_20261226.md): both apps'
  representative SQLite-block probes and focused adapter DPAPI checks passed.
  The RL follow-up used the 19 exact locked CP314.11 Windows x64 wheels and
  passed pip check. The new `rl-sqlite-source-windows-reference.json` is a
  sanitized transcription of the owner-relayed result. The
  `recipe-drafts/{RegressionLab,DifferentialLab}/sqlite-exclusions.patch`
  overlays and accompanying JSON metadata are isolated, validated drafts with
  exact adapter preimage/postimage hashes. Final frozen absence and installed
  checks remain; the historical active recipe and version guards are unchanged.

- [CP314 private recipe draft](CP314_PRIVATE_RECIPE_DRAFT.md) and [native decisions](NATIVE_RELEASE_DECISIONS.md): checked CP314 runtime/notice preparation, exact wheel/lock preflight, 11 verified public source notice files, sequential CP314 builder overlays, conditional Pillow exclusions, narrowed CRT alias symbols and native redistribution gates. Source/license variants confirmed by owner; actual provider and source/material scope still open. No construction authorized.

- [OpenBLAS source and notice reference](openblas-source-reference/source-and-notice-evidence.json):
  full public source/wrapper trees verified, standalone wheel DLL hashes
  matched and identical original Windows notices recovered. LP64 original
  build provenance and GCC runtime rights/material scope still open.
  [Pack-only gate](cp314_pack_only.py) and third recipe overlay separate
  raw freeze, notice/metadata staging, provider review and one explicitly
  approved SDK pack. Eleven synthetic tests passed; not activated or run
  on actual packages.

- [Windows CP314/REDIST reference](windows-redist-reference.json): both exact preflights PASS, 10 official REDIST hashes/owner-relayed valid Authenticode and all three required alias exports. Scoped attributes protect exact lock/notice bytes; [native staging helper](stage_app_local_crt.py) prepares the proposed app-local route independently of freezing and packing. Four synthetic tests PASS; actual Windows candidate/rights review still pending.


## Current integrated recipe

See [INTEGRATED_RECIPE.md](INTEGRATED_RECIPE.md) for the single exact
adapter per app, candidate-only versions, source distribution separation,
manual package-free GitHub source preparation and private one-freeze /
one-pack route. Earlier overlay and diagnostic records remain for
provenance. App-local official CRT and unchanged original OpenBLAS
wheel DLLs are the selected technical direction, still conditional on
review and actual candidate evidence. New compiler notice references and
actual Community 2026 terms review are in
[NATIVE_RELEASE_DECISIONS.md](NATIVE_RELEASE_DECISIONS.md).
No candidate construction authorized.


- [Full recipe and Store license follow-up](STORE_LICENSE_REVIEW_20261226.md):
  exact full GitHub source materialization and independent manifest +
  mocked freezer authorization checks PASS, 20 focused existing tests
  per app. [Notice gate](verify_release_notices.py) verifies actual
  staged project/native reference and reviewed wheel notice bytes,
  including the two PyInstaller input notices; 13 synthetic pack gate
  tests PASS and exact notice-only reference fixture PASS. No freezer,
  package construction or publication. The actual partner/recipient terms
  and applicable OpenBLAS obligations still require review.
