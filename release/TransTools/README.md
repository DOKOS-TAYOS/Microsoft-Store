# TransTools release verification (preparation only)

These Python 3.12 standard-library modules are **dormant, read-only verifiers**. They do not build, copy, stage, pack, sign, install, upload or publish anything, and no existing workflow invokes them. They promote the portable r167 prototypes and r169 independent reviews to a single reusable location. `preflight/TransToolsCombined/` and its validated diagnostic remain unchanged. The original `DOKOS-TAYOS/TransTools` repository is the canonical scientific source; this is distribution tooling in the Microsoft-Store repository.

Read [the current checkpoint](../../docs/RELEASE_STATUS.md), [release recipe preparation](../../docs/TT_RELEASE_RECIPE_PREPARATION.md), [source and packaging gates](../../docs/TT_SOURCE_AND_PACKAGING_GATE_PREPARATION.md), [native source reference closure](../../docs/TT_NATIVE_SOURCE_REFERENCE_CLOSURE.md) and [r168 provider/material transfer](../../docs/TT_R168_MATERIAL_PROVIDER_TRANSFER.md). No rights, final release source, final version, manifest/capability/asset decision, exact production candidate, or Windows support floor is approved by these modules. The reserved identity snapshot includes the proposed `1.0.0.0`; re-review any version/identity change against the real reservation. The known locked non-ASIO PortAudio identity remains an intentional pin; re-review a change instead of bypassing it.

## Verification layers

| Module | What is checked |
| --- | --- |
| `final_file_ledger.py` | Strict relative paths, reviewed canonical SHA-256 ledger, closed regular-file tree. No links/reparse/aliasing or unlisted/empty directories. |
| `sbom_aliases.py` | Pinned complete inventory/ledger join and flat CycloneDX 1.5/1.6 component refs, every native path accounted for and equal-byte aliases retained under one digest. Not full CycloneDX validation or semantic attribution. |
| `notice_bundle.py` | Independently reviewed component/source roster and exact attributed notice bytes within a closed bundle; unresolved and unsupported dispositions fail. |
| `source_materials.py` | Exact private material/review-record roster, explicit reviewed decision references, bound to the candidate ledger, disjoint roots and direct byte-identity overlap rejection. Not a source offer or legal determination. |
| `manifest_contract.py` | Independently pinned contract, real root windowed x64 entry header, frozen ledger, package-root exclusions, reviewed OS/process/capability/metadata values and closed square asset roles and PNG structure; deterministic XML bytes. No SDK validation. |
| `package_postflight.py` | Exact composed staging ledger from frozen ledger plus independent manifest/asset contract, reviewed unsigned archive digest/size, strict ZIP32/member, CRC, uncompressed content and base AppxBlockMap structure/hash checks. Not actual MakeAppx/SDK or compression layout validation. |
| `review_candidate.py` | Read-only composition of the above. Observes the actual candidate's PE headers separately from the pinned inventory; verifies only selected x64 PortAudio and no console probe; notices are physically checked inside the closed app-specified root. The optional unsigned-package check reruns the same candidate gates and requires independent stage/package pins. |

## Run the portable tests

From the repository root with Python 3.12:

```powershell
python -m unittest discover -s release/TransTools -p "test_*.py" -v
```

Tests create **synthetic non-executed** PE headers, small PNGs, ZIPs, source and notice records and temp file trees. No real candidate, toolchain, audio device, packer or network is needed. Actual Windows-specific filesystem and SDK output must be tested separately on the chosen private builder. Use the same command after any code change; do not trigger the equivalent earlier combined Windows diagnostic for changes here.

## Independent review inputs

`review_candidate.encode_plan()` serializes a strict `tt-candidate-review-v1` JSON plan, including `notice_root` (the separately reviewed, single root directory in the actual app freeze) and `evidence_sha256`, a mapping with exactly these seven independently pinned raw evidence digests:

- `freeze_ledger`: canonical sorted file `{path,bytes,sha256}` ledger of the final actual windowed app, including the selected notice files; not the historical probe.
- `native_inventory`: actual `inspect_freeze.py`-shape observation `entry,file_count,pe_count,pe_architectures,portaudio,files`, each file row projected to the same ledger. Generate again after changes to the candidate.
- `manifest_contract`: explicit reviewed identity/version, entry, process, OS, capability, resources, metadata and asset roles (see `manifest_contract.encode_contract`).
- `notice_manifest`: exact notice attribution/rows and component decisions (`notice_bundle.encode_manifest`); `notice_components`: independently reviewed `{component_id,source}` roster. Neither is derived from the reference corpus alone.
- `source_manifest`: candidate-ledger SHA-256, reviewed decision references and exact private material files/record attribution (`source_materials.encode_manifest`). Place **only private** retention material in this separately closed directory; legitimate public notice texts are verified in the public notice bundle instead.
- `sbom`: flat CycloneDX document with app component, unique component refs and exact digest-alias coverage. Full schema, material traceability, dependency graph completeness and licence review are separate.

Pass these raw bytes as the `evidence` mapping plus the independently reviewed raw plan and its externally trusted SHA-256. Calling `verify_candidate` needs the three real disjoint directories `frozen`, `assets` and `private_sources`. This returns scoped technical results and the exact composed staged ledger digest; it deliberately does not create/stage files. Use `package_postflight.staged_ledger` for the expected raw bytes. Only after a separately authorized private pack and independent review of its stage and archive digest/size, call `verify_candidate_and_unsigned_package` with those same inputs and `package`, `package_size`, `package_sha256`, `staged_raw`, `trusted_staged_sha256`. Do **not** substitute a freshly computed pin from the file being checked for independent review. An exact match does not authenticate a reviewer or authorize a build or distribution.

## Limits and required later work

- Use a closed, trusted, nonconcurrent private workspace. File/stat checks and conservative case/Unicode/Windows path rules are not a hostile concurrent filesystem boundary, NTFS stream scan or proof of full Windows pathname semantics. Strict empty-directory/path/ZIP restrictions may reject otherwise valid output; record the actual case and review any narrowly necessary change, do not disable checks. The ZIP subset deliberately rejects ZIP64, extra fields, gaps, ambiguous local/central headers and unfamiliar generated footprints; actual MakeAppx output must be inspected. Compressed multiblock boundaries, schema/MIME, PNG pixel decoding/visual acceptance, full PE parsing/import graph/dynamic load, SBOM schema and package signing remain separate. Exact private byte matching cannot detect transformed or embedded copies.
- Prepare the actual final operating-system support, capability/recording consent, privacy/product, original artwork, versions, notices/source/rights and component servicing decisions; independently review candidate-specific provenance and source/relink route. Review scopes supplied by the caller are not automatically discovered or certified by these tools. This code cannot validate Windows 19041, certify redistribution, or authorize a release.
- The r168 diagnostic proves synthetic behavior on its hosted OS, not the exact final MSIX. Build only on a permitted private Windows builder after decisions, preserve candidate bytes and generated materials before cleanup, and adapt the reviewed preflight build commands as appropriate. Rebind evidence to the real frozen app and actual staged/packed bytes, run actual SDK/WACK and selected clean Windows installed/user-device acceptance. No unpublished binary public artifact, protection bypass, portal action, or publication is authorized here.
