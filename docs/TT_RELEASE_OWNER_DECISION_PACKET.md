# TransTools — owner decision packet before a retained private candidate (r174)

**Preparation only. Every decision is OPEN.** Use with the [component decision matrix](TT_COMPONENT_REVIEW_DECISION_MATRIX.md) and [private Windows build runbook §0](TT_PRIVATE_WINDOWS_BUILD_RUNBOOK.md#0-stop-before-a-build-confirm-the-reviewed-route-and-retention). Not rights clearance, a selected component, a source offer, build or Store authorization. TNE approvals do not transfer.

## 1. Release-shaping decisions (matrix A IDs)

Record a **specific selected route** or **defer/block** for each ID. Owner selects behavior and retention/servicing commitments; qualified reviewer records conclusions for the actual material/terms combination. Substantive unknowns block the route.

| Matrix IDs | Choice to record (alternatives are not recommendations) | Evidence and follow-up |
|---|---|---|
| **SNDFILE**, **SNDFILE-ALAC**, **SNDFILE-GSM610** | Select r168 reduced-codec shared libsndfile, reviewed alternative, or defer. Decide actual formats (no original parity claim), separate libsndfile/wrapper, ALAC, GSM610/G72x and embedded/header terms and recipient material/replacement route. | [Audio/native review](TT_AUDIO_NATIVE_SOURCE_REVIEW.md), [native source closure](TT_NATIVE_SOURCE_REFERENCE_CLOSURE.md). Retain actual archive **before deletion**, generated/build/link material; test benign modified DLL in user-owned copy. |
| **SOXR**, **SOXR-NANOBIND** | Select normalized original **only if** evidence/materials suffice; or controlled-source replacement, reviewed alternative or defer. Separately assess wrapper, static libsoxr, PFFFT, nanobind/robin-map and recombination/access. | [r171 SoXR result](TT_SOXR_CONTROLLED_SOURCE_PREPARATION.md#r171-execution-outcome-2026-12-22). Feasibility passed; retain actual generated/material inputs and unmarked output if selected. Existing result retained no object bytes/complete recipient kit. |
| **ILP64** | Retain attested original NumPy ILP64 only if review accepts evidence and source/notice/GCC runtime route; otherwise select specific controlled or alternative route, or defer. Independent of LP64. | [Original publication review](TT_OPENBLAS_ILP64_ORIGINAL_PUBLISH_REVIEW.md), [r174 source-only preparation](TT_ILP64_CONTROLLED_SOURCE_PREPARATION.md). Historical compiler/map proof and complete source bytes unresolved; preparation is not a new binary. |
| **LP64**, **LP64-RUNTIME** | Select r168 controlled SciPy LP64, reviewed alternative or defer. Separate GCC exception, MinGW, winpthreads/linked materials, transformed artifact naming/metadata and source/notice/servicing. | [Native source closure](TT_NATIVE_SOURCE_REFERENCE_CLOSURE.md), [runtime materials review](TT_RUNTIME_MATERIALS_CLOSURE.md). Use fresh build/maps/input/member identities, not ephemeral prior hash or original-wheel identity. |
| **MSVC** | Confirm publisher eligibility for the exact Visual Studio REDIST route and scoped terms, selected app-local servicing approach, or choose another reviewed deployment/defer. Do not infer eligibility from signatures, matching hashes or TNE. | [Native origin review](TT_RUNTIME_NATIVE_ORIGIN_REVIEW.md). Bind selected source/version/signature and actual aliases; retest changes. |
| **OS-UCRT / API sets / TBB exclusion** | Select Windows/CPU, audio backend/device and parallel scope. OS CRT/API sets/TBB exclusion **only within** reviewed scope; review changed requirements or defer. | [Windows floor/provider evidence](TT_WINDOWS_FLOOR_PROVIDER_REVIEW.md), [r174 provider review](TT_HISTORICAL_ACTIVATION_DYNAMIC_REVIEW.md), [packaged static crosswalk](TT_PACKAGED_EXPORT_CROSSWALK.md). Current-host observations not 19041/package activation/device proof. Test selected minimum later on matching clean OS. |

For every selected component route, record: **ID, precise chosen material/version, disposition and reason; evidence IDs/hashes; applicable reviewed texts and specific conditions; corresponding source/material/relink/rebuild/replacement and access plan where applicable; named servicing owner/trigger; reviewer/date; open blockers; later final-candidate binding**. Equal notice text ≠ equal attribution; no blanket approval or self-derived review pin.

## 2. Cross-cutting decisions before recipe adoption

- **Customer delivery and retention:** review exact recipient materials, access method/duration, version/checksum index, accessible notices, applicable installation/recombination information and earlier release retention. Consider actual app/Store terms; private archive ≠ recipient delivery.
- **Product/package contract:** confirm reserved TT identity (`Alejandro-Mata-Ali.TransTools`, Store ID `9NZBTTF6K2WZ`), final package version and executable icon/version policy, languages/resources and approved square artwork. `1.0.0.0` and technical floor 19041 remain proposals, not adopted defaults. Confirm actual recording/device and data behavior, permissions/capability decision, support scope, accurate ES/EN terms, privacy/product and reduced-format statements. See [recipe/payload preparation](TT_RELEASE_RECIPE_PREPARATION.md).
- **Build authorization is separate:** identify a trusted, nonconcurrent Windows x64 builder with durable private capacity, exact selected inputs and reviewed delta recipe before one retained build. Choose storage/access/retention responsibilities and keep all evidence apart from the distributed payload. No public binary artifacts, user data or secrets.

## 3. Ordered handoff — PC not needed for the decision packet

| When | Action and acceptance |
|---|---|
| **Now, without owner PC** | Provide component-specific choices/records; finish bounded matrix B app/freezer/data/material attribution and notice/source disposition from retained exact evidence. No equivalent native rebuild or exhaustive historical hunt if new route selected. |
| **After decisions, before actual private build** | Adapt reviewed recipe/retention (libsndfile archive, selected SoXR/ILP64), separately approve trusted private build. Existing [verifiers](../release/TransTools/README.md) are preparation, not candidate pins. |
| **Authorized private Windows builder** | Retain actual materials/freeze, test actual candidate and reconcile ledgers/graph, source/notice/SBOM, manifest/assets. Separately authorize exact staging/unsigned pack. SDK/WACK and selected minimum remain gates. Approved private alternative need not be owner PC. |
| **Later, actual clean Windows/consumer device and Codex portal handoff** | Once exact candidate/install route approved, test selected minimum, device/privacy/consent/deny/cancel/recovery, protected data and lifecycle. Codex/Luna for portal; separate draft/upload/certification/private/public decisions. |

Packet inclusion is not a decision. Keep private qualified-review details outside public files unless publication is approved.
