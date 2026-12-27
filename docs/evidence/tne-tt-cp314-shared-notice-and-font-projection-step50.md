# Step 50 — notice comparison and optional TT font test preparation

Preparation only. No package changes, rights clearance, launch, signature, installation, publication or command authorization. Keep the existing private MSIX test installations and the original source/frozen/native candidates intact.

## Shared CPython reference

Compared the exact step-32 TNE and step-45 TT assembly inventory rows with `preflight/RLDLInputs/runtime-notice-plan.json` at Microsoft-Store PR #193 head `e2c3ce860d12d63dbd668f114ea04187d900fb8b` (independent RL/DL review). Five version-specific reference materials match every applicable row in both inventories by size and SHA-256:

| Reference | TNE | TT | SHA-256 |
|---|---|---|---|
| CPython Expat 2.11.0 COPYING | match | match | `31b15de82aa19a845156169a17a5488bf597e561b2c318d159ed583139b25e87` |
| OpenSSL 3.5.10 LICENSE.txt | match | match | `7d5450cb2d142651b8afa315b5f238efc805dad827d91ba367d8516bc9d49e7a` |
| zlib-ng 2.2.5 LICENSE.md | match | match | `6c9f0d975b41afaa34d22f55bb8986ce69e5cb7ad327cb2b28820cd425edf5ee` |
| Tcl 9.0.5.0 license.terms | not collected | match | `c0a69a2bfd757361ec7e6143973b103c90409316b49e9c88db26ad6388e79f16` |
| Tk 9.0.5.0 license.terms | not collected | match | `2cde822b93ca16ae535c954b7dfe658b4ad10df2a193628d1b358f1765e8b198` |

TNE has no `_tkinter.pyd`, Tcl/Tk DLL or `libtommath.dll` in the reviewed inventory; TT has them and the associated notices. The selected installed CPython LICENSE.txt also matches both candidates (35,407 bytes, `935cf13e19f8c31b497d20b05d73623431a226b230c3599bc30fa3348979bc68`). This comparison does not imply other linked components have been independently cleared. The HACL* generated-code attribution correction remains necessary and is already pinned in `tne-tt-cp314-hacl-notice-delta-step49.json`. No further candidate changes follow from this limited comparison.

## TransTools ReportLab 5.1.3 font-only trial

The existing candidate carries the optional `_internal/reportlab/fonts/` subtree with Adobe/Monotype Type 1 files lacking an established redistribution basis for this candidate, other optional fonts and their notices. The pinned app-source review did not identify custom ReportLab font registration. Rather than assert that all fonts are dispensable, test the exact separate copy below; a passing PDF test is mandatory before any final pack projection. The original ReportLab software license (`licenses/python/reportlab/reportlab-5.1.3.dist-info/licenses/LICENSE`) remains in any final assembly. Do not remove Matplotlib fonts or the original source or wheels.

- Step-42 `reports/native-inventory.json` inside `hub-pr192-tt-step42-evidence.zip`: file SHA-256 `d7b29ad23cf9c70c6474b555351a6872c96440fdf19491cceeccff41908b25b5`.
- Immutable native candidate: 1,577 rows, 345,566,232 bytes, canonical SHA-256 `c0c9d8e325f0bd427aa15232955aedf701db04012acc04535a8ecdfb95049850`.
- Exactly 48 rows removed (no PE files), 1,837,671 bytes, canonical SHA-256 `79f7815e69e7db99af6f6db27b72b9544b7ae62b6614851b687d3b5af479527c`. All 48 rows match the step-45 prepack inventory.
- Test-only projected copy: 1,529 rows, 343,728,561 bytes, canonical SHA-256 `2c72af39071c66e7457e35dc294b867a017e768ba3bcd04f8666266bd6709341`. No added or changed file rows. Both native and installed package baselines are untouched.

`preflight/CP314Runtime/preview_tt_reportlab_font_exclusion.py` defaults to prediction, with a pinned inventory and no payload writes. If separately instructed, its explicit `--confirm-private-test-copy` switch creates a fresh disjoint test payload after verifying the step-42 native tree and checks all resulting rows and the unchanged original. It deliberately does not pack or execute anything. An incomplete failed copy is not approved for use. Use the existing CPython 3.14.11 x64 environment. No refreeze, reinstall, compilation or new dependencies are required.

After an authorized private trial: use isolated synthetic data, Spanish and English PDF content with accented characters, multi-page content, standard fonts and populated graph export, check PDF text, pagination and rendering, and observe normal close. Do not simulate acceptance, use personal data, or default to a repeated launch on failure. If the optional font removal impairs functionality, stop and review the specific fonts required for a narrower, rights-reviewed selection. The final packaging recipe must not be changed until the trial result is accepted; combine any successful change with HACL* and the independently selected recipient/source materials in one final assembly.

Local validation: exact read-only projection against pinned step-42 inventory passed; 12 portable unit tests passed (5 new clone/project safety tests + 7 existing HACL*/retained-assembly tests). Windows materialization and functional tests have not run. No redistribution clearance is inferred.
