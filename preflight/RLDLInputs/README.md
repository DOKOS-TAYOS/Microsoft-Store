# RegressionLab and DifferentialLab — candidate input review

These draft root requirements are for **preflight only**. They are not approved locks, final SBOMs, a new production recipe or a build request. Neither set is installed by CI. The canonical source head and pyproject blob are recorded in each file; rederive them if the source inputs change.

- RegressionLab desktop matches the canonical runtime roots except Streamlit. The historical freeze excludes the web edition; the future Store adaptation should also omit the web-specific dependency and console entry point, while preserving the original repository's web feature and full source tests. A Linux desktop-only probe is compatibility evidence, not proof of the Windows dependency closure.
- DifferentialLab uses the declared runtime roots plus explicit Pillow for historical Store artwork generation. Separate artwork/freezer tools from actual production inclusion when recording the closure. Pillow is also pulled in by Matplotlib. Do not waive the open advisory for a source environment.

## Required next preflight

1. Confirm the selected exact canonical commits, source tests, Windows interactions, fixed-wheel availability, and any changed Store patch contexts. Use a reviewed conventional x64 CPython 3.14 patch, initially the documented 3.14.11 reference; verify official installer provenance and actual native versions, not just the previously recorded reference SBOM.
2. Resolve a separate wheel-only Windows x64 closure for each app, with exact versions and SHA-256 for each downloaded artifact. Keep PyInstaller, its hooks and other tools separately classified. No sdists or local wheel builds; review incompatible/missing wheels rather than silently changing the runtime or dependencies.
3. Reuse the generic [wheelhouse recorder](../TransToolsMSIX/record_wheelhouse.py) and [passive wheel inspector](../TransToolsMSIX/inspect_locked_wheels.py) where their input formats fit. Record direct/transitive dependency relationships, wheel tags, provenance, licenses/notices and native member hashes/architecture. Use official upstream data for actual versions and rights; keep any new evidence scoped to these two apps. Do not change the other project.
4. Only after lock and artifact review, validate an isolated offline environment with pip check and targeted source tests, preserve original projects and installed Store data, and update the app-specific source adapter and actual runtime notice handling. The historical 3.12.10 and Tcl/Tk 8.6.15 paths in the current workflow are not valid CP314 defaults. Review current native/CRT rights and notices separately, including app-local deployment, relevant vendor obligations and actual frozen content. Do not infer legal clearance from the presence of a notice.
5. The Store build workflow is intentionally not changed here. A later exact recipe and each private candidate require their own approval, payload checks and release-specific compliance. Do not dispatch a package workflow solely to validate these draft lists.

See the [current checkpoint](../../docs/RL_DL_MAINTENANCE_CHECKPOINT.md) and [license checklist](../../RELEASE_LICENSE_CHECKLIST.md).
