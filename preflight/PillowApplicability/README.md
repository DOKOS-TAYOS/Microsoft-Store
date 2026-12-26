# Pillow ImageMath applicability — exact private onedir payload

The owner selected a conditional no-exposure route rather than waiting solely
for the scheduled fixed Pillow release. CVE-2026-137940 /
[GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
concerns Pillow's integer ImageMath implementation; normal PNG decoding,
resizing and plotting do not by themselves establish affected execution.

Prefer a reviewed official fixed wheel if available. If retaining the
affected-version input for a private candidate is separately authorized,
evaluate explicit PyInstaller exclusions for `PIL.ImageMath` and
`PIL._imagingmath` in the **new** recipe. Do not copy exclusions into historical
recipes, edit wheels, suppress an audit, or infer a production source pin.
Use the normal exact wheel/notice/native review, and test the actual source
and frozen image/logo, plotting and export paths. The source environment
still contains the affected package and its audit finding remains visible.

## Inspect the actual candidate, not a reconstruction

In the existing reviewed tool environment with PyInstaller 6.22.3, after a
separately authorized private freeze, run from the hub (Python 3.12+):

```powershell
python preflight/PillowApplicability/verify_payload.py --app tne --root <actual-frozen-directory> --entry-sha256 <reviewed-exe-sha256>
```

For TransTools select `--app tt`. Supply the actual main executable SHA-256
from the independent candidate inventory and retain the output privately.
The tool parses the main CArchive, embedded PYZ and base_library.zip, and
hashes all loose files; it rejects unexpected extra executables, known loose
archive types, additional embedded archive/dependency entries, malformed
archives and changed input. No application, frozen code or module is executed.
The parser requires the locked reader version and normal onedir layout.

- Exit 0: affected implementation **names not found** across the inspected
  indexes and loose tree; this is evidence for a narrow candidate-specific
  non-applicability decision, not an automatic release/security pass.
- Exit 1: a relevant name remains. Review or service the candidate; do not
  declare non-applicability.
- Exit 2: incomplete inspection. Resolve the error or use independently
  reviewed exact archival evidence; never infer absence.

Reconcile the report's executable and inventory identity with the actual
staged/package postflight, including any changed paths and embedded content.
Retain existing review of native bytes, other components/advisories,
notices, exact distribution closure, normal startup and functional tests.
Absence of the implementation names in the expected reviewed build is not
proof for an arbitrary renamed or concealed binary, the source environments,
other candidates, or later user-added modules. If a candidate departs from
the known layout, inspect the actual additional material before a decision.
Follow the existing Store release gates and central security ledger; do not
retire the version-level finding or change protected checks based on this
tool. Revisit maintenance when a compatible official fixed release is available.

## Optional positive application-component check (reviewed CP314 x64 recipes)

For the newly prepared private CP314 TNE and TT candidates, add
`--require-app-components` to the same command. This reuses the actual
candidate's four name lists and unchanged inventory; it does not execute
the application or parse another executable. The default ImageMath
report and exit meanings are unchanged. The additional `app_components`
report independently identifies required names and missing names:

- TNE: Matplotlib's lazy pyplot/patches/path and Agg/SVG/PDF modules,
  Pillow Image and PNG plugin, selected plotting dependencies, CP314 x64
  extensions and Matplotlib configuration/default font. Distribution
  metadata is not Python module code. The original CP314 raw independently
  had none of these 24 names even though ImageMath was absent.
- TT: protected Store main/runtime hook CArchive names, required code
  for audio/plotting/reporting, the selected PortAudio and libsndfile
  paths, contacts, bilingual locales and logo. This does not select or
  prune auxiliary audio DLLs.

With the option, exit 1 also means at least one required application
name is missing, even if the ImageMath `assessment` is `not_found`.
Inspect both assessments. Required names present is only positive
presence evidence, not import closure, resource byte identity, actual
native loading, export correctness, security clearance or permission to
distribute. Use this profile only for these reviewed CP314 recipes; do not
apply it to old CP312 evidence. Test actual image exports and app-specific
features after separate authorization. No additional reader/install/freeze
is necessary just to reuse the already retained original archive names.

## Portable regression tests

```bash
python -m unittest discover -s preflight/PillowApplicability -v
```

The tests exercise synthetic payload names and failure cases, not real
Windows package contents.
