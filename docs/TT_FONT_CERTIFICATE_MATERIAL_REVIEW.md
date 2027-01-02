# 2026-12-25 — TransTools: narrow font/data and CA material review

**Documentary recommendation, not a component selection, a rights clearance, or permission to change the recipe.** This uses the exact historical [r175 other wheel data crosswalk](TT_OTHER_PACKAGED_DATA_REVIEW.md), [Matplotlib crosswalk](TT_MATPLOTLIB_PACKAGED_DATA_REVIEW.md), [TT cp314 release metadata](evidence/tt-cp314-wheel-metadata-2026-12-25.json), and [recipient material delivery plan](TT_SOURCE_MATERIAL_DELIVERY.md). The historical tree was disposed of. The exact final payload and terms still require reviewer/publisher approval. No files/wheels/sources downloaded to a builder, installation, PDF rendering, tests, freeze, package or distribution occurred.

## ReportLab: first review a narrow exclusion of unused font resources, rather than clearing every historical font

Historical ReportLab 5.1.3: 48 exact members under its font directory, 1,837,671 bytes, including 23 binaries, 18 AFM metrics, six texts and a DarkGarden design source. The [published candidate wheel](https://pypi.org/project/reportlab/5.1.3/) is a universal wheel with the same published digest as the historical lock (`1e2f6879aa1c62c329620f2658204a2bf48dd4203d03d2b221b43aa466deb372`); this is not revalidation of the retained or final material. The old broad collection included these resources, not proof the app uses them.

**Direct source witness.** Fetched all 69 Python Git blobs of the existing exact TT draft `0261d4a07a5ccb5fb5b942e3a53d369d99ae626b` using the [previously fixed 69-file roster](evidence/tt-cp314-native-security-source-review-2026-12-25.json); all 69 returned lengths matched the previous total 620,451 UTF-8 bytes. New case-insensitive literal search for reportlab/matplotlib, registerFont/registerTypeFace, FontProperties/TTFont/EmbeddedType1Face, FontManager/findfont/font_manager, rcParams, font assignments and .ttf/.otf/.afm/.pfb names matched only:

| Exact Git blob | Source witness |
| --- | --- |
| [src/core/exporters.py](https://github.com/DOKOS-TAYOS/TransTools/blob/0261d4a07a5ccb5fb5b942e3a53d369d99ae626b/src/core/exporters.py), `a67f747180fed75fb105d590f5f105c26ac65cdc` | L11–12 imports Agg/Figure for chart export; L73 saves PNG; L99–102 imports ReportLab standard layout; L117 names Helvetica-Bold; L143 adds raster chart; L169 PNG; L220–222 imports default styles/paragraphs/tables; L238 sets table header Helvetica-Bold. |
| [src/frontend/ui_dialogs/data_view_dialog.py](https://github.com/DOKOS-TAYOS/TransTools/blob/0261d4a07a5ccb5fb5b942e3a53d369d99ae626b/src/frontend/ui_dialogs/data_view_dialog.py), `659c52b2463dfc0574620011d33ad786813d9d1c` | L11–17 selects TkAgg and imports FigureCanvasTkAgg/Figure/pyplot. |

The protected readable-export dispatcher also calls the same PDF/PNG renderer. No direct literal match for a custom font registration API or a font-file path in this roster. This is **not** a proof of indirect library behavior, style configuration, fallback glyphs, dynamic registrations or absence in the actual package. It does not cover third-party sources.

The official [ReportLab font guide](https://docs.reportlab.com/reportlab/userguide/ch3_fonts/) distinguishes references to the standard PDF fonts from embedding other Type 1/TrueType fonts; the guide uses DarkGarden as an example and describes fallback to Symbol/ZapfDingbats and limited glyph coverage. The [developer FAQ](https://docs.reportlab.com/developerfaqs/) likewise treats built-in standard font names separately from embedded font programs. Referencing Helvetica by name in a PDF is not the same act as redistributing a bundled font binary. Historical Vera and DarkGarden notices/source are separate from the ReportLab root license. The [GNOME/Bitstream grant announcement](https://blogs.gnome.org/foundation/2003/01/22/gnome-foundation-and-bitstream-inc-announce-long-term-agreement-to-bring-high-quality-fonts-to-free-software/) supports the Vera redistribution/renaming/no-standalone-sale lead; the exact included notice, not the announcement, governs the bytes. Do not equate the DarkGarden embedding exception with a general exemption from GPL conditions for distributing the font itself. Other AFM/PFB families and hb-test.ttf still need exact grants if retained.

**Proposed least-change route for the next authorized recipe and one candidate:** determine whether standard ReportLab text/layout, table and raster-chart PDF functionality work without distributing the optional `reportlab/fonts/` directory. Review the existing broad hook/collector and use a precise reviewed exclusion only if the isolated functional check succeeds; do not strip source and license text from a font family while preserving its binary. Preserve actual ReportLab package notice and required resources. If a family proves necessary, include only that family together with its applicable notices and source/delivery obligations (and test the actual final inventory; if not cleared, stop). Do not alter upstream wheel contents or falsify RECORD; document exact frozen exclusion. No blanket removal of fonts across the whole application.

Reuse the existing directed PDF, PNG and installed acceptance coverage; add only missing cases: generate synthetic ES/EN report with accented names, supported punctuation/symbols and multi-page tables, protected readable PDF export, PNG chart/UI TkAgg. Inspect generated PDF font dictionaries, embedded font streams (if any), output rendering, glyph fidelity and fallback on the intended installed Windows configuration; verify the exact final font/notice inventory. No real sensitive records or new test infrastructure. If functionality, font rights or scope cannot be reconciled, retain reviewed resources or stop before candidate selection.

## Matplotlib: distinguish necessary rendering data from optional legacy resources

The same exact Matplotlib 3.11.2 version is pinned, but cp314 wheel published digest differs from the historical cp312 input: `ecea603dd2fbf8242fd31a305a8b12a4ece2de28096870c65fdd0d1e35b8d9a6` vs `c5c1c68ee401fc98271263410f0e5ce88285abacf7627132914e8adf3d70ff43`. Both app chart paths above actually use this library; earlier r175 recorded 40 TTF and 61 AFM plus exact separate notices. It is not safe to treat ReportLab and Matplotlib font directories as interchangeable or remove all Matplotlib data. Reconcile the new wheel member-by-member with the existing exact references, including distinct DejaVu, STIX, BaKoMa, Last Resort and Adobe PDF core metric notices; if retained, resolve 41 legacy AFM metrics with no separate matched grant and style provenance/terms. The official v3.11.2 upstream combined-license page was not readable in this review tool; do not claim new legal clearance for those rows. The r175 exact wheel texts remain the primary review inputs. No font/legal conclusions transfer solely by version or visual similarity. Keep required text, mathtext/default/fallback resources and actual applicable notices. If unclear rights remain on truly unused legacy files, consider only a narrow documented exclusion with the same existing chart/PNG/UI coverage, localized labels and fallback checks. Native matplotlib providers remain separately open.

## Certifi: concrete source delivery and trust servicing input

Historical `certifi 2026.11.20` data crosswalk records an exact 223,646-byte PEM bundle (113 paired delimiter blocks), plus typing marker. Its exact wheel license was separately observed in the private corpus. Same universal wheel metadata as historical: `7422df25243767b9877031a2248cb14d09ddac9beee846f4cef3d5c9191d488f`. Official [exact release files](https://pypi.org/project/certifi/2026.11.20/) now additionally identify `certifi-2026.11.20.tar.gz`, published SHA-256 `af1cb240a8133f105aa52684a3a3258339d7f2fd0bd4e2812698ff5cf5588c4e`. Metadata only, not acquired/verified. The [upstream license](https://github.com/certifi/python-certifi/blob/master/LICENSE) identifies the Mozilla-derived CA material; use the actual pinned release notice and [MPL 2.0 §§3.1–3.4](https://www.mozilla.org/en-US/MPL/2.0/). MPL obligations apply to covered material, not automatically to unrelated independent app files. If executable-form covered material is distributed, make its corresponding Source Code Form available by reasonable timely means and tell recipients how; preserve notices and recipients' MPL source rights. For source-form material preserve its license and notice too. Review actual source form of the bundled certificate data, source archive/generated build route if required, and actual frozen Python modules, rather than equating a PEM path or an upstream latest link with source compliance.

Add this exact sdist reference to the **proposed** release-specific retained source/material roster if the final candidate includes the covered Certifi material. Verify archive digest and its exact license/source/data mapping; retain the true source form as applicable, provide a version-specific recipient route via the existing GitHub materials channel after approval. No offer or URL published. Do not modify the CA bundle or disable TLS verification. The [upstream README](https://github.com/certifi/python-certifi) explicitly does not support local additions/removals. Reassess known CA changes/security and selected exact bundle before each new distribution; evaluate actual HTTPS/trust-store use and any network claims independently, without implying any app telemetry or changing the approved privacy posture. Historical delimiter counts are not a trust or security test.

**Nonoperative draft addition only** to the existing ES/EN downstream terms, if applicable to the selected material and approved:

- ES: Los componentes cubiertos por la MPL 2.0 conservan los derechos y avisos de esa licencia. Cuando se distribuyan en forma ejecutable, la forma de código fuente correspondiente y la información para obtenerla estarán disponibles en el canal de materiales de la versión aprobado; ninguna condición adicional limita los derechos sobre esa forma de código fuente.
- EN: Components covered by MPL 2.0 retain the rights and notices under that license. Where distributed in executable form, the corresponding Source Code Form and instructions for obtaining it will be available through the approved version-specific materials channel; no additional term restricts rights in that Source Code Form.

This is not a standalone license or legal advice. Bind the real channel and material to the real candidate; review the final protective Microsoft terms, third-party notices, recipient rights, privacy and source-delivery arrangements together. All previous security, source retention, build, distribution and Store authorizations remain unchanged.

## 2026-12-28 — step 80: exact selected font/data crosswalk and Certifi source route

Independent comparison of the verified step75 TNE projected and TT
candidate inventories finds **all 104** Matplotlib font/data paths exactly
equal by relative path, byte count and SHA-256. The step77 TNE font
review applies to these unchanged TT bytes too; do not repeat it or
remove any resources in this step. The same 63,442-byte Matplotlib
aggregate LICENSE is already pinned for TT by the step21 notice plan,
SHA-256 `822e8e528147569a41975592aee19c11992ab667ba50451cd929031d5fc74491`.
Re-use the one step79 inspection of that exact text; confirm its eventual
TT placement, actual linked FreeType version and any resulting notice
delta. The selected TT projection contains zero `_internal/reportlab/fonts/`
rows. Independent readback of its two synthetic exported PDFs preserved
all 200 ordered markers, accented text and literal special characters,
with 3 and 4 pages respectively. Retain the root ReportLab license from
the existing notice plan. No new freeze, font deletion or PDF rerun.

**Certifi identity and source link:** the exact official release tag
`2026.11.20` resolves to [commit
bf6a4859](https://github.com/certifi/python-certifi/tree/bf6a4859116b0cba96673893e394298bbe529b1f).
Independently read and hashed the pinned raw repository bytes:

- `certifi/cacert.pem`, Git blob
  `cabacb43cad0290a0f99ddee068f46b2adf483a1`, 223,646 bytes, SHA-256
  `bb92c6ac31c92f4f553bffd6bf093db02c858c23e111b0b4df9bafa3fdbe00d1`:
  **exact** match to `_internal/certifi/cacert.pem` in the step75 TT projection.
- `LICENSE`, Git blob `62b076cdee58ec8f34034141ba0befd9015b0c7e`,
  989 bytes, SHA-256
  `e93716da6b9c0d5a4a1df60fe695b370f0695603d21f6f83f053e42cfc10caf7`:
  exact step21 retained wheel-notice row, slated for final package
  `licenses/python/certifi/certifi-2026.11.20.dist-info/licenses/LICENSE`.
- `certifi/core.py`, Git blob
  `1c9661cc7c2f6917c2506a30b2710002f81ab23a`, 3,394 bytes, SHA-256
  `5c55f2727746e697f7edac9e17c377d8752e0da7ecca191531b3b80403d61dad`:
  pinned upstream source identity, not a bytecode-to-source equivalence
  assertion. Existing runtime module witness and step75 exact delta
  evidence remain the frozen-Python basis.

These results close the certificate data-to-pinned-source and license
identity crosswalk, not all source-form, availability or redistribution
requirements. Preserve the exact component notice, use the pinned
repository and exact [PyPI source release](https://pypi.org/project/certifi/2026.11.20/)
reference in the final TT material index, and retain the sdist with its
previously recorded published SHA-256 if required by the approved
delivery route. The source archive itself has not been acquired or
hashed here. The applicable [MPL 2.0 sections 3.1–3.4](https://www.mozilla.org/en-US/MPL/2.0/)
rights, actual source availability and no-extra-charge versioned
recipient route must be preserved. No additional application-wide
license, changed CA trust bundle, source offer, publication or legal
approval inferred. TNE does not contain this Certifi data path; no
Certifi clause or material asset is indicated for TNE by this review.
