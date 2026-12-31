# TransTools OpenBLAS LP64 CI routing

This is the narrow LP64 exception to the general [CI maintenance policy](SECURITY_MAINTENANCE.md#ci-maintenance). Do not apply it to unrelated workflows or required checks.

- [LP64 source checks](../.github/workflows/tt-openblas-lp64-source-checks.yml) run automatically on changes to LP64 product inputs or either paired workflow YAML. They run the Windows x64 CPython 3.12.10 helper tests and pinned export-contract hash check, with no third-party source acquisition, build, freeze, package or distribution.
- The [native diagnostic](../.github/workflows/tt-openblas-lp64-preflight.yml) retains its complete pinned source/toolchain materialization, build, ABI, map, probes and text-only evidence steps. Dispatch the exact reviewed ref manually, only with separate authorization: in Actions, select **TransTools OpenBLAS LP64 source preflight**, Run workflow, choose the reviewed ref, and set `authorize_native_diagnostic` to true. Leaving it false runs no native job. No automatic PR or push event triggers this diagnostic.
- GitHub evaluates the accumulated PR diff, not just its latest commit. The [cancelled native diagnostic](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/52957172584) illustrates why a documentation-only push to an existing product PR cannot safely avoid the original build trigger.
- A source-check PASS or skipped manual job is **not** native acceptance. If native inputs, materialization, build, ABI or numerical behavior change, keep the applicable native gate pending until a separately authorized exact-input diagnostic passes or existing evidence is shown to cover those inputs. Never use a skipped job or a changed check name as a substitute for a required native check. Do not disable workflows or skip CI to avoid the build.

From the hub root, run the focused routing checks with Python 3.12+, plus the reviewed actionlint binary as described in the general CI policy:

```sh
python -m unittest discover -s ci -v
python ci/workflow_review.py --validate
python -m unittest discover -s preflight/TransToolsOpenBLAS -p 'test_*.py' -v
```

The automated source-check job reports `Native compilation, ABI comparison and probes: NOT RUN.` No new native binary is produced by those checks.
