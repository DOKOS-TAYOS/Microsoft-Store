# r175 — historical app/freezer archive-name attribution

Preparation only. This crosswalk complements the [component review decision matrix](TT_COMPONENT_REVIEW_DECISION_MATRIX.md) and [r174 packaged native-export review](TT_PACKAGED_EXPORT_CROSSWALK.md). The historical r168 artifact is text-only; it records an archive viewer listing, inventory hashes and PE import graphs, not actual member bytes. Neither a matching name nor import pairs are a proof of frozen code bytes, actual loaded behavior, or redistribution rights.

## Bootloader and outer archive

The exact r168 [combined workflow](https://github.com/DOKOS-TAYOS/Microsoft-Store/blob/4e811c6b672bc8890623a7fa6b24d992ee385b58/.github/workflows/tt-combined-native-preflight.yml#L187-L202) (Git blob `be5ac50cfbaa0fc3a5eb2ff73e5e7ded8080611e`) uses PyInstaller 6.22.3, `--onedir --noupx`, `--windowed` for the real app and `--console` for the separate probe. Exact locked PyInstaller wheel bytes and CRCs were independently verified. Passive inspection with locked pefile checks all four AMD64 bootloader alternatives:

| Bootloader reference | Distinct normal/delay import pairs | App missing / extra* | Probe missing / extra* |
|---|---:|---:|---:|
| run.exe | 132 | 20 / 2 | 0 / 0 |
| run_d.exe | 134 | 20 / 4 | 0 / 2 |
| runw.exe | 150 | 0 / 0 | 2 / 20 |
| runw_d.exe | 152 | 0 / 2 | 2 / 22 |

*Missing from/extra in the reference relative to the historical executable. Both intended non-debug variants uniquely match their respective exact historical import-pair sets. This corroborates the recipe's reference selection; it does not identify the byte-exact bootloader resident in the transformed executable or its resources/manifest. `runw.exe` 306,688 B, SHA-256 `2291f269c3a3804fde1079462239e09a8b32fffbeeaa8f628a531faf5be77d41`, differs from the much larger generated `TransTools.exe`; no equality of those bytes is claimed.

All 15 outer CArchive code-entry names have a specific reference route: CPython `struct` (exact embed `struct.pyc` reference), five PyInstaller loader/bootstrap modules, six core PyInstaller runtime hooks (inspect, pkgutil, multiprocessing, mplconfig, setuptools, tkinter), one separately sourced hooks-contrib runtime hook (cryptography OpenSSL), the Store PortAudio runtime hook, and the app's `src/store_main.py`. The six core and one contributed runtime hooks are separate from build-time hook/code dependencies. The exact wheel members, sizes and SHA-256 are in the [crosswalk](evidence/tt-r175-freezer-archive-crosswalk.json); the PyInstaller and hooks-contrib COPYING/LICENSE corpus references are independently rehashed. No code object, DllMain or exported target function was invoked.

## PYZ module names and references

Every one of 3,042 distinct r168 PYZ names has a **candidate attribution**, without relying on filename similarity for native DLLs or assuming byte-equivalent frozen module content:

| Scope | PYZ named entries | Reference granularity |
|---|---:|---|
| 43 pinned runtime distributions | 2,554 | All 43 exact wheels: 2,550 matching source member names and four directory-only namespace candidates; none metadata-only |
| PyInstaller runtime helpers | 3 | Exact wheel source paths and member hashes |
| setuptools / _distutils_hack | 134 | 129 exact wheel source paths + hashes, five directory-only namespace candidates |
| Upstream app / Store preflight | 62 | 61 original tree source paths/size/Git blob IDs; one byte-verified Store source |
| CPython stdlib | 280 | Corresponding .pyc member names within exact retained embed `python312.zip` |
| CPython tkinter | 9 | Matching source file metadata at pinned CPython 3.12.10 commit (not present in embeddable ZIP) |

The runtime crosswalk disambiguates alternate package roots including PIL, sklearn, dotenv, dateutil, fontTools, mpl_toolkits, sounddevice/soundfile auxiliary modules. It uses the original r142 43-wheel lock/notice audit plus exact r167 notice reference rows and verifies the raw member bytes against the references when the wheel is retained. The candidate exact wheel-member name matches are not claims of archive source-member hashes: every matching wheel is hash/CRC verified; the PYZ only records names. Where the source directory lacks a particular `__init__.py`, the result is a directory/namespace lead rather than an invented source file. The final 20 pure-runtime wheels (5,080,444 bytes aggregate) were separately acquired within a 20 MB cap from the exact published wheel identities, checked by lock SHA-256 and ZIP CRC. All 43 runtime wheels and all 2,554 named modules therefore have an exact reference archive route; there is no remaining metadata-only runtime group. This was bounded read-only acquisition, no installation. No corresponding-source or notice applicability decision follows from these memberships.

The app tree metadata at exact app commit `bf741382ab2c4202d33339acede164f1371d7e9f`, tree `3d07e532fb1b644efd50df9c8ee9725e61236b06`, was independently reconstructed from all 160 reported Git tree entries (all 18 tree hashes match). The 61 app PYZ member-name candidates plus outer `store_main` map to explicit original `src/…` blob paths, sizes and SHA-1 Git identities; their source bytes were not reacquired. Both Store hook/runtime source blobs were separately byte-verified against the r168 Store head. The app MIT LICENSE, NOTICE and THIRD_PARTY_LICENSES corpus rows are distinct references. The nine tkinter source routes are pinned to CPython commit `0cc81280367df838c4b199f8f0378837165071c2` and recorded as Git path/blob metadata rather than compiled code matches.

## setuptools material boundaries

The exact setuptools 84.2.1 wheel has 129 uniquely named source member candidates corresponding to PYZ names and five directory-only namespace names. The dedicated `setuptools.config` and `setuptools.config._validate_pyproject` module families have both corresponding wheel NOTICE references; legal treatment remains open. The observed explicit vendor namespaces map to eight separate metadata/notice groups:

- backports.tarfile 1.2.0;
- jaraco.context 6.1.0, jaraco.functools 4.4.0, jaraco.text 4.0.0;
- more_itertools 10.8.0, packaging 26.3, tomli 2.4.0, wheel 0.46.3.

They are distinct attribution rows even when notice text hashes coincide. Standalone runtime/tool **packaging 26.4** and setuptools-vendored **packaging 26.3** are separate visible module families; do not merge them by project name or common license text. Four additional setuptools vendor reference groups (autocommand, importlib_metadata, platformdirs, zipp) have no matching explicitly vendored PYZ namespace. Do **not** infer their complete exclusion from the actual application archive from that negative observation. Likewise altgraph, pefile and win32ctypes roots are not listed by name; tool lock presence alone doesn't prove redistribution and negative PYZ name evidence doesn't prove absence from other generated material.

One standalone setuptools file is an exact **byte-level inventory match**, not merely a name lead: `_internal/setuptools/_vendor/jaraco/text/Lorem ipsum.txt` = wheel member `setuptools/_vendor/jaraco/text/Lorem ipsum.txt`, 1,335 bytes and SHA-256 `37fedcffbf73c4eb9f058f47677cb33203a436ff9390e4d38a8e01c9dad28e0b`. This is separately attributed to the jaraco.text review group.

`_internal/base_library.zip` is observed only at whole-file inventory identity: 1,333,717 bytes, SHA-256 `31a66eaa1fdd985521e36a6aa3903fee3d572ad77e708358d2e13317e7d51204`. The historical binary ZIP content is unavailable; the exact **CPython embed** `python312.zip` used for stdlib name comparison is a different file, not substituted as a witness to the base-library member list. The actual generated archive contents, runtime modules and byte identities must be captured on the future retained candidate.

## Replay and limits

The read-only [review script](../preflight/TransToolsPackagedExports/review_archive_crosswalk.py) accepts the exact r168 and r142 text artifacts, r167 reference corpus index/archive, CPython embed archive, retained wheel directories/standalone packaging wheel, historical workflow bytes, upstream tree metadata, Store source blobs and CPython tkinter directory metadata. It pins the old archive identities, verifies ZIP CRCs and exact wheel locks, reconstructs the upstream Git trees, verifies Store source/workflow raw Git blob bytes, and outputs a new JSON only. Refer to the JSON `inputs_sha256` for the exact local metadata byte hashes; original source/tree lead URLs are the pinned Git revisions above. The full compact result was replayed twice without binary execution and matches byte-for-byte (SHA-256 `0c5f3f456d427757e75d46078c6116caad696a35b21b5f7e3941954ae08c955a`); no wheel, raw source text, executable or archive is committed.

No changes to actual app source, locks, packaging recipe, frozen payload or product decisions. No native build, execution, installation, minimum-Windows or Store validation. Final actual archive extraction, generated/composed material attribution, individual source/notice and licensing applicability and selected servicing route remain necessary.
