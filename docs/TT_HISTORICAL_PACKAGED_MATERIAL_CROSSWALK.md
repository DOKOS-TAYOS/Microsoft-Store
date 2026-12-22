# r175 — historical packaged material crosswalk and remaining decision boundary

Read the [r174 owner decision packet](TT_RELEASE_OWNER_DECISION_PACKET.md) and [technical component decision matrix](TT_COMPONENT_REVIEW_DECISION_MATRIX.md). This is an independent bounded technical attribution step, not final candidate content, a legal conclusion, source offer, or authorization. The actual r168 frozen binary tree was not retained: all historical claims refer to the exact earlier text inventory/archive listing, compared to independently verified reference bytes and metadata.

The [disjoint coverage audit](evidence/tt-r175-nonpe-union-audit.json) validates **all 2,225 non-PE paths** (22,103,784 bytes) of the r168 2,507-file / 282-PE combined inventory against the five evidence groups and one generated archive record. No path is double counted or left unclassified.

| Evidence scope | Historical non-PE files | Exact reference path, size and digest / disposition |
|---|---:|---|
| [CPython Tcl/Tk/tcl8 data](TT_CPYTHON_TCLTK_DATA_REVIEW.md) | 926 | 926, exact verified installer CAB members |
| [Matplotlib resources](TT_MATPLOTLIB_PACKAGED_DATA_REVIEW.md) | 204 | 204, exact original wheel; separately 8 PE matches |
| [Other wheel resources](TT_OTHER_PACKAGED_DATA_REVIEW.md) | 1,089 | 1,077 exact; 12 generated/changed dist-info metadata |
| [Exact app resources](evidence/tt-r175-app-resource-crosswalk.json) | 4 | 4 exact pinned source blobs (no raw contacts/logo/locales reproduced) |
| [Freezer direct setuptools data](TT_ARCHIVE_MODULE_ATTRIBUTION.md) | 1 | 1 exact original setuptools wheel member |
| base_library.zip | 1 | Whole historical inventory identity only; generated archive bytes not retained |
| **Total** | **2,225** | **2,212 exact reference identities, 12 generated metadata, 1 generated archive inventory-only** |

The 2,212 exact reference identities account for 20,631,410 bytes. The 12 metadata files total 138,657 bytes; the separate generated base_library.zip is 1,333,717 bytes. This is coverage of **historical non-PE file paths**, not a completion percentage for release readiness or a statement that all generated content has been rehashed.

[Freezer/archive name-level crosswalk](TT_ARCHIVE_MODULE_ATTRIBUTION.md) accounts for 3,042 PYZ names and 15 pre-PYZ CArchive code entries using runtime wheels, PyInstaller/hook/setuptools, pinned app/Store source and CPython references. All 43 exact locked runtime wheels are now privately available: 2,554 named runtime entries route to 2,550 specific member-name candidates plus four namespace-directory candidates, with no metadata-only runtime wheel left. [The additional 20 reacquisitions](evidence/tt-r175-reacquired-runtime-wheels.json) total 5,080,444 bytes and match lock hashes; no installations. The listing cannot establish marshalled PYZ contents, actual byte equality or complete runtime use. The underlying generated code archive and base_library.zip must be retained and independently bound to an authorized final candidate.

## Decision work now more concrete

- Do not use blanket project notices for embedded or optional material: ReportLab's exact font/source/notice paths, Matplotlib font/style/sample data, Tcl/Tk/Tix distinctions, sklearn's shipped source, linker archives and test/dataset/media paths, vendored setuptools source, certificates/timezone data and app resources are now separately identified. Exact reference equality or presence of a notice does not establish a right, necessity, complete source/relink closure or entitlement to rely on terms.
- Consider a precise, independently reviewed minimization recipe where material unnecessary for the selected functionality can be excluded and material duties are still met. The historical collection arguments and hooks explain broad data inclusion. Do not remove a dataset/font/code/notice based on path alone. Validate actual selected PDF/plot/GUI/audio and locale/timezone behavior, import/hidden-import and library-resource discovery, privacy/network and applicable retained materials; do not assume production equivalence from this passive analysis. 
- These observations refine the B-row technical references (APP-FREEZER, CPY-TCLTK, MATPLOTLIB, PY-WHEEL-DATA, SKLEARN, NUMPY/PANDAS and associated resource notices) without deciding the A-row redistribution and product routes. Next use the component-specific decision packet; finalize actual reviewed redistribution/source/recombination/servicing and product/OS choice, then adapt a privately retained recipe. Do not repeat successful native diagnostics or spend effort recovering unavailable historical linked-object details when a separately reviewed controlled new route is selected.

No TransTools upstream, release locks/runtime, collector options, package, final notices, actual material delivery or rights decisions changed. No installer/native execution, Windows build or MSIX upload/publication. No owner's PC needed for the bounded technical attribution step. The actual selected minimum, device/consent/installed and portal gates remain distinct.

Audit replay needs the exact historical ZIP and the five group JSON files:

```sh
python -I preflight/TransToolsPackagedData/audit_nonpe_coverage.py \
  --r168 TT_R168_TEXT.zip --evidence-dir docs/evidence --report NEW_AUDIT.json
```
