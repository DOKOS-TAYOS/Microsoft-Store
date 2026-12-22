# TransTools r175 — Matplotlib packaged data, font and notice crosswalk

**Technical attribution only, not a component selection, license/rights decision or final notice approval.** Scope: the historical r168 combined text inventory, not an actual retained/current release candidate. This extends the MATPLOTLIB B-row of the [component decision matrix](TT_COMPONENT_REVIEW_DECISION_MATRIX.md); no successful native diagnostic has been repeated.

## Exact passive identity

The retained locked Windows CPython 3.12 Matplotlib 3.11.2 wheel is 9,349,409 bytes, SHA-256 `c5c1c68ee401fc98271263410f0e5ce88285abacf7627132914e8adf3d70ff43`. Checked it against the exact r160 wheel-input record, its ZIP CRCs and the r168 artifact/inventory hashes. The scoped historical `_internal/matplotlib/` roster has **212/212 exact original wheel matches** by path mapping, size and SHA-256: all **204/204 `mpl-data/` members** (9,648,626 bytes, zero absent or extra paths) and all **8/8 AMD64 `.pyd` members** (4,940,288 bytes). Each corresponding wheel RECORD entry also matches. This is a match to historical inventory identities, not re-reading the disposed r168 payload.

The [machine-readable crosswalk](evidence/tt-r175-matplotlib-data-crosswalk.json) preserves every scoped path/member/size/hash, data category, candidate reference IDs, passive font metadata and notice identities. Its SHA-256 is `ff0ac2d01c6b922fcc9d99873bd6ae5886b3578c3ea70f2b92a55bb79e941d8a`; two independent local replays produced byte-identical JSON. All wheel/corpus inputs remain private. No file was installed, rendered, rewritten or loaded. The key distinction is **exact material identity** versus the still-open legal review of that material and its actual delivery.

## Fonts and accompanying texts

| Actual historical data group | Exact files | Evidence lead and limitation |
|---|---:|---|
| DejaVu Sans/Mono/Serif (including Display), 2.35 | 14 TTF | SFNT family/version/name records; separate exact `LICENSE_DEJAVU` (4,816 B) identifies Bitstream/DejaVu and Arev text. |
| STIX General, NonUnicode, SizeOne–Five Sym, 1.0.0 | 17 TTF | SFNT records; exact `LICENSE_STIX` (5,476 B) includes conversion/modification statement; wheel combined LICENSE additionally names `STIX*.ttf` (section lines 1088–1199). |
| Computer Modern/BaKoMa | 8 TTF + 6 AFM | TTF embedded version 1.1/12-Nov-94 and AFM headers; wheel combined LICENSE names both `cm*.ttf` and `cm*.afm` (lines 352–393). Do not apply a different test-font AMS/PFB section to these actual data paths. |
| Last Resort High-Efficiency | 1 TTF | Embedded version 16.000 / Unicode 16.0.0 and license record identities; combined LICENSE explicitly names exact TTF (648–745). |
| Other legacy AFM metrics | 41 AFM | Per-file FontName/FamilyName and hashed copyright/Notice header lines. Distinct from PDF core directory, with no separate permission text matched for this group here; review separately. |
| PDF core metrics | 14 AFM + one readme | Explicit Adobe 14-file directory statement in exact 828-byte `fonts/pdfcorefonts/readme.txt`, with accompanying header notices. Preserve and review together; do not extend its scope to the 41 separate legacy AFM files. |

These groups account for 40 TTF, 61 AFM, two TTF notice files and the PDF-core readme. Each TTF name table was read passively with bounds checks; family/subfamily/version and raw copyright (40/40) and license description/URL field identities (32/40; not present in the eight Computer Modern TTF name tables) are retained without assuming embedded text alone suffices. AFM files are metrics rather than the corresponding full font programs.

All **three** r167 Matplotlib reference rows match exact wheel notice bytes and private corpus members. Both TTF-directory notices have separately matching historical payload paths; the 63,442-byte `matplotlib-3.11.2.dist-info/LICENSE` (SHA-256 `822e8e528147569a41975592aee19c11992ab667ba50451cd929031d5fc74491`) has **no separately matching r168 inventory file**. That is a file-identity observation, not proof no copy exists inside an archive or that a historical distribution was compliant/noncompliant. The PDF-core readme is a distinct additional text beyond those three corpus rows.

## Other actual resources: provenance leads, not blanket clearance

- **31 styles:** `Solarize_Light2.mplstyle` explicitly has a combined LICENSE section (1062–1085); its own initial comments also identify Solarized and ggthemes. The exact initial provenance comment digests of `bmh`, `fivethirtyeight`, `ggplot` and three `petroff` variants are retained; they identify additional source leads, not permission. Other style paths, including seaborn-derived names, have wheel-level identity and no individual grant concluded here.
- **15 sample-data files:** 14 assets plus exact 128-byte README describing sample use. `Stocks.csv` explicitly identifies Yahoo Finance in its first comment; its exact line digest is retained, not an assertion of data redistribution rights. Other photos, stock/example data, images and example assets only have exact path/member identity in this review. Their individual provenance, terms and necessity remain open.
- **51 image resources** and **three other data files** (`matplotlibrc`, `kpsewhich.lua`, `plot_directive/plot_directive.css`) match the exact wheel; no individual asset permission inferred from packaging.
- The eight exact `.pyd` matches are **native PE references, not ordinary data**. The combined LICENSE lists FreeType, HarfBuzz, libraqm and SheenBidi against `ft2font.*.so`, and QHull against `_qhull.*.so`; these are attribution leads for reviewing the Windows `.pyd`, not evidence of actual selected object/archive members or linkage, versions or source closure. Other combined LICENSE source/test/JS sections are catalogued separately; this pass does not resolve their executable/archive presence.

Use these concrete rows to review final selected asset necessity, role, applicable texts, delivery and maintenance. If sample/unused files are omitted, make an explicit reviewed recipe change and verify the actual app/plots/save/export paths thereafter. Do not silently drop notices, assume wheel-level license covers every resource, or claim corresponding-source coverage for native libraries. No payload, source, lock, package, install scope, Windows minimum or publication was changed.

## Reproduce with private exact inputs

```sh
python -I -B preflight/TransToolsPackagedData/review_matplotlib_data.py \
  --r168 TT_R168_TEXT.zip --wheel matplotlib-3.11.2-cp312-cp312-win_amd64.whl \
  --wheel-inputs R160_EXACT_WHEEL_INPUTS.json --corpus-index R167_INDEX.json \
  --corpus R167_NOTICE_REFERENCE_CORPUS.zip --report NEW_JSON
```

This standard-library replay verifies all pinned input archive/JSON hashes, ZIP CRCs, inventory/RECORD identities and existing notice corpus contents. It does not import Matplotlib or execute packaged code. Full wheel, source, asset, font and notice bytes are not committed by this review.
