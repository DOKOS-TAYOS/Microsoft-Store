# Step85 notice-only projection (Step120, 2027-01-01)

Preparation only; no materialization, package, signature, installation, WACK, publication or legal approval. See [Step119 sanitized receipt](../evidence/hub-pr192-step119-notice-only-review.SANITIZED.json) and [Step118 availability](STEP118-AVAILABILITY-AND-NEXT-GATES.md).

Step119: the original Step92 Rtools association index (1,632 bytes, SHA-256 a484caa4be936bc1b54cc68f23ba36e70bbfb898fa4c8162f5483360a16b2452) is exact and available locally. Certifi 2026.11.20 source was not located in the bounded historical search. Retain the Step102/105 historical verification; absence now does not invalidate the earlier receipt or prove deletion. The [exact PyPI release page](https://pypi.org/project/certifi/2026.11.20/#files) still lists the pinned source archive and SHA-256 af1cb240a8133f105aa52684a3a3258339d7f2fd0bd4e2812698ff5cf5588c4e. Recover only the 128,901-byte exact source, in a fresh private destination, if separately authorized. No runtime replacement or wheel installation.

## Proposed exact additive notices

| Application | Target relative to payload | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| TNE and TT | licenses/runtime/CPython-3.14.11/zstd/threading-NOTICE.txt | 468 | bc7cabc82e9e352141083bba3fd2b193c53fa6efc47de4997061d868f0999934 |
| TNE | licenses/application/frontend/Cytoscape-3.30.2-LICENSE.txt | 1082 | a29c0d78a54de204b78357976c3d272a573b8592d0478b9db07af3f1da31a65a |
| TNE | licenses/application/frontend/Prism-1.30.0-LICENSE.txt | 1066 | 2b947f0901a7ffcf08a89957da9783c0e9c6e72cb6ce8e959f501ab5409e4d2b |

Exact upstream text provenance: [Cytoscape pinned LICENSE](https://github.com/cytoscape/cytoscape.js/blob/df4e024df8b4998b0356dd3b7a4c9ea00a9d7c14/LICENSE), [Prism pinned LICENSE](https://github.com/PrismJS/prism/blob/76dde18a575831c91491895193f56081ac08b0c5/LICENSE), [Zstandard source/notice review](ZSTANDARD-THREADING-REVIEW.md). The two frontend text files are the exact members of the retained 2,529-byte supplement ZIP SHA-256 8b8feaa868c5c3a9c9b819695b354773ce77b92c45dca13106501d2ea57feb5f. Keep existing notice files unchanged; no blanket change to the original application's MIT license. The proposal does not add the Rtools notice to the application: its distinct material-delivery scope remains under review.

## Read-only tool and proof boundary

`preflight/CP314Runtime/project_step85_notice_delta.py` is a read-only projection, not a package preparer. It binds the Step85 prepack inventory digest, row count/bytes and complete original unsigned MSIX identity to known Step87/105 records. It verifies all selected notice bytes from the Git checkout, rejects duplicate/case-aliased paths and file/directory conflicts, and creates a deterministic projected inventory in memory. All original rows must remain identical. Optional `--verify-projected` compares an independently obtained actual inventory against the exact projected canonical bytes. The only output is stdout; the optional `--emit-inventory` prints the roster rather than the summary. Run only on exact retained inputs, with an independent fresh private text-output path if redirecting stdout. Do not normalize text bytes or relax a failed input pin.

| App | Original prepack count/bytes | Proposed prepack count/bytes, conditional on actual collision-free projection |
| --- | --- | --- |
| TNE | 1374 / 93183964 | 1377 / 93186580 |
| TT | 1702 / 344500237 | 1703 / 344500705 |

Old logical packaged counts (1381 / 1709) include the seven generated files (manifest + six assets). These are not prepack inventory rows. The new prepack digest is deliberately not asserted until the real exact roster is read. In a future separately authorized materialization/pack, prove originals unchanged on disk and in the resulting archive, preserve exact six assets, verify manifest identity and independently approved new version or unchanged private-only manifest as applicable, and independently compare block-map/content metadata according to the existing postflight. No promise of a final package hash or manifest change here. Do not use the historical TNE HACL-only or TT full assembly preparer on these current candidates. No freeze or native rebuild required merely to add notice text, subject to later actual evidence.

The source-only tests use synthetic inventory/bytes and check the three exact retained notice inputs. They do not execute the product or test real Windows candidate materialization. A failed real projection is STOP, not permission to change a pin, delete a file or rerun native diagnostics.
