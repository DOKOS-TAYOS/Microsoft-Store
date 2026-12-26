# CP314 Windows native notice reference closure and build boundary

2026-12-26. RL/DL only; no package construction, new runtime selection or
redistribution approval. The earlier reference has been narrowed using
official CPython v3.14.11 source/build declarations and the existing
hash-verified dependency source archives. These are source/reference
findings; actual candidate inclusion/provider remains separate.

## Exact Windows Python license notice recovered

[CPython PCbuild/regen.targets](https://github.com/python/cpython/blob/v3.14.11/PCbuild/regen.targets)
lists the source license, PC/crtlicense.txt, bzip2, libffi, zstd, OpenSSL and
Tcl/Tk licenses as inputs to the Windows LICENSE.txt generator.
The [official source archive](https://github.com/python/cpython/archive/refs/tags/v3.14.11.tar.gz)
was read without executing a build. Twelve relevant source blobs matched the
Git tree, with explicit CRLF-to-LF normalization only for archive members
whose original Git blob uses LF. See [verified blob roster](cp314-license-reference/cpython-source-blobs.json).

The eight notice inputs were read from these verified references. Reproduced
the installed license bytes by preserving the actual mixed line endings in
the inputs and the CRLF separator/trailing separator. The resulting
[LICENSE.txt](cp314-license-reference/LICENSE.txt) is **35,407 bytes**,
SHA-256 `935cf13e19f8c31b497d20b05d73623431a226b230c3599bc30fa3348979bc68`,
exactly the hash reported by the owner from CPython 3.14.11 x64 Windows.
No need for another inspection of that reference. A future selected build
host must still supply matching actual LICENSE.txt bytes (if its runtime
changes, rederive the reference). Do not use a source-only LICENSE or the
old 3.12 aggregate instead.

[Assembly plan](cp314-license-reference/assembly.json) pins each raw member
length, digest and line-ending form. The package-free
`assemble_cp314_license_reference.py` reproduces the notice from the
official CPython source and the already verified runtime reference corpus.
If a Git checkout converts line endings, use the exact raw blob or
reproduce and verify the digest:
```text
python assemble_cp314_license_reference.py --cpython SOURCE_CHECKOUT --notice RESTORED_NOTICE_REFERENCE --output NEW_LICENSE_TXT
```

The Python Windows binary notice also covers Microsoft Distributable Code
and requires compliance with the applicable Microsoft distribution terms.
It does not itself settle redistribution entitlement for separately
wheel-vendored CRT files. Keep the project's own MIT grant separate from
the package's third-party terms, and verify any relevant end-user terms
and distributor protection requirement rather than assuming Store
certification or the MIT source license satisfies it.

## Narrowed conditional native notice selection

| Component | New exact reference evidence | Candidate treatment |
| --- | --- | --- |
| mpdecimal | [PCbuild/python.props](https://github.com/python/cpython/blob/v3.14.11/PCbuild/python.props) defaults to mpdecimal 4.0.0; [_decimal.vcxproj](https://github.com/python/cpython/blob/v3.14.11/PCbuild/_decimal.vcxproj) compiles its libmpdec sources. | Prefer the existing 4.0.0 COPYRIGHT.txt reference for that implementation; confirm actual _decimal/native collection and version before final use. The SBOM's 2.5.1 entry does not establish that it is the Windows extension's selected provider. |
| XZ/liblzma | [liblzma.vcxproj](https://github.com/python/cpython/blob/v3.14.11/PCbuild/liblzma.vcxproj) names 73 compiled source files; all matched the exact xz-5.2.5 archive (71 liblzma, 2 common; 71 public-domain header markers, 2 generated lookup tables, no GPL/LGPL marker in first 40 lines). [Member hashes](cp314-license-reference/xz-compile-reference.json). | XZ 5.2.5 COPYING describes liblzma as public domain; GPL shell tools and LGPL getopt code are not selected by this compile list. Preserve the matching XZ COPYING notice and review actual linked/provider and toolchain code, not a blanket claim that XZ utilities or every license are distributed. Keep the earlier security reachability gate. |
| LibTomMath | The exact Tcl 9.0.5.0 source archive's libtommath/CMakeLists.txt identifies version 1.3.0; Tcl target declares the LibTomMath DLL. | Use the previously restored matching libtommath/LICENSE as a conditional reference. Source version does not prove actual DLL version. |
| bzip2, libffi, zstd, OpenSSL, Tcl/Tk | The exact aggregate includes their corresponding reference notice inputs; the earlier separate component notices remain available. | Preserve the actual aggregate and any additionally required component/extension notice, not the historic CP312 archive. |
| Expat, zlib-ng, HACL* and Tcl extensions | Existing version-specific reference files and CPython source provenance; they are not exhausted by the aggregate's input list. | Preserve/review exact matching notices when collected. Final closure requires actual frozen modules and native providers. |
| OpenBLAS/CRT alias | Exact wheel hash crosswalk already documented in [wheel license review](WHEEL_LICENSE_REVIEW.md). | Do not repeat the same upstream provenance investigation or substitute unverified binaries. Resolve original runtime linked-material/rights questions or a separately approved supported alternative; source delivery route if applicable. |

The reference is not a new final runtime notice bundle. No assertion about
rebuilt bytes, final provider or license sufficiency is made.

## Package workflow safeguard and scope boundary

The historical Store candidate workflow configured pull_request triggers
on apps, scripts and runtime license paths and installed dependencies without
the exact future CP314 diagnostic inputs. This would conflict with the goal
of avoiding unnecessary construction if the prepared recipe were later
integrated.

In the draft Store PR, the RL/DL candidate workflow is now manual-only:
one selected app, main branch and an explicit authorization checkbox
(default false). Existing source validation and scheduled security monitor
remain independent. The lightweight workflow CI policy tests this exception
only for the RL/DL Store candidate; all other managed workflow routing
remains unchanged. The historic Python 3.12 recipe and package version
guards remain **unchanged** until the reviewed CP314 recipe/inputs are
selected and approved. Do not dispatch it now. Separate license-fingerprint
delivery gate is retained and is not construction authorization.

Stop condition for package-free audit: don't regenerate the payload or
try to prove inclusion of every reference component before a candidate
exists. First decide the actual source/version, reviewed exact input set,
native distribution basis, and a private single-construction procedure.
Then collect actual frozen evidence and review only the components that
are distributed. Continue the maintenance monitor without any construction.
