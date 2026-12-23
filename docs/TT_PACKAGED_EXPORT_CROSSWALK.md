# r174 — historical packaged-provider static crosswalk

The exact r168 combined **text-only** artifact (SHA-256 `6b354a19c8f55aa88825aa4728d0cc1cd5e54805b8f9a1c249e41ffdffad5cf9`) records 2,507 files and 282 AMD64 PE images. r173 separated 3,573 distinct named import pairs whose DLL basename is present in that inventory. This is a static crosswalk, not proof of actual DLL discovery/resolution in an application process. It does not re-run the successful combined diagnostic.

The read-only [replay script](../preflight/TransToolsPackagedExports/review_packaged_exports.py) checks identities of the graph and inventory, each provider path/hash/size, exact input archive hashes, and the locked pefile wheel. It reads the known CPython embeddable 3.12.10 x64 and NumPy 2.5.5 wheel members plus three privately recovered CPython setup DLLs with identities equal to r168. All named exports checked have nonzero export-address slots, valid direct RVAs within PE sections or a recursively checked forwarder ending in an exact reference. It never loads or calls a native DLL. The locked parser's default 8,192-entry cap is increased to a finite 32,768 for ILP64; two exact zero-entrypoint warnings on the forwarding-only python3.dll are retained, not treated as missing exports or application compatibility evidence.

| Provider group | Required name pairs | Evidence disposition |
|---|---:|---|
| libcrypto-3 | 564 | Exact bytes, direct exports |
| libffi-8 | 15 | Exact bytes, direct exports |
| libssl-3 | 100 | Exact bytes, direct exports |
| python3 | 239 | Exact bytes, forwarders resolved statically to exact python312 |
| python312 | 636 | Exact bytes, direct exports |
| sqlite3 | 88 | Exact bytes, direct exports |
| NumPy ILP64 | 57 | Exact bytes, direct exports |
| SciPy LP64 | 1,644 | Existing r168 candidate ABI report only; matching digest and required name roster |
| MSVCP140, VCOMP140, VCRUNTIME140, VCRUNTIME140_1 | 144 (92 + 18 + 33 + 1) | Existing r168 selected redist evidence only; matching exact identities and target-name roster; duplicates are identical by inventory |
| Tcl, Tk, zlib | 86 (68 + 3 + 15) | Exact recovered setup DLL bytes, direct exports |
| **Total** | **3,573** | **1,785 newly checked on exact reference bytes; 1,788 prior archived evidence; zero uncrosswalked pairs** |

The [compact replay evidence](evidence/tt-r174-packaged-export-crosswalk.json) contains all required names, exact input/archive hashes, corresponding historical provider paths, forwarder destinations and full-detail digest. SHA-256 `fdfa5ecc1c8d9f4e3be8a71481cf176deecd56d9b1745c00814c81556c75a6a7`; regenerated twice and byte-identical. Full detailed local report SHA-256 `c2ec7328c38dc4db2ecf4e9151c465bb34ff770dd32b9b19e94d2313e56752d6`. Both reports are text, no redistributed DLLs. The compact document intentionally omits per-name RVA/ordinal detail but can be regenerated independently from the pinned input archives (not committed). The initial 86 pending pairs were subsequently closed as follows. The retained CPython 3.12.10 x64 setup archive SHA-256 `17e4ee587e0ecee4674040da8b248e151475ff65becae18fe0ec81f8312b5035` is CRC-verified. Passive extraction recovered the same 3,584,000-byte tcltk.msi from both Burn payload entries a12/a13 (manifest SHA-1 and MSI SHA-256 independently agree), then the MSI compound-file stream cab1.cab. The initial generic archive extraction could not process the multi-folder CAB metadata. The bounded follow-up independently verified 30 bootstrap and 110 target outer CFDATA block checksums and all 393 inner CFDATA checksums, and used a one-folder in-memory CAB wrapper retaining byte-identical compressed records and original member metadata apart from the normalized folder index. No checksum was waived, no original file was modified, no native target or installer executed. The three extracted x64 files match r168 SHA-256 and sizes exactly (Tcl 1,841,896 B; Tk 1,590,776 B; zlib 148,336 B). [Acquisition evidence](evidence/tt-r174-tcltk-exact-acquisition.json) records archive/member identities, offsets, compressed folder digest and exact DLL matches. The recovered bytes and extraction intermediates remain private; the replay consumes those exact bytes. This supplements rather than replaces the prior source/notice work.

Keep r173's direct System32, Common Controls activation, optional TBB and dynamic lookups as separate categories. An equal basename, correct hash and even complete static named export table do not prove the actual Windows loader picked that file, supported transitive dependencies, initialized its code, accepted a particular package manifest, or works on Windows 19041. Future checks must bind to the exact retained live candidate and selected minimum. No source/lock or production runtime changed, no app/MSIX built/installed, no package or source redistribution/rights decision made.

Local replay, requiring the exact private input archives and new output paths:

```sh
python -I preflight/TransToolsPackagedExports/review_packaged_exports.py \
  --r168 TT_R168_TEXT.zip --embed python-3.12.10-embed-amd64.zip \
  --numpy numpy-2.5.5-cp312-cp312-win_amd64.whl \
  --pefile pefile-2024.8.26-py3-none-any.whl \
  --setup python-3.12.10-win32-x64.zip --tcltk-references RECOVERED_EXACT_DLL_DIR \
  --report NEW_FULL.json \
  --compact-report NEW_COMPACT.json
```
