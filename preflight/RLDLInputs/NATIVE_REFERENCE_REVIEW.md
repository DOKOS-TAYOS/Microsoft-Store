# Native reference review — 2026-12-26

This is a pre-candidate review of the conventional CPython 3.14.11 Windows x64
reference, **not VEX for either published app or approval of a new freeze**.
The NVD search returned 25 CPE-version matches. The actual component identified
by an advisory, compile options, input/API surface, and eventual shipped bytes
matter; preserve the historical match report and do not auto-dismiss alerts.

Normalized API-version CPE checks against the NVD API on 2026-12-26 returned the same 14 SQLite matches for 3.50.4 as the installer 3.50.4.0, and zero Tcl/Tk matches for 9.0.5, matching the installer 9.0.5.0 result. Zero is not completeness or clearance.

## Classification of the 25 original matches

| Original matching component | CVE(s) | Reference-level finding | Final gate |
| --- | --- | --- | --- |
| CPython | [CVE-2009-2940](https://nvd.nist.gov/vuln/detail/CVE-2009-2940), [CVE-2020-29396](https://nvd.nist.gov/vuln/detail/CVE-2020-29396), [CVE-2021-32052](https://nvd.nist.gov/vuln/detail/CVE-2021-32052) | Other products: PyGreSQL, Odoo, Django respectively. None is a named dependency in the desktop reference locks. | Confirm no such product in the actual graph; do not treat these as CPython core CVEs. |
| CPython / Expat | [CVE-2009-3720](https://nvd.nist.gov/vuln/detail/CVE-2009-3720) | Historical Expat defect fixed in 2.1.0 per [upstream Changes](https://github.com/libexpat/libexpat/blob/R_2_11_0/expat/Changes); operator observed 2.11.0. | Reference version outside old affected version; confirm no separate old provider in payload. |
| OpenSSL | [CVE-2009-1390](https://euvd.enisa.europa.eu/vulnerability/EUVD-2009-1388), [CVE-2009-3765](https://nvd.nist.gov/vuln/detail/CVE-2009-3765), [CVE-2009-3766](https://nvd.nist.gov/vuln/detail/CVE-2009-3766), [CVE-2009-3767](https://nvd.nist.gov/vuln/detail/CVE-2009-3767), [CVE-2019-0190](https://www.cve.org/CVERecord?id=CVE-2019-0190) | Host application defects: Mutt (first three), OpenLDAP and Apache HTTP Server mod_ssl. Not defects established in OpenSSL 3.5.10 alone. | Confirm absent affected host software in the exact product; preserve OpenSSL monitoring. |
| SQLite | [CVE-2022-31631](https://nvd.nist.gov/vuln/detail/CVE-2022-31631) | PHP PDO quoting defect, not CPython sqlite3. | Verify no PHP PDO component. |
| SQLite | [CVE-2025-70873](https://nvd.nist.gov/vuln/detail/CVE-2025-70873) | Optional ZIP SQL extension; upstream fix 3.52.0. The CPython project builds the amalgamation, without an explicit zipfile extension source. | Verify actual compiled providers/extensions, not inferred solely from version. |
| SQLite | [CVE-2026-11822](https://nvd.nist.gov/vuln/detail/CVE-2026-11822), [CVE-2026-11824](https://nvd.nist.gov/vuln/detail/CVE-2026-11824) | Same FTS5 issue, fixed in 3.53.2; requires unsafe SQL path and disabled defensive configuration. | Actual inclusion, compile options, API/input restrictions and feature use. |
| SQLite | [CVE-2026-119371](https://nvd.nist.gov/vuln/detail/CVE-2026-119371), [CVE-2026-119372](https://nvd.nist.gov/vuln/detail/CVE-2026-119372), [CVE-2026-119373](https://nvd.nist.gov/vuln/detail/CVE-2026-119373), [CVE-2026-119374](https://nvd.nist.gov/vuln/detail/CVE-2026-119374), [CVE-2026-119375](https://nvd.nist.gov/vuln/detail/CVE-2026-119375), [CVE-2026-119376](https://nvd.nist.gov/vuln/detail/CVE-2026-119376), [CVE-2026-119377](https://nvd.nist.gov/vuln/detail/CVE-2026-119377), [CVE-2026-119378](https://nvd.nist.gov/vuln/detail/CVE-2026-119378), [CVE-2026-119379](https://nvd.nist.gov/vuln/detail/CVE-2026-119379), [CVE-2026-119591](https://nvd.nist.gov/vuln/detail/CVE-2026-119591) | Upstream fixes in 3.54.0. SQL expression/CTE/view stack limits, full-text-search features, database/WAL handling, authorizer, R-Tree and optional session extension. | Treat below-fix 3.50.4 as requiring review where shipped. No unsupported assertion of exploitability or non-applicability. |
| XZ | [CVE-2020-22916](https://security-tracker.debian.org/tracker/CVE-2020-22916) | Disputed decompression expansion report; resource bounds remain meaningful for user files regardless of CVE. | Check supported compression/input-size limits without declaring a fabricated fixed version. |
| XZ | [CVE-2026-34743](https://tukaani.org/xz/index-append-overflow.html) | Upstream defect before 5.8.3 (backports exist). CPython's public lzma wrapper uses stream/raw/alone APIs, not both implicated index calls. The normal XZ decoder uses index hashing; the encoder creates its own index. Strong source-level evidence against ordinary Python lzma reachability, not proof for every other native consumer. | Confirm exact _lzma and all native providers, exports/uses, relevant source and payload. Do not claim that reference 5.2.5 was patched without evidence. |

The SQLite fixed version information is from the [upstream SQLite CVE
table](https://sqlite.org/cves.html). The source of the official Windows
runtime is [CPython v3.14.11 PCbuild/get_externals.bat](https://github.com/python/cpython/blob/v3.14.11/PCbuild/get_externals.bat).
The [SQLite Visual Studio project](https://github.com/python/cpython/blob/v3.14.11/PCbuild/sqlite3.vcxproj)
explicitly enables FTS4, FTS5, R-Tree and math functions. Session and
FTS3_PARENTHESIS are not explicitly enabled there; verify actual compile
options if SQLite is present/needed. The [XZ static library project](https://github.com/python/cpython/blob/v3.14.11/PCbuild/liblzma.vcxproj)
and [_lzma link project](https://github.com/python/cpython/blob/v3.14.11/PCbuild/_lzma.vcxproj)
support the operator's observation of no independent liblzma DLL.
Source call review: [CPython wrapper](https://github.com/python/cpython/blob/v3.14.11/Modules/_lzmamodule.c),
[XZ stream decoder](https://github.com/python/cpython-source-deps/blob/xz-5.2.5/src/liblzma/common/stream_decoder.c),
[auto decoder](https://github.com/python/cpython-source-deps/blob/xz-5.2.5/src/liblzma/common/auto_decoder.c),
[stream encoder](https://github.com/python/cpython-source-deps/blob/xz-5.2.5/src/liblzma/common/stream_encoder.c).

## Recommended path to the candidate (not executed)

1. Preserve the actual CP314.11 runtime evidence. Keep both Tcl/Tk DLL embedded
   ZIPs intact; no manual DLL patching or stripping.
2. Review exact module/native graph when the approved input set is available.
   If SQLite is collected solely through optional imports and neither desktop app
   needs it, propose exclusion of sqlite3/_sqlite3 AND sqlite3.dll, and test the
   supported desktop workflows before accepting that change. Never blindly
   remove a DLL still imported or alter the upstream web application. If a
   required SQLite provider remains, verify fixed compatible runtime or record
   evidence-backed applicability before a release. Include separate Tcl SQLite
   providers if actually present; installer SQLite does not prove their version.
3. For _lzma, preserve valid compression functionality if required; source
   review indicates a distinct index hashing path for normal decoding. Confirm
   exact actual providers and do not replace CPython DLLs piecemeal. Treat
   untrusted file resource budgets as a separate application concern.
4. [Pillow canonical advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
   still lists no fixed version and [PyPI](https://pypi.org/project/pillow/)
   lists 13.0.0 as latest reviewed. Keep CI finding visible; prepare for an
   official compatible corrected wheel, not an unofficial reconstructed wheel.
5. For CRT/VCLibs: [Microsoft desktop MSIX guidance](https://learn.microsoft.com/en-us/windows/msix/desktop/desktop-to-uwp-prepare)
   describes a framework dependency supplied by Store; prefer evaluating the
   real retail x64 VCLibs Desktop framework and its actual manifest/version.
   [Microsoft redistributable terms guidance](https://learn.microsoft.com/en-us/cpp/windows/redistributing-visual-cpp-files)
   places restrictions on distribution. A generic app-local CRT or CPython
   license is not evidence that each Microsoft binary may be redistributed.
   Hash-aliased NumPy/pandas DLLs and export/loader compatibility must be
   assessed separately; no automatic removal/renaming or old example minversion
   reuse. Retain the current conditional rights gate.
6. Source-level reference notice staging is deliberately not release approval.
   Actual final native inventory and translated obligations remain mandatory.

No automated suppression, production input edit, freeze, package or release.
