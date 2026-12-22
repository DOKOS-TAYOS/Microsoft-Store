# r175 — other historical directly inventoried wheel data and app resources

This bounded technical review uses r168's exact text-only 2,507-file / 282-PE combined inventory, locked original wheel audit from r142 and the exact r167 notice reference corpus. It addresses actually present non-PE paths, not all code in the archive, complete material/rights closure, or a proposed final release. The user PC and native execution were not needed.

The [replay script](../preflight/TransToolsPackagedData/review_nonpe_wheel_members.py) validates pinned archives, every selected wheel's original lock digest and ZIP CRC, the exact notice-corpus reference bytes, and per-path recorded size/SHA-256. Eleven wheels are used: six already privately retained and [five exact reacquisitions](evidence/tt-r175-reacquired-data-wheels.json) (2,840,764 bytes combined, matched official PyPI release file digests and r142 lock). No wheel was installed, code executed from it, or wheel copied into the repo.

| Package paths (under `_internal/`) | Observed | Exact original member | Metadata not exact |
|---|---:|---:|---:|
| sklearn (non-PE) | 329 | 329 | 0 |
| tzdata | 605 | 605 | 0 |
| reportlab | 48 | 48 | 0 |
| librosa and dist-info | 55 | 52 | 3 |
| pandas templates | 8 | 8 | 0 |
| certifi | 2 | 2 | 0 |
| numpy dist-info | 24 | 21 | 3 |
| cryptography dist-info | 10 | 7 | 3 |
| typing_extensions dist-info | 6 | 3 | 3 |
| _sounddevice_data / _soundfile_data text | 2 | 2 | 0 |
| **Total** | **1,089** | **1,077** | **12** |

[Compact per-path crosswalk](evidence/tt-r175-nonpe-wheel-crosswalk.json) SHA-256 `03899dd1343346d280258c6372aae717004adf9d820dc7b2faa2e602f99f2fd2` (217,363 bytes); full detail SHA-256 `e36a07642d0dd2d15b44c270949044c41b2088c4a4ee94430cdb3a3e428a8147`. Exact means that the original wheel member path, size and digest equal the historical text inventory. The 12 nonexact paths are four `RECORD` files (changed) and four each `INSTALLER` / `REQUESTED` (not original members), in NumPy, Cryptography, librosa and typing_extensions. Do not equate historical RECORD metadata with an independently reviewed build ledger. No other unexpected non-PE differences in this scope.

56 distinct r167 original wheel notice witnesses are re-read from these exact wheels and verified against the corpus; 26 are present as exact standalone paths in r168 and 30 lack an exact standalone match at their original member path. The latter does not mean they are absent from compressed code, legally inapplicable or covered by another text. Keep distinct component and material decisions, even when text digests coincide.

## Material-specific release-shaping leads

- **scikit-learn**: 329 exact non-PE paths totaling 2,505,497 B include 68 `.lib` linker archives (143,252 B), 117 source/header paths (1,568,009 B), 20 build/config paths (33,076 B), 83 paths within tests (137,555 B), and 28 bundled dataset paths outside tests (595,174 B). These subsets overlap. [Passive .lib structure audit](evidence/tt-r175-sklearn-import-archives.json) validates all 68 exact COFF archive headers: each contains three linker/name tables, three AMD64 COFF metadata objects with only .idata and .debug$S section names, and one short import object naming a PyInit_ export and paired .pyd. 58 paired PEs occur in the same historical directory and 10 do not. This is import-library structure evidence, not proof of actual complete object semantics, runtime necessity or a right to remove/distribute the archive. The dataset scope includes bundled CSV/GZIP, descriptive RST and sample photographs; test data includes OpenML snapshots with separate provenance questions. Array API and liblinear reference texts are actual exact member paths. File extension/category and inclusion do not prove runtime need or a right to distribute. Review exact material, avoid assuming dataset/media terms are simply the project license, and consider precise exclusions only with feature/runtime/packaged-file tests and separately reviewed retention for actual source/material duties.
- **ReportLab**: 48 exact font-directory files (1,837,671 B): 23 font binaries, 18 AFM metrics, six reference texts, one DarkGarden SFD source design. The 18 AFM/PFB pairs contain actual font names including Arial, Times New Roman, Courier, Symbol, ZapfDingbats, AdobeSansMM, AdobeSerifMM, DarkGarden and CALLIG15; five TTF files include four Vera variants and hb-test.ttf. The exact upstream wheel root license is a distinct reference, not the font terms. Actual DarkGarden copying, GPL text and embedding-exception witness, its source design and reference texts, and Bitstream Vera notice are preserved by material identity. AFM copyright fields and file names are provenance leads, not rights proof. Review each font/resource family, including hb-test.ttf and the other Type 1 files, or select a reviewed minimal font scope with PDF output/embedding, glyph/locales, layout and fallback tests. Do not strip the corresponding notice or source files as an independent optimization.
- **Certifi**: exact 223,646 B certificate bundle, 113 paired PEM block delimiters and typing marker; distinct exact wheel license in corpus, not standalone at original path. This is data identity only, not validation of certificate trust or currency. **tzdata**: 605 exact files including zoneinfo metadata and `tzdata/zones`; exact `tzdata.zi` version marker 2026f, list of 598 zones, separate package/license and Apache text witnesses in corpus. Keep it separate from Tcl timezone files. Both need servicing policy and actual app offline/HTTPS/timezone functional tests as applicable.
- **librosa**: 48 exact direct paths include Python source/stubs for lazy loading, intervals.msgpack, example registry and data-index files. The reviewed wheel notice is exact at its distinct dist-info path. Inventory does not establish downloads from the example registry or actual app use; validate product network/feature behavior. Pandas' eight exact HTML/LaTeX/string/Typst templates and data-specific notices remain separate from its native link closure.
- [Recipe and hook witnesses](evidence/tt-r175-data-scope-witnesses.json): r168 exact workflow line 196 declares `--collect-all librosa --collect-data reportlab`; exact locked hooks for sklearn, certifi, tzdata and librosa declare broad data collection. This helps explain inclusion, not an execution trace. Changes to collectors/excludes are new recipe changes and must revalidate imports, library resources, GUI, PDF, locales, dates, audio, privacy/network and applicable material retention for the exact selected candidate.

## Exact app resources and boundary

[Four resource identities](evidence/tt-r175-app-resource-crosswalk.json) match the exact pinned TransTools source commit `bf741382ab2c4202d33339acede164f1371d7e9f`: contacts JSON, both locale JSONs and original wide logo. Raw source bytes were hashed and Git blob identities checked, not republished. This is not review of data rights, final privacy, accessibility, approved square Store artwork, or future product metadata.

No runtime source, locks, build recipe, installed product, native DLL selection, notices or distribution terms changed. Historical resource identity is not evidence that these bytes should be shipped in the final package. Select component/material route first; retain applicable sources and notices, only then adopt a separately reviewed minimal recipe. The archived text evidence does not establish actual final file contents, source/link closure, or compatibility at the intended Windows minimum.

Replay with the exact archives/private wheel directories and new output paths:

```sh
python -I preflight/TransToolsPackagedData/review_nonpe_wheel_members.py \
  --r168 TT_R168_TEXT.zip --r142 TT_R142_WHEEL_AUDIT.zip \
  --notice-index NOTICE_INDEX.json --notice-corpus NOTICE_CORPUS.zip \
  --wheel-dir RETAINED_NATIVE_WHEELS --wheel-dir REACQUIRED_DATA_WHEELS \
  --report NEW_FULL.json --compact-report NEW_COMPACT.json
```
