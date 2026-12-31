# Build diagnostic CI routing

This complements [LP64 routing](LP64_CI_ROUTING.md) and the [CI maintenance policy](SECURITY_MAINTENANCE.md#ci-maintenance). An automatic source check is not a native, frozen, installed, MSIX, or release acceptance result.

| Automatic checks (PR product paths and paired workflow changes) | Complete, separately authorized diagnostic |
| --- | --- |
| [Marketing desktop source checks](../.github/workflows/marketing-desktop-source-checks.yml), Windows x64 CPython 3.14.11; existing scope-contract tests, including the shared wheel recorder trigger | [Marketing desktop diagnostic](../.github/workflows/marketing-desktop-preflight.yml), existing core/google selection and temporary freeze |
| [TNE build source checks](../.github/workflows/tne-build-source-checks.yml), Windows x64 CPython 3.12.10; launcher tests and Python source syntax | [TNE frozen preflight](../.github/workflows/tne-frozen-preflight.yml) and [TNE release preparation](../.github/workflows/tne-release-preparation.yml) (the latter can attempt an unsigned identity MSIX) |
| [TransTools build source checks](../.github/workflows/tt-build-source-checks.yml), Windows x64 CPython 3.12.10; existing frozen, audio, SoXR and combined helper suites | [Frozen](../.github/workflows/tt-frozen-preflight.yml), [combined native](../.github/workflows/tt-combined-native-preflight.yml), [libsndfile](../.github/workflows/tt-libsndfile-preflight.yml), [SoXR](../.github/workflows/tt-soxr-source-preflight.yml) |
| [TransTools wheel and runtime preflight](../.github/workflows/tt-wheel-inventory-preflight.yml), existing synthetic wheel tests and source-pin input validation | Same workflow, existing runtime resolution/isolated wheel installation job only with explicit authorization and a valid reviewed source pin |

The seven complete build workflows are manual-only. With separate authorization for the **actual operations** and the exact reviewed ref, select the workflow in Actions, select **Run workflow**, choose that ref and set `authorize_diagnostic` to true. False is the default and executes no diagnostic job. Marketing retains its separate `scope` input. The TNE release-preparation workflow includes a conditional MSIX attempt; do not dispatch it if packaging is outside the authorized scope. The wheel-inventory workflow keeps automatic synthetic validation and its current manual route; choose `authorize_runtime_resolution` true only to authorize the additional runtime resolution/installation job. LP64 retains its existing `authorize_native_diagnostic` input.

The complete diagnostic steps, pins, timeouts, permissions and evidence allowlists are preserved. The automatic source routes do not execute external product code, build, freeze, package or acquire and install application dependencies. Existing TNE source and MSIX recipe checks, TT passive wheel/CRT/provider checks, security surveillance, CodeQL and workflow validation are unchanged. GitHub evaluates the entire PR diff when filtering paths: a push that only adds a document can otherwise repeat an expensive build.

Use the following from the hub root with Python 3.12+ (plus the pinned actionlint check in workflow validation):

```sh
python -m unittest discover -s ci -v
python ci/workflow_review.py --validate
```

Before integrating a change that affects native/frozen/runtime/packaging behavior, review whether retained exact-input diagnostic evidence covers it. If not, require separately approved directed evidence; keep the gate pending when not run. Do not equate a skipped or absent build job with PASS, substitute source checks for a required diagnostic, disable CI, or bypass repository protections. The routes only control when diagnostic jobs start; they do not authorize any release or Store operation.
