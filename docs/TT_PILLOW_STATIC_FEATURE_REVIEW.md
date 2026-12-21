# TransTools r167 — exact Pillow x64 feature constants (passive)

The earlier runtime-materials review noted that Pillow's generic publisher SBOM lists optional edges such as libimagequant; a string named HAVE_LIBIMAGEQUANT alone does not determine the flag. This narrow follow-up resolves the compiled constants of the exact retained Windows x64 `PIL/_imaging.cp312-win_amd64.pyd`. No Windows PE was loaded or executed, no packages were installed, and no CI was started.

**Inputs:** locked Pillow 13.0.0 wheel SHA-256 `ff3fe9eb621fbb9db4c4be33ab946f6bac5f98ab50ca8d3260503653656c961b`; extracted member size 2,662,400, SHA-256 `7140f56d38dd6cd51512f8122386bcb914c5df2a82eb5f719c973527d9213cee`. The latter equals size/hash/machine/path in the actual partial combined app inventory under `_internal/PIL/_imaging.cp312-win_amd64.pyd`. Rechecked r167 ZIP SHA-256 `60c755c855fdeb003de1e7e54822c15fe0977c270821bb730c15a4117dd742f0` and ZIP CRCs.

## Direct compiled result

| Feature constant | Value set at module initialization | Name-load VA | Setter-call VA |
|---|---:|---|---|
| HAVE_LIBIMAGEQUANT | **False** | 0x18002d197 | 0x18002d1a1 |
| HAVE_MOZJPEG | False | 0x18002d178 | 0x18002d182 |
| HAVE_XCB | False | 0x18002d305 | 0x18002d30f |
| HAVE_LIBJPEGTURBO | True | 0x18002d159 | 0x18002d163 |
| HAVE_ZLIBNG | True | 0x18002d2a5 | 0x18002d2af |

All five are registered using the exact PE import of `PyModule_AddObjectRef`. The two True flag blocks reuse the imported CPython True singleton in nonvolatile RBP with no intervening register write or direct jump bypassing its producer. The three False blocks load the CPython False singleton directly into the third x64 argument register. Two separately verified string attribute assignments register `libjpeg_turbo_version = "3.2.0"` and `zlib_ng_version = "2.3.3"`. The version constants agree with the corresponding sections of Pillow's original combined wheel notice, rather than representing CPython's independent zlib DLL version.

## Evidence chain

[Machine-readable evidence](evidence/tt-r167-pillow-flags-static-evidence.json) preserves exact byte offsets, import identities and instructions; the independent regeneration produced the same SHA-256 `3300e4fac04c80356e5412edeb3c9b38f540ad95a92f11c4a5018ea1105316f6`.

Read PE headers, imports, exports and file-backed section mappings with Python's standard library; cross-check instruction dataflow with GNU objdump 2.44. The exported `PyInit__imaging` at 0x18002d370 loads the actual PyModuleDef at 0x180275500 and jumps through import `PyModuleDef_Init`. The module definition's m_slots pointer is 0x1802735f0 with a single Py_mod_exec slot (ID 2) pointing at 0x18002cfa0, terminated after one slot. The exact CPython 3.12.10 source header `Include/moduleobject.h` at commit `0cc81280367df838c4b199f8f0378837165071c2`, blob `354d133e45ee709b5bac88428cf8abbac03ba70f`, independently confirms the slot ID and structure; the recorded x64 exception/unwind entry ends at 0x18002d36e. Thus this is the module's actual initialization path, not an arbitrary matching string or a dead data block.

For the decisive libimagequant flag, the bytes and corresponding instructions are:

    18002d190  4c 8b 05 e9 75 19 00    mov r8,QWORD PTR [rip+0x1975e9]      # IAT 0x1801c4780
    18002d197  48 8d 15 2a 5b 22 00    lea rdx,[rip+0x225b2a]              # ASCII HAVE_LIBIMAGEQUANT
    18002d19e  48 8b ce                mov rcx,rsi                        # actual module argument
    18002d1a1  ff 15 81 75 19 00       call QWORD PTR [rip+0x197581]       # IAT 0x1801c4728

The PE import table resolves 0x1801c4780 to python312.dll `_Py_FalseStruct` and 0x1801c4728 to python312.dll `PyModule_AddObjectRef`; Win64 first three arguments are RCX/RDX/R8. The flag's NUL-terminated string at 0x180252cc8 has one matching RIP-relative LEA-RDX reference in .text, which is the instruction above. The exact wheel's `PIL/features.py` maps feature "libimagequant" to this module and attribute, and its check_feature implementation returns that attribute. Other reviewed names are likewise mapped.

## Implication and boundary

This resolves the compiled feature value for Pillow's exact r167 PE: the generic SBOM's optional libimagequant edge is **not evidence of an enabled Pillow libimagequant feature**, and the same is true of XCB and mozjpeg. It supports excluding a generic-feature assumption in the material-attribution review; it does not prove that no arbitrary dormant linked object is present, certify complete licensing or allow omission of the original combined notice. The original Pillow notice and SBOM remain useful distinct references. If the final candidate repeats the same exact PE digest, the result transfers to that PE; otherwise repeat this audit. Actual runtime success/import behavior is still untested by this review.

For final candidate corroboration, the normal frozen functional probe can log `PIL.features.check_feature("libimagequant") is False` and the four other Boolean results and `version_feature("libjpeg_turbo")` / `version_feature("zlib_ng")`, with actual loaded module path/digest. This is a recommended small check inside a later already planned validation, not a request for a separate rebuild now.

**Reproduction boundary:** the review script (Python standard library + GNU objdump) verifies exact source wheel and artifact hashes, analyzes a temporary extracted PE as data, and emits the JSON and narrowly scoped text disassembly; the temporary PE is deleted. No executable ran and no binary distribution was created.
