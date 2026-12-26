# RegressionLab and DifferentialLab — release preparation, NOT authorization

26 December 2026. Scope: the two approved source updates and their future free
Store editions. Source and Store release channels are distinct. This is a
concise decision packet linked to the existing
[20-item compliance checklist](STORE_RELEASE_PLAYBOOK.md#mandatory-release-compliance),
[license gate](../RELEASE_LICENSE_CHECKLIST.md),
[native/rights review](../preflight/RLDLInputs/STORE_LICENSE_REVIEW_20261226.md),
[functional acceptance](FUNCTIONAL_ACCEPTANCE.md), and
[live checkpoint](RL_DL_MAINTENANCE_CHECKPOINT.md). It does not replace or
mark those checks complete, and contains draft release copy only.

## Release identities

| | RegressionLab | DifferentialLab |
|---|---|---|
| Source version | 1.2.0 | 1.1.0 |
| Proposed source Git tag | `v1.2.0` | `v1.1.0` |
| Exact integrated source commit | `781b6f4a5183e9f1d7032b9d3ece26830fef9d71` | `f75c04a6196cb587ba916f584a365a4b1bea9c96` |
| Source PR / post-integration CI | [#50](https://github.com/DOKOS-TAYOS/RegressionLab/pull/50) / [PASS](https://github.com/DOKOS-TAYOS/RegressionLab/actions/runs/52009474858) | [#39](https://github.com/DOKOS-TAYOS/DifferentialLab/pull/39) / [PASS](https://github.com/DOKOS-TAYOS/DifferentialLab/actions/runs/52009460431) |
| Previously published Store version | 1.1.5.0 | 1.0.2.0 |
| Proposed Store version | 1.2.0.0 | 1.1.0.0 |
| Store product ID | 9MWSB69HRS4R | 9NMFN3JQW7N9 |

Tags are proposed using the conventional version name; check that each is
available and matches the project's existing tag naming before creation.
No tags, release objects, binaries or Partner Center edits created here.
Do not tag a later main commit just because it is newer. If main changes
after the pin, evaluate that delta separately; use exact reviewed
commits. Do not attach private MSIX or third-party REDIST binaries to
public GitHub source releases by default.

## Draft GitHub release notes (English)

### RegressionLab v1.2.0

- Improved desktop and Streamlit data handling: stale fitting results are cleared
  when uploaded content or the operation changes, including same-name file
  replacements; intentional loop history remains available for unchanged data.
- Added optional in-memory plot generation and reusable explicit exports;
  retained the existing desktop workflow and Streamlit edition.
- Hardened XLSX parsing with defusedxml, avoided persistent web upload previews,
  and documented local versus hosted data handling.
- Recommended Python 3.14 while retaining Python 3.12+ support; expanded CI and
  dependency auditing. Safer installers preserve existing configuration.
- Clarified MIT source licensing and third-party notices. See the changelog and
  security policy for details. The source and Store editions have distinct
  dependency sets; this is not a claim that every upstream advisory is fixed.

### DifferentialLab v1.1.0

- More practical 2D PDE default grids (100 × 100) with manual refinement retained.
- Corrected documented equation definitions, initial data and selected presets;
  clarified labels of valid simplified models. Some corrected models' previous
  coefficients are not interchangeable. Consult the catalog notes and changelog.
- Cancellable calculations for standard and advanced problems; improved
  result layouts, plot proportions, polar/surface views and mathematical labels.
- Improved N-body preset dimension handling and separate conserved-quantity
  diagnostics.
- Expanded supported-runtime CI and dependency auditing while retaining
  Python 3.12+; clarified third-party license scope.
- See the changelog for the model-level changes and numerical test scope.

## Draft Store update text (English / Spanish)

Only use after private candidate/installed acceptance confirms these claims.
Do not claim complete accessibility, all-model accuracy, universal speed,
blanket security clearance, or actual publication ahead of evidence.

**RegressionLab — en-US**

Improved file handling and plotting, including safer XLSX parsing and explicit plot export. Updated the
desktop runtime to Python 3.14 and improved dependency maintenance.
RegressionLab remains free.

**RegressionLab — es-ES**

Mejoras en el manejo de archivos y gráficas, incluido el procesamiento
más seguro de XLSX y la exportación explícita de gráficas. Actualización del entorno de escritorio a Python
3.14 y mejoras en el mantenimiento de dependencias. RegressionLab sigue
siendo gratuito.

**DifferentialLab — en-US**

Improved results layouts and mathematical plot labels. Calculations can
now be cancelled, and 2D PDE defaults are more practical while allowing
manual refinement. Corrected selected equation definitions and presets
and improved N-body diagnostics. Updated the desktop runtime to Python
3.14. DifferentialLab remains free.

**DifferentialLab — es-ES**

Mejoras en la disposición de los resultados y la notación matemática de
las gráficas. Ahora se pueden cancelar los cálculos; las mallas iniciales
de EDP 2D son más prácticas y permiten refinamiento manual. Se corrigieron
determinadas ecuaciones y valores predeterminados y se mejoraron los
diagnósticos N-body. Actualización del entorno de escritorio a Python
3.14. DifferentialLab sigue siendo gratuito.

## Decision and evidence gates

| Order | Required evidence / action | Responsible | Status |
|---|---|---|---|
| 1 | Verify exact source pin and successful CI; preserve all source/web features. | Chat / GitHub | PASS for both integrated pins; code unchanged since freeze. |
| 2 | Preserve exact raw/entry and exclusion reports; no repeated freeze. | Luna | Both candidate baselines available, raw scope only. |
| 3 | One separately authorized stage per app, official signed REDIST, independent delta/postimages, notices, actual final-stage exclusions and hashes; stage smoke and loader. | Luna | Both stages PASS, authorizations consumed; raw physical recount, manual smoke and loader pending. RL confirmed-exit process result needs review. |
| 4 | Assess actual component roster, native and wheel advisories, MIT/third-party notices, REDIST rights and recipient terms, OpenBLAS/Fortran/winpthreads obligations; no unresolved material distribution-rights blockers. Record evidence with exact stage hash. | Chat; Luna/owner if specific missing evidence | Partial reference review only. |
| 5 | Verify free price, actual active listing locales, privacy/support links, terms/license fields and recipient delivery/assent. Compare against prepared EN/ES terms; preserve third-party/MIT rights. Confirm the full 20-item worklist, including privacy/runtime behavior, accessibility, data retention and applicable marketplace declarations. | Luna/owner, Chat reviews | ADA 8.11 previously confirmed. Actual Additional license terms blocked by Partner Center. No listing changes authorized by this packet. |
| 6 | Approve exact stage SHA/identity and one private MSIX pack per app only once eligible, after refreshed advisory checks. Verify SDK hash, archive-vs-stage and final package SHA, WACK and allowed private signing/install route as separately approved. | Owner authorization; Luna executes | Not authorized or performed; no pack before reviewing stage. |
| 7 | Inspect actual source/GitHub and Store candidate personally with owner; confirm desktop/web distinctions, smoke and narrow/DPI limitations, test safe upgrade/privacy, product metadata and version. Do not call certification or install success legal clearance. | Owner with Luna; Chat supplies bounded prompt | Pending. |
| 8 | With explicit publication decision only: exact approved source tag/release; reviewed Store PR integration and package submission/availability, certification and post-install evidence, separate final payload snapshot in security registry, keep previous versions in watch. | Chat/GitHub and owner/Luna Partner Center | Pending. |

Before pack, recheck current advisory records and exact final input
applicability. Do not rebuild merely for a notice problem or a known
excluded implementation. Never suppress the monitor to turn a real alert
green. The new private input snapshots do not establish shipped versions;
reconcile actual stage/MSIX/native inventory before promoting a new
published record. Preserve the existing published snapshots.

A possible new security update, genuine scientific failure, incompatible
runtime or unresolved redistribution right is a reason to stop and
evaluate, not a reason to silently replace a frozen binary or rerun a
consumed construction attempt.
