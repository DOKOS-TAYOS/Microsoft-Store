# CPython 3.14.11 source notice reference corpus

Public upstream text references for the conventional Windows x64 CPython
3.14.11 preparation of Tensor Network Editor and TransTools. Each source in
[manifest.json](manifest.json) is bound to the exact upstream Git blob,
raw SHA-256 and length. Files are retained verbatim; CRLF conversion of a
checkout is not the raw file identity. The historical CP312 notice sets
remain unchanged.

This is a **reference corpus only**. It is not a notice bundle for a frozen
application, a complete SBOM, a legal or redistribution determination, or an
approved build input. Actual installer/runtime and frozen members must
establish component presence, versions, linked or static source scope,
attribution and applicable terms. Copy selected notices only after review;
do not include the entire corpus automatically. Preserve additional
file-specific notices and provider material when required.

- The CPython LICENSE here is the pinned upstream source text, not a byte
  assertion about the installed Windows LICENSE.txt.
- Tcl and Tk are separate texts from the 9.0.5.0 CPython source-deps tags.
  They match the corresponding retained 8.6.15.2 texts after CRLF-to-LF
  normalization (not as raw bytes). TT needs actual Tcl/Tk 9 runtime
  and data review; TNE's exclusions remain unchanged.
- The xz COPYING reference has file-specific conditions. Both zstd
  license references are retained for review; their presence here does
  not select the applicable licensing route or assert that zstd ships.
- The corpus does not settle the SBOM's two mpdecimal entries, CPython
  installer-origin comparison, SQLite, Microsoft CRT, actual native wheels,
  or other third-party rights.

See the [TNE maintained-runtime plan](../../../docs/TNE_PRIVATE_BUILD.md)
and [TT private runbook](../../../docs/TT_PRIVATE_WINDOWS_BUILD_RUNBOOK.md).
