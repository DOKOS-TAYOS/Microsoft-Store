# CP314 additional native notice references

Public source texts, not a completed redistribution or linked-object review.

- **OpenBLAS ILP64 / scipy-openblas64 0.3.34.237.2 (Windows x64):**
  [MacPython license base](https://github.com/MacPython/openblas-libs/blob/596ed7c42625e6a85b03cd1112b019d2e4c4b350/LICENSE.txt)
  (Git blob b1dbb57acb876439b5b34e0a748403d57d6ef123),
  [Windows fragment](https://github.com/MacPython/openblas-libs/blob/596ed7c42625e6a85b03cd1112b019d2e4c4b350/tools/LICENSE_win32.txt)
  (blob 686114181ae99af3e14673455bf4c7b9f1c96008), and
  [publishing recipe](https://github.com/MacPython/openblas-libs/blob/596ed7c42625e6a85b03cd1112b019d2e4c4b350/.github/workflows/windows.yml#L132-L136).
  The public recipe concatenates the two CRLF checkout texts with a literal
  LF separator (LF, four hyphens, LF, LF). Result: 46,462 bytes, SHA-256
  7317b3a9eb806cc83a0cc6b1c7c2fbe6018eed556daa9996e6e3a727a2a5bfbe,
  equal to the exact historical wheel LICENSE pinned in the
  [existing ILP64 source review](../../../preflight/TensorNetworkEditorMSIX/OPENBLAS_SOURCE_REVIEW.md).
  Preserve the distinct NumPy notice as well; do not normalize the mixed
  line endings. This exact ILP64 notice does not cover the separate SciPy
  LP64 library or establish a historic linker map.
- **libdivsufsort-lite:** exact leading MIT notice comment (including
  terminal LF) from [divsufsort.h](https://github.com/python/cpython-source-deps/blob/zstd-1.6.0/lib/dictBuilder/divsufsort.h),
  blob 3ed2b287ab1dde2682d3db0f17898eeb6fc3c543; corresponding
  [divsufsort.c](https://github.com/python/cpython-source-deps/blob/zstd-1.6.0/lib/dictBuilder/divsufsort.c)
  names the same copyright and license. 1,188 bytes, SHA-256
  578c8473e2e87f518685f8a1ef647a92e3933f0daf15a4aa7e9476aecfb1b662.
- **xxHash:** exact leading attribution/dual-license comment (including
  terminal LF) from [xxhash.c](https://github.com/python/cpython-source-deps/blob/zstd-1.6.0/lib/common/xxhash.c),
  blob 052cd522824b1eb0fa04d5d87e3c27fdc8e069a3, 398 bytes,
  SHA-256 568b93918150d15c819edf317bc248a949723dcf1f7d1c7e1c38635d8813a135.
  Retain the accompanying existing Zstandard BSD text; BSD is the proposed
  selected alternative for both Zstandard and its included xxHash code.
  Do not characterize GPLv2 as a mandatory simultaneous license.

The pinned [CPython Windows zstd project](https://github.com/python/cpython/blob/v3.14.11/PCbuild/_zstd.vcxproj)
explicitly compiles both native sources, which distinguishes them from
build-only tools. The [zstd README](https://github.com/python/cpython-source-deps/blob/zstd-1.6.0/README.md)
describes the two licensing alternatives. The [CPython liblzma project](https://github.com/python/cpython/blob/v3.14.11/PCbuild/liblzma.vcxproj)
lists liblzma and two tuklib common files rather than XZ executables or
getopt; [upstream COPYING](https://github.com/python/cpython-source-deps/blob/xz-5.2.5/COPYING)
describes its file-specific scope. The CPython [decimal project](https://github.com/python/cpython/blob/v3.14.11/PCbuild/_decimal.vcxproj)
and [versioned build props](https://github.com/python/cpython/blob/v3.14.11/PCbuild/python.props)
identify the mpdecimal 4.0.0 build reference. Retain the existing core
license corpus and installed license evidence separately.

[WebView2 SDK 1.0.3856.49 license](https://www.nuget.org/packages/Microsoft.Web.WebView2/1.0.3856.49/License)
is a permissive three-condition distribution license: retain copyright,
conditions and disclaimer; do not imply endorsement. Distinguish the SDK
from the separately serviced Evergreen runtime and Visual C++ REDIST.
Use the exact original license file from the pinned SDK package, not a
rendered web-page copy. The existing packer's SDK text hash remains unchanged.

## Private TNE assembly

The additive [assembly helper](../../../preflight/CP314Runtime/assemble_tne.py)
uses the existing exact native prediction and wheel/source notice collector.
It materializes a new candidate only with explicit confirmation, exact SDK
notice and independently reviewed installed Python license digest, and the
verified native-only payload:

```powershell
python preflight/CP314Runtime/assemble_tne.py --hub HUB --raw-zip RAW --sdk-notice SDK_LICENSE --base-license BASE_LICENSE --base-license-sha256 REVIEWED_SHA --native-payload NATIVE_PAYLOAD --output NEW_PRIVATE_DIR --confirm-private-assembly
```

Without stage arguments it predicts the notice-inclusive inventory, reports
whether the SDK and installed-license files were supplied, and writes nothing.
The new directory contains payload, final-inventory.json and assembly-result.json;
the latter two are not part of the application payload. Independently review
the entire inventory and remaining distribution/servicing obligations before
using the existing packer. No rights determination, freeze, package,
signing, installation or publishing authorization is implied. Preserve the
private source and previous derivations. The helper is independent of the
already-running step-27 checkout.
