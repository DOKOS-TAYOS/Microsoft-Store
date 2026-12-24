# TransTools 0.2.2.0 — proposed versioned recipient materials channel

**Preparation only, 2026-12-24 (r198).** The publisher confirms the intent
to use a free, durable, versioned delivery channel on this support repository
and identifies the individual Visual Studio Community 2026 licensing route,
subject to their actual terms review and confirmation. No source offer, live
download, release tag, asset upload, legal clearance, candidate or Store
action is authorized. This is a technical delivery plan, not legal advice.

## One channel, no new service

After the actual release-specific component/rights review and separate
publication authorization, use a dedicated materials-only GitHub Release in
this repository, proposed tag `transtools-0.2.2.0-source-materials`. Link
the exact versioned release from support, the app's applicable notices, and
any other location required by the reviewed terms. There is no live release
or download URL yet. Do not imply that GitHub's automatic source archive
contains the required native source, generated material, or application
recombination inputs. Use only separately reviewed asset bytes.

GitHub's [release storage rules](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases#storage-and-bandwidth-quotas)
permit up to 1,000 assets, each under 2 GiB. Keep component bundles small
enough for individual retrieval. The fallback if that channel is removed or
becomes unavailable is a publisher-maintained copy at a reviewed accessible
location, with the original version/checksum index and updated access
instructions. GitHub hosting alone is not a guarantee of duration.

## Per-version deliverable and access review

| Deliverable | Required binding before any asset publication |
| --- | --- |
| Version and checksums | Exact package version, selected candidate ledger/package identities and immutable index of actual file names, byte counts and SHA-256; no private paths, evidence logs or credentials. |
| Notices and rights | Exact reviewed component roster and original/amended notices; separately scoped MIT app rights and applicable native/third-party terms. Include the particular material offer/access instructions and any required installation information. Review effective ES/EN application/Store terms, including modification and reverse-engineering rights for covered libraries; do not extend Microsoft REDIST restrictions to open-source components. |
| libsndfile | Exact selected source, local MAT4 changes, codec/header notices, build configuration/commands, and necessary source or application/replacement material per the selected reviewed route. Demonstrate interface-compatible benign replacement with synthetic inputs in a user-owned independent directory. |
| SoXR | Exact unmarked wrapper/libsoxr/PFFFT/nanobind inputs, source and generated/build/recombination material required by the reviewed static-combination route, plus instructions and notices. r171 demonstrates a marker technique only; no original marker build is a deliverable. |
| OpenBLAS LP64 and ILP64 | Separate exact sources/patches, applicable GCC/GFortran/MinGW/winpthreads obligations and reviewed source/material/notice scope. Include only required/distributable materials; retain raw maps and compiler/archive evidence privately. A diagnostic map or a wheel URL alone is not a recipient material kit. |
| Other components | Candidate-specific attribution and any required source/material delivery for the actual CPython, embedded, wheel, bootloader/runtime and data contents. Do not treat identical text as a single attribution or automatically redistribute build tools. |

Use the [component matrix](TT_COMPONENT_REVIEW_DECISION_MATRIX.md),
[private build runbook](TT_PRIVATE_WINDOWS_BUILD_RUNBOOK.md) and
[private source-material gate](../release/TransTools/source_materials.py).
The complete private retained tree is **not** the public bundle: separate
the approved deliverable subset, independently hash it, check redistribution
permissions, and review it for private data and accidental binaries before
export. Never publish the private MSIX or signing material, unrelated
runtime/toolchain binaries, raw private environment logs or real user data.
If a required proprietary compiler/SDK cannot itself be distributed, review
whether permitted acquisition instructions and actual reproducibility are
sufficient; stop on unresolved requirements.

Before public availability, independently download the exact approved
assets without publisher credentials and verify the checksum index;
demonstrate the applicable replacement/recombination route with synthetic
inputs on a user-controlled copy without changing the signed Store package,
WindowsApps or protections. Record the responsible publisher and actual
retention/access duration, old-version availability and servicing
commitments; confirm component-specific legal adequacy with qualified
review. A new release must get a new immutable version/checksum index,
retain earlier obligations, and update any affected materials and notices.
No assets or tags exist for this proposed release at r198.

## Microsoft runtime route is a separate gate

The publisher explicitly confirmed individual Community 2026 use and
acceptance of the applicable terms and related redistribution/maintenance
obligations on 2026-12-25 (see the [current checkpoint](RELEASE_STATUS.md)).
This is the publisher's confirmation, not a legal determination or final
candidate-specific redistributable approval. Effective scoped downstream terms,
selected binary identities, material review and servicing remain required. The
official [Visual Studio license directory](https://visualstudio.microsoft.com/license-terms/)
and [2026 REDIST list](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution)
identify applicable edition-specific terms and permit eligible redistribution
of selected unmodified redist files subject to those terms. The reviewed
technical route uses VC145 x64 `msvcp140.dll`, `vcruntime140.dll`,
`vcruntime140_1.dll` and `vcomp140.dll` from the exact selected redist, with
app-local aliases bound to the same reviewed bytes. Authenticode and hashes
identify files, not a license grant. Do not copy System32 or compiler files
into the materials channel. Review the actual tool/REDIST version, servicing
and scoped downstream terms independently of TNE.
