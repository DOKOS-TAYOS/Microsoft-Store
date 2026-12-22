# TransTools — CPython Tcl/Tk data evidence (r175)

This is the bounded follow-up to the **CPY-TCLTK** row of the [technical decision matrix](TT_COMPONENT_REVIEW_DECISION_MATRIX.md), not a licence determination or a new candidate. The historical r168 combined inventory is the observed payload; r174's [passively extracted exact installer references](evidence/tt-r174-tcltk-exact-acquisition.json) identify CPython 3.12.10's Tcl/Tk installer component. The earlier Tcl/Tk/zlib DLL export checks are not repeated.

## Actual data path and byte correspondence

The r168 inventory has **926** files in the three scoped trees, totalling **4,290,727 bytes**. Every path maps to a unique corresponding installer CFFILE member ID and exactly matches its size and SHA-256.

| Observed r168 tree | Files | Bytes | Observed subgroups |
|---|---:|---:|---|
| `_internal/_tcl_data/` | 832 | 3,162,778 | tzdata 609; msgs 127; encoding 82; root 10; http1.0 2; opt0.4 2 |
| `_internal/_tk_data/` | 89 | 851,433 | root 34; ttk 24; msgs 18; images 13 |
| `_internal/tcl8/` | 5 | 276,516 | 8.4 (2), 8.5 (2), 8.6 (1) |

The Tcl module files are `platform-1.0.19.tm`, `platform/shell-1.1.4.tm`, `msgcat-1.6.1.tm`, `tcltest-2.5.8.tm` and `http-2.9.8.tm`. The CAB correspondence is generated from the original installer path-prefix and member-ID encoding (separator/non-ID punctuation to underscore; plus sign to `_P`), not inferred from equal digest alone. All 926 resulting member IDs are distinct. Data groups, images, encoding/locale/time-zone tables and module packages still require actual notice applicability review, rather than automatically being attributed under one generic CPython/Tcl label.

[Per-path machine-readable evidence](evidence/tt-r175-tcltk-data-crosswalk.json) (SHA-256 `bde09eb4bf01ec568e96d8c2712f018b8d24cf343d699a492c4f6e00a49b78a3`) contains the explicit column-format rows (path, member ID, size, hash, CAB folder and uncompressed offset and primary member ID), source pins, folder digests, Tix checks and notice references. A second passive replay reproduced the JSON byte-for-byte.

## Passive source acquisition and validation boundary

The retained setup ZIP SHA-256 `17e4ee587e0ecee4674040da8b248e151475ff65becae18fe0ec81f8312b5035`, exact retained MSI `55c96ffad69b1c834aa52e11b9ce41637a178ba6ad6607e83956044834276e2a` and MSI CAB stream `fbde258c31aee62a329c152102ef05461e0b84d1d4a13b4a035b314cfdfbf7e6` were rehashed. The r174 extraction established their relationship, with the original Burn payload and MSI stream validations; r175 reuses those exact retained bytes. The exact setup and historical evidence ZIPs passed CRC testing. All 393 original inner CAB CFDATA checksums were revalidated, including every folder. Bounded passive decompression read all 13 folder streams and reconstructed all 1,470 logical member identities from 1,463 distinct contiguous uncompressed ranges: seven aliases share an equal offset and size with another member. An in-memory single-folder CAB wrapper per folder preserves original compressed data and original checksum records byte-for-byte, normalizing the primary member's CFFILE folder index and accounting for duplicate equal ranges rather than extracting the same range twice. No checksum was waived or original input mutated, and no DLL, installer, Tcl/Tk interpreter or application was executed. No raw installer, binary or decompressed data is included in these documents.

## Tix and notice distinctions

The exact installer contains 244 member IDs under the specific Tix 8.4.3 tree (including `tix84.dll`), representing 240 distinct size/hash pairs. The historical inventory shows no Tix path-component match and no exact size/hash overlap with those 240 pairs. The historical executable archive lists `tkinter`, its common/dialog/constants/file/font/message/simple-dialog modules and `ttk`, but no Tix module-name match. Matplotlib's STIX fonts/notice are unrelated to Tix and excluded from this test. These are bounded negatives for the observed individual paths, bytes and module-name listing, not a proof about arbitrary embedded/static material or the future installation.

The r167 reference corpus and index were revalidated; relevant exact, separately identified notice texts are:

| Reference | Bytes | SHA-256 prefix | Historical observation |
|---|---:|---|---|
| CPython 3.12.10 distribution `LICENSE.txt` | 36,874 | `e502c6b8…` | Contains Tix and Tcl/Tk references; not observed as a standalone exact inventory file |
| CPython source `LICENSE` | 13,936 | `3b2f81fe…` | Identical text at `typing_extensions-4.16.0.dist-info/licenses/LICENSE`; that path is not a CPython runtime attribution decision |
| Tcl 8.6.15 source `license.terms` | 2,255 | `c0a69a2b…` | Exact corpus text retained; no standalone Tcl notice in the scoped `_tcl_data` tree or identical inventory file |
| Tk 8.6.15 source `license.terms` | 2,267 | `2cde822b…` | Exact corpus text retained, distinct from installed notice bytes |
| Tk 8.6.15 bin-deps `amd64/lib/tk8.6/license.terms` | 2,307 | `0d1e4405…` | Exact match to installed CAB member and observed `_internal/_tk_data/license.terms` |

The Tk demo and non-demo licence member IDs in installer folder 10 share the same 2,307-byte range; the r168 data notice corresponds to the non-demo member. The exact CPython umbrella distribution notice names Tix; that fact does not prove that the historical application bundles Tix. Full notice identity/source pins appear in the evidence rather than repeating raw notice text. Keep the CPython distribution, Tcl, Tk, component-specific data notices and the Tix exclusion evidence separately attributable. The reviewer must still decide applicable terms, complete final notices/materials, and verify these dispositions against the final retained candidate. No runtime, source, lock, production package or licensing decision is changed.
