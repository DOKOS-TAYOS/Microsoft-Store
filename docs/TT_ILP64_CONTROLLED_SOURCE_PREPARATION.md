# TransTools ILP64 OpenBLAS — source-only controlled rebuild preparation

2026-12-22. Follow-up to the [exact original publishing artifact review](TT_OPENBLAS_ILP64_ORIGINAL_PUBLISH_REVIEW.md), not a new selected runtime. The ILP64 path is separate from the r164/r168 LP64 controlled diagnostic. This preparation neither authorizes a build nor decides the publisher's license, exception, source-offer, or servicing obligations.

## What is now independently pinned

* Original wheel: `scipy_openblas64-0.3.34.237.2-py3-none-win_amd64.whl`, SHA-256 `a9115196d496c31db5065144b214d2906835843bd150b25ea175051993f0c44d`; exact publish artifact 12107349095, run 39048610721. Its x64 DLL has 20,589,568 bytes, SHA-256 `4e39871015dc1470c682dc512497ee22cc0dd189fc35aac1d6767605843f2a7a`. Rechecked the retained artifact/wheel CRCs and hashes without installing or loading the DLL.
* Wrapper configuration [MacPython/openblas-libs 596ed7c4](https://github.com/MacPython/openblas-libs/tree/596ed7c42625e6a85b03cd1112b019d2e4c4b350), Git tree `c2ef989a093a65b0d1907486348299487cbf139f`. The untruncated recursive Git tree metadata (60 entries, 49 blobs, 10 subtrees, one gitlink) was reconstructed and every tree SHA-1 matched; verified raw bytes for 15 relevant blobs, including [Windows workflow](https://github.com/MacPython/openblas-libs/blob/596ed7c42625e6a85b03cd1112b019d2e4c4b350/.github/workflows/windows.yml), [build script](https://github.com/MacPython/openblas-libs/blob/596ed7c42625e6a85b03cd1112b019d2e4c4b350/tools/build_steps_windows.sh), both notices, patch/version files, test and package wrapper. The raw `openblas_commit.txt` selects `v0.3.34-237-g1ad90fb1`; its pinned gitlink resolves the full SHA.
* [OpenMathLib/OpenBLAS 1ad90fb1](https://github.com/OpenMathLib/OpenBLAS/tree/1ad90fb122f1e5d06646c40d807c7d48f38f7d9b), Git tree `e7f527d234c6d020962007ecf039ea72203a569f`. Retrieved the untruncated recursive Git metadata: 12,741 entries (12,622 blobs, 119 subtrees, **no** gitlinks), with every tree hash including the root reconstructed from names, modes and Git object identities. Verified **8 actual raw source blobs**, including all four modified preimages, both source notices and two ABI headers. This establishes the complete expected tree *roster*, not a copy of every source byte. The full source archive, all wrapper bytes and actual build-time material kit have **not** been acquired/verified.
* Exactly two Windows patches in the pinned wrapper: [make-libs](https://github.com/MacPython/openblas-libs/blob/596ed7c42625e6a85b03cd1112b019d2e4c4b350/patches-windows/openblas-make-libs.patch) (927 bytes) and [win32 pool-queue-link](https://github.com/MacPython/openblas-libs/blob/596ed7c42625e6a85b03cd1112b019d2e4c4b350/patches-windows/openblas-win32-pool-queue-link.patch) (2,919 bytes). Each passed `git apply --ignore-whitespace --check` and was applied in order only to a separate partial scratch copy of its verified raw preimages. Guarded a single `Makefile.rule` VERSION edit from pinned `pyproject.toml` (`0.3.34.237.2`). Four paths changed as expected: `exports/Makefile`, `common_thread.h`, `driver/others/blas_server_win32.c`, `Makefile.rule`. Recorded exact before/after hashes and line-ending counts. Wrapper `.gitattributes` protects patch bytes; the Win32 source has CRLF while other preimages do not. This local partial application is not the actual Windows build checkout or a compiled result.
* The original wheel notice (46,462 bytes, SHA-256 `7317b3a9eb806cc83a0cc6b1c7c2fbe6018eed556daa9996e6e3a727a2a5bfbe`) is reproduced **byte for byte** from the two exact wrapper notice blobs (`LICENSE.txt`, `tools/LICENSE_win32.txt`), each converted from LF to CRLF, joined by literal LF shell echo separators (LF + four hyphens + LF LF). The raw LF assembly alone is not the wheel bytes. Route this exact notice separately from the prior 236-object corpus. This identity does not establish linked-object coverage, exact original compiler stdout/map, exception eligibility or redistribution rights.

Machine-readable [source/recipe/ABI preparation](evidence/tt-r174-ilp64-source-preparation.json) records the source/recipe Git identities and tree-roster checksums, four pre/post patch identities, baseline wheel and notice hashes and both app/probe requirement rosters. Raw source bytes, recipe files and large metadata rosters remain scratch/private review materials, not public workflow artifacts or production files.

## Distinct ILP64 baseline

Parsed the original DLL export table from raw PE bytes without executing it. It has **10,064** named entries occupying all ordinal slots 1–10,064, zero unnamed occupied ordinals, zero forwarded exports. Canonical sorted full name/ordinal/forwarder manifest SHA-256: `dda57fad4041b0354ac6d72649a395a9a621cac33d833dba52ec29ef4c307bf5` (UTF-8 JSON with sorted object keys, compact separators, LF suffix; envelope keys `named_exports`, `unnamed_nonzero_export_ordinals`, `ordinal_base`, `function_table_entries`; each named row has `name`, `ordinal`, `forwarder`). Do not reuse the LP64 export roster or link trace.

Both exact retained r168 graphs (archive 6b354a19… independently hashed/CRC checked) bind the same original SHA-256 at `_internal/numpy.libs/libscipy_openblas64_-4e39871015dc1470c682dc512497ee22.dll`. Only these two PEs import that basename directly:

| Consumer | Named normal import symbols |
|---|---:|
| `numpy/_core/_multiarray_umath.cp312-win_amd64.pyd` | 22 |
| `numpy/linalg/_umath_linalg.cp312-win_amd64.pyd` | 35 |

All 57 required names are distinct and present in the exact baseline export table (no forwarders; no delay imports to that basename in the retained graphs). The complete requirement set and original ordinals are in the JSON. The ILP64 DLL itself has 157 direct symbol requirements across 14 provider basenames in these graphs. This is historical graph scope only; dynamic/performance/installed behavior is not established by imports.

## Proposed isolated recipe adaptation, if later approved

1. **Acquire privately and fail closed**: complete raw wrapper and OpenBLAS source bytes; verify every expected Git blob/mode, path, tree and gitlink, record full byte manifests and retained archive hashes. Use a reviewed isolated source copy; no fetching changing refs, no path collisions or unexpected files, no uncontrolled line-ending changes. Verify both exact patches/selected version, apply to source copy, retain actual patched and generated inputs. Do not execute the historical script: it fetches/resets/cleans source, deletes output directories, performs install/copy/packaging stages; workflow also installs tools and uploads artifacts. Do not change upstream, project lock or historical wheel metadata/RECORD.
2. **Toolchain and effective flags**: historical workflow declares Rtools 4.0.0.20220206, x64 UCRT64; exact original compiler/linker stdout not recovered. If the approved private tool archive from r164 is selected, verify its independent hash and actual compiler/archives/runtime-source identities before building. Use isolated tool paths, clean explicit environment; no unattended installation/download. Verify pinned ILP64 `INTERFACE64=1 SYMBOLSUFFIX=64_ LIBNAMESUFFIX=64_ SYMBOLPREFIX=scipy_ LIBNAMEPREFIX=scipy_ FIXED_LIBNAME=1`, output `libscipy_openblas64_.dll`. Use the pinned x64 UCRT static LDFLAGS and full flags in the JSON; critically `-fdefault-integer-8` in the Fortran options. This is not the LP64 recipe. Record actual effective make variables/compiler/link commands and versions, generated headers and config, DLL/source/artifact identities. No compile until private build scope and retention approved.
3. **Map and material gates**: require a real new raw linker map and reject `libquadmath.a(` member linkage (upstream gate); independently enumerate selected runtime archive members and linked objects, source/patch provenance, toolchain inputs, import libraries and static libs. Compare actual linked member list to retained inputs; unexplained objects or absent/empty map fail. Keep actual pristine, patched, generated and link-time files, raw map, detailed logs and binary output privately before cleanup. Hash-bind the actual candidate to its exact material manifest, reproducible independent rebuild/replacement test and evidence, not merely a recipe or archive identity. The absence of one runtime archive family is not evidence that all others are covered. LP64 results do not prove ILP64 linkage or notice adequacy.
4. **ABI gate**: independently parse complete original and candidate PE export names, every ordinal, forwarders, x64 machine, direct and delay imports and required basename closure; require the full original export/ordinal roster plus all 57 actual consumer names. Any difference needs explicit review, not normalization or silent tolerance. Preserve LP64 as a separate pinned control. Test only within a private unpacked/staged copy; do not disguise a replacement as the original wheel hash or alter installed WindowsApps. Record actual final filename and candidate digest and load from only the intended absolute path. Verify all PE consumers/providers/dynamic paths again for the actual combined candidate.
5. **Explicit integer-width and numerical gate**: review generated headers and `scipy_openblas_get_config64_`/actual loaded DLL configuration for ILP64. Use bounded, typed calls against original/candidate in separate fresh processes (e.g. CBLAS GEMM with documented enum parameter types and signed 64-bit dimensions/strides; Fortran `scipy_dgesv_64_` with 64-bit integer arguments and guarded 64-bit pivot/INFO outputs, initialized high bytes so a 32-bit write cannot masquerade as equivalent). No huge dimension/overflow probe. Verify separately NumPy dot/matmul and representative float/complex linalg solve/eig/SVD, shapes/dtypes, finite results, known-answer residuals and reviewed baseline comparison criteria, with exact path/hash of the loaded ILP64 image and no accidental LP64/external module substitution. Fix the criteria before running; unexpected changes/failures block. In an eventual selected actual freeze, repeat combined synthetic audio/DPAPI/numeric checks, collect loaded native modules and exercise production app features; no claim that these small tests cover all BLAS/LAPACK functions.
6. **Publisher/final gates**: reviewer must select whether the existing attested DLL or a different controlled candidate is allowed and resolve linked-object/source/notice/exception/recombination/servicing obligations, actual approved availability/material delivery and release scope. A controlled rebuild cannot retroactively recover the historic link map or confer rights. Real clean/installed Windows minimum, actual device/privacy/migration/GUI, final assembly, signed MSIX/WACK and Partner Center remain separate and unvalidated.

No native execution, upstream build script execution, source/tool installation, lock change, candidate replacement, private/full candidate build, production MSIX, Store action or release recommendation was performed. No equivalent prior diagnostic was repeated.

## r196 — private retained ILP64 recipe prepared

2026-12-24. The owner confirmed the conditional engineering/retention
direction in r195. The existing original wheel is not selected for release.
The dormant [adapter](../release/TransTools/retained_ilp64.py) uses the already
tested LP64 raw Git-blob materializer, PE/map reader and toolchain recipe
without altering the LP64 diagnostics or any CI workflow. It binds the actual
r174 JSON identity, materializes pristine 12,622 source blobs and all 49
regular wrapper blobs after verifying the exact commits/trees and sole gitlink,
and creates a separate build copy. Both patches and the version edit must
match all four reviewed pre/post identities; all other source blobs must
remain identical. It preserves member lists and both raw trees.

The adapter derives the build script from the exact LP64 Git blob (not
checkout line endings), SHA-256 `0079c6ce4d544e8ecb2b57c6345270efac58d3c7832a5f3d58f3226618cec77e`.
The derived 2,986-byte ILP64 script has SHA-256
`d4149675a882b560f263522218972de9354d56cf60b72a381c1ec3aaac99848a`.
The deliberate differences are the reviewed ILP64 interface/suffix options,
Fortran integer width, DLL name and private retention wording; the original
historical compiler/version, map and other make flags remain unchanged.
The adapter never executes the derived script.

### Conditional execution on the trusted private builder

Only after separately authorizing the actual retained build, closing source
security and selecting/reviewing the toolchain/material and recipient route.
Do not run this as a hosted diagnostic. The following assumes PowerShell from
a clean hub checkout, independently verified Python 3.12.10 x64, Git, the
two exact clean upstream checkouts above and paths chosen on private local
disk. Supply their actual absolute paths; the output root must not exist.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$source = '<exact clean OpenBLAS checkout>'
$wrapper = '<exact clean openblas-libs checkout>'
$root = '<new private output directory>'
python release/TransTools/retained_ilp64.py prepare $source $wrapper $root
Get-FileHash -Algorithm SHA256 (Join-Path $root 'build-ilp64.sh')
```

Preparation must produce the digest above, retained `pristine`, `wrapper`,
`source`, both material manifests and `evidence/source-inputs.json`; source
directories are not to be deleted. A failure leaves an unapproved partial
root; do not build it. Inspect the returned hashes and material plan.
Full source bytes, Windows 3.12/toolchain paths and clean materialization have
not yet been verified on the builder.

For a separately authorized build, verify the exact historical Rtools
archive **before** extraction and the extracted root before any execution
using the existing LP64 `prepare.py archive` and `toolchain` commands and
[validated workflow steps](../.github/workflows/tt-openblas-lp64-preflight.yml).
The following reuses the actual reviewed tool invocation; assume the verified
extracted root has been assigned to `$rtools` and the private output paths
were prepared successfully:

```powershell
$env:MSYSTEM = 'UCRT64'
$env:CHERE_INVOKING = 'yes'
$env:TT_OPENBLAS_SOURCE = (Resolve-Path (Join-Path $root 'source')).Path
$env:TT_OPENBLAS_EVIDENCE = (Resolve-Path (Join-Path $root 'evidence')).Path
$env:TT_OPENBLAS_SCRIPT = (Resolve-Path (Join-Path $root 'build-ilp64.sh')).Path
$bash = Join-Path $rtools 'usr/bin/bash.exe'
& $bash --noprofile --norc -c 'exec /usr/bin/bash "$(cygpath -u "$TT_OPENBLAS_SCRIPT")"'
```

Expected outputs are the private source DLL `libscipy_openblas64_.dll`,
the retained actual build tree, raw map, build transcript, compiler/archive
identities and exact make command. Keep all actual generated/link materials
and capture linked-member/recipient access evidence before cleanup. This
script has no network, installation or artifact upload step.

Before any native loading, use the exact retained original wheel as data,
the existing pinned PE inspection tool lock (pefile 2024.8.26, privately
verified in the inspection venv), and a fresh baseline destination. Use the
actual observed `$wheel`, `$baseline`, `$candidate`, `$evidence` and
`$py` (absolute inspection Python) paths:

```powershell
& $py release/TransTools/retained_ilp64.py extract $wheel $baseline
& $py release/TransTools/retained_ilp64.py review $baseline $candidate $evidence
```

The two reports must pass the complete 10,064-name/ordinal/forwarder gate,
57 exact NumPy consumer requirements, no additional imported DLL basenames
or delay imports, and the original map conditions. Review actual import
symbol differences and runtime/source materials separately, not just PASS.
After independent review of both DLL hashes and dependency/load scope,
run the reference and candidate probes in separate new x64 processes, from
an unrelated empty CWD, without a foreign Python path. The probe accepts an
externally reviewed expected SHA-256, verifies the loaded module path and
ILP64 configuration, and checks column-major CBLAS GEMM and Fortran DGESV
with guarded 64-bit pivot/INFO writes. Both must produce the same known
answers. Normal NumPy, combined frozen and installed acceptance remain
separate. No candidate DLL, map, Windows execution or release clearance is
claimed by this preparation.

### Portable validation actually performed

150 existing/new release unittest cases passed; all seven unchanged LP64
helper tests passed. Reapplied both exact patches plus version change to
the four previously retained partial r174 source preimages and matched
all four expected postimage digests. The exact original wheel was extracted
passively and the expected DLL SHA-256 matched; `bash -n` accepted the
derived script. Tests cover exact script derivation, evidence pin, gitlink,
member manifest, altered ABI and guards distinguishing simulated 32-bit
writes. No pefile dependency was installed in this review environment; the
new PE-reader call, full source checkout, actual build/map, Windows probe,
native numerical behavior and final combined candidate are untested.
