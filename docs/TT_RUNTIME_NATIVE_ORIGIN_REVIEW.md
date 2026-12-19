# TransTools Windows native provenance review (r148)

Scope: passive byte comparison of the actual r147 diagnostic payload. This is not a production candidate, a source-completeness or redistribution determination, a signature/servicing validation, or installed acceptance. Do not copy the existing TNE conclusions to these distinct files.

## Exact inputs and method

- Microsoft-Store [PR #77](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/77) integrated as `0f859c7e40c89ac3714e4caf3f5c7f55db930efd`, exact tested head `1eab8cb9769f7038a8f170ce2558b70a564fd24b`, tree `410a0e92be15c86489065ee528b6105f0be6ec8c`, [Windows CI 50420719103](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/50420719103), job 155570070052. Six synthetic tests, source diagnostic, both ephemeral frozen builds and diagnostic probe passed. Artifact 17281542121, 245,954 bytes, SHA-256 `8562f4201cb9e004242bacdffedcb9974c6f127c6ad8fd35607287378d5983cd`. Independently downloaded and checked all ten text entries; no binaries. Real entry: 2,554 regular files, 349,485,638 bytes, 329 PE, all x64.
- R142 [wheel audit](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/50354325465), artifact 17251173662, SHA-256 `61672ed9b889ec5d8fab2c8e655a9f1ed5fd1f3f3096492f6211970a5516172f`, reused without re-resolving/installing. Comparing (SHA-256, byte length) of each r147 PE against the 43 exact runtime wheel native inventories yields 252 matches (250 distinct byte identities) and 77 unmatched. Five removed PortAudio PE variants account for the difference from r144. Exact runtime and separate freezer locks unchanged.
- The [actions/python-versions manifest](https://github.com/actions/python-versions/blob/main/versions-manifest.json) lists the [3.12.10 x64 Windows release ZIP](https://github.com/actions/python-versions/releases/tag/3.12.10-14343898437), target `5ebefacc0b2900670e434765b8e0cdf41053cee7`, asset ID 244701309, 26,672,655 bytes, locally computed SHA-256 `17e4ee587e0ecee4674040da8b248e151475ff65becae18fe0ec81f8312b5035`. It contains `setup.ps1` and `python-3.12.10-amd64.exe` (26,964,224 bytes, SHA-256 `67b5635e80ea51072b87941312d00ec8927c4db9ba18938f7ad2d27b328b95fb`), not installed DLLs. No installer executed or extracted here.
- Independently downloaded [official CPython 3.12.10 embeddable x64 ZIP](https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip), locally computed SHA-256 `4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3`. Compared all members with lengths matching the remaining PE entries, using SHA-256, without running any code. 27 match exactly. The reference `LICENSE.txt` (36,874 bytes, SHA-256 `e502c6b880ff58d614901495a9009c136539cd0b1e2a2abb8fc00b934c203419`) retained alongside exact comparison records. These are byte-reference observations; signatures and complete license/third-party coverage have not been independently established.

## 27 exact official CPython-distribution reference matches

| Frozen path | Reference member | SHA-256 |
| --- | --- | --- |
| `_internal/_asyncio.pyd` | `_asyncio.pyd` | `c77de90cad749087a0c5dc5e19d78d24f6ef44e7e5ac19b8420cfc0cea62395d` |
| `_internal/_bz2.pyd` | `_bz2.pyd` | `65f610646d10d5babea080e060d244b546ec52c54012e5e937dc72dcc2e2e7bc` |
| `_internal/_ctypes.pyd` | `_ctypes.pyd` | `0e56107a891100535f2da79d85a5ae65ff1227b4765bd108f8593ac1a1110d81` |
| `_internal/_decimal.pyd` | `_decimal.pyd` | `aeacfead2befcc0768063a037bb64bd32109ae09cb144e5f571b04dd7965db9d` |
| `_internal/_elementtree.pyd` | `_elementtree.pyd` | `5009a9a53c03ef8387443b5cf6ce08e5c3a79727466a0b931c5bbca915bf89ca` |
| `_internal/_hashlib.pyd` | `_hashlib.pyd` | `03d233dbace599168eaffec823de6ed7beec8c2a4ebfe9b8a3d8e042a59af3ba` |
| `_internal/_lzma.pyd` | `_lzma.pyd` | `e3deecc1f59a3b811c608861decd84de1e8df8bafd5e2b39188861318c5a38cf` |
| `_internal/_multiprocessing.pyd` | `_multiprocessing.pyd` | `2c636df7059cb0dd7e978dd735c7c5c8ddb09cf94754cf9e232296b96c5c545a` |
| `_internal/_overlapped.pyd` | `_overlapped.pyd` | `662126ff80c3a1b4cedf74074029c12ae4743e6d3b37376e39ac70aacb7d4d3c` |
| `_internal/_queue.pyd` | `_queue.pyd` | `48e76e0ad63f6932b4a77b5819f41c1e7595636ca8d9e824f0943a14b8bb5035` |
| `_internal/_socket.pyd` | `_socket.pyd` | `3efa4636cf9e350856f6927d67a4c2564bf9bd2758a00bbf17d3aece5b60016d` |
| `_internal/_sqlite3.pyd` | `_sqlite3.pyd` | `64b51df2805c58b023a875e8ae3be7ac7f61ef664f32ca6c90f6315da47ef0bc` |
| `_internal/_ssl.pyd` | `_ssl.pyd` | `0bc527d2dbc50009f43b2ed5d5982c4f63f4b647647ffa9eda612dcda80f6040` |
| `_internal/_uuid.pyd` | `_uuid.pyd` | `acce4f281d7ffb2dec0997527faf25b1df62ad7bd3032c568ddcf65c90edc867` |
| `_internal/_wmi.pyd` | `_wmi.pyd` | `a980f1e7a29842bd946863fc2693fbeb555a9dc0f9e1630dfed9a2fcdef3ece2` |
| `_internal/_zoneinfo.pyd` | `_zoneinfo.pyd` | `76f1439cda82ab6976df6ba505c4079444703f6d44d8b0259ce59c0ff4279fb4` |
| `_internal/libcrypto-3.dll` | `libcrypto-3.dll` | `ccfffddcd3defb8d899026298af9af43bc186130f8483d77e97c93233d5f27d7` |
| `_internal/libffi-8.dll` | `libffi-8.dll` | `eff52743773eb550fcc6ce3efc37c85724502233b6b002a35496d828bd7b280a` |
| `_internal/libssl-3.dll` | `libssl-3.dll` | `007142039f04d04e0ed607bda53de095e5bc6a8a10d26ecedde94ea7d2d7eefe` |
| `_internal/pyexpat.pyd` | `pyexpat.pyd` | `d615e193d1affcdbfe504e90d3621cbdcff94bf72b79d899126534507fd6d27a` |
| `_internal/python3.dll` | `python3.dll` | `fb975a606e7fbf74f64260e3f60c3490b4f74a183c0926fd6ed1ac4c52ac7b1c` |
| `_internal/python312.dll` | `python312.dll` | `9a0e3435aaa680d868150f87ab3e388ad2eebc22f87e036155c7b4eda8cd2120` |
| `_internal/select.pyd` | `select.pyd` | `d4d7181b11db0bd22a6cd5cda6f8583d1f5c77615fd0a6ca33350619d6e0438a` |
| `_internal/sqlite3.dll` | `sqlite3.dll` | `8daa45684bf6688fca28d956b2e8942f2fa98f656675ce68e6d61dd869848a7a` |
| `_internal/unicodedata.pyd` | `unicodedata.pyd` | `208ee1cd3cbad0828433ca7246b05be2b1ff5569983d27d296c0b38888585488` |
| `_internal/VCRUNTIME140.dll` | `vcruntime140.dll` | `052ad6a20d375957e82aa6a3c441ea548d89be0981516ca7eb306e063d5027f4` |
| `_internal/VCRUNTIME140_1.dll` | `vcruntime140_1.dll` | `6a99bc0128e0c7d6cbbf615fcc26909565e17d4ca3451b97f8987f9c6acbc6c8` |

The two VCRUNTIME files match Python's packaged Microsoft runtime copies; this does not establish a separate developer's redistribution rights or current eligible REDIST/serviced origin. The OpenSSL, libffi and SQLite bytes also match the reference, not a complete source, modification or notice review.

## 50 still unmatched against these references

- 43 `api-ms-win-*.dll` API-set files (Microsoft core/UCRT names). Do not assume copies of operating-system DLLs are redistributable or that all should be bundled. Determine exact source, eligible redist reference and actual runtime necessity for the app's supported Windows targets.
- `_tkinter.pyd`, `tcl86t.dll`, `tk86t.dll`, `zlib1.dll`: not in the embeddable reference. Obtain exact installed CPython 3.12.10 x64 reference paths and hashes and retain applicable Tcl/Tk/zlib notices, source provenance and servicing assessment.
- `ucrtbase.dll`, `VCOMP140.DLL`: compare actual bytes to applicable installed SDK/Visual Studio eligible redistribution reference, not just system copies or names.
- `TransTools.exe`: generated by the exact locked freezer, not a runtime-wheel member. Preserve future private candidate's actual executable and build/bootloader provenance and notices; do not claim independent byte reproducibility from the diagnostic.

**Next focused gate:** perform passive exact Windows reference comparison using an already available exact CPython installation and installed eligible Visual Studio/SDK reference directories; no broad reinstall, new build, security changes or public binary. Record matched source paths without exposing personal paths, version/architecture, digest/length, signature status and actual notice/reference source. If actual r147 bytes differ, record them explicitly rather than weakening checks or assuming legal equivalence. After reference review decide the necessary supported native exclusion/normalization and servicing strategy, then test only changed inputs. Remaining audio/OpenBLAS source/relink/terms and notices, actual private candidate, prerequisite/GUI/microphone/installed acceptance and separate publication gates stay open.

Private text-only evidence `tt-r148-native-origin-evidence.zip`, 16,092 bytes, SHA-256 `858d3e1426055af0d458b0fba1703f2416dff72b11255a8511624c55bb9e48a8`, contains reference metadata, every matched/unmatched path and exact hash, and the original CPython license text. The r147 text artifact was retained separately; no reference binaries added to the repository.
