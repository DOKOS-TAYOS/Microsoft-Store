# MEP integration checkpoint and Windows acceptance

2026-12-24. This is a draft integration record, not a release authorization.
Recheck live branches, CI, review requirements and repository instructions before
acting. Do not copy the historical diagnostic pin into a release.

## Current continuation — 2026-12-25 (Phase A partial; correction published)

Owner-relayed sanitized interactive receipt on MEP `7992a7e3b3d010a8a7a86ff91a31fd756061293b`
(tree `1099dfeaf3c444670c9c7867b9263991bebb8e0a`): Windows 11 Home build
26300 x64, non-elevated, CPython 3.12.10 / Tcl/Tk 8.6, pinned dependencies
and pip check PASS, RapidFuzz 3.14.7. No real data, GPU, external services,
model or MSIX. See [the upstream acceptance record](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/pull/49#issuecomment-8049535570).
The evidence is the owner's report, not independent observation of Windows.

| Criterion | Owner-relayed result on 7992a7e |
|---|---|
| A1 | PASS — usable real GUI and normal lifecycle. |
| A2 | PASS — offline DEMO-01 reviewed manually, P001 3 kg / P003 2 boxes in the XLSX, isolated demo state. |
| A3 | PASS — literal 127.0.0.1:8765, start/stop/restart and owned port conflict. |
| A4 | BLOCKED — demo/local persisted; no cloud/connected persistence or pending change confirmed. |
| A5 | FAIL — native DPAPI marker protected and ordinary/local-only roots separate; corrupted disposable snapshot exited before a visible error. |
| A6 | BLOCKED — local-only profile and absent connectors/8766 observed, remaining rejection checks pending. |
| A7 | BLOCKED — no EML selected. |

A small, scoped correction is now on the **existing upstream draft #49**:
[`57f366d86d17215f467e1cd2227164d9e7e90bd1`](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/commit/57f366d86d17215f467e1cd2227164d9e7e90bd1),
tree `34cddecfc82e5a7609c5a4a1ecfe20219e337576`, parent 7992a7e.
Only `scripts/desktop.py`, `tests/test_desktop_startup.py`,
`docs/DESKTOP.md` and `CHANGELOG.md` changed. The launcher now presents a
sanitized startup dialog for invalid protected state, inaccessible state
directory or single-instance conflict; no automatic deletion/reset, plaintext
fallback or business-data change. Manual recovery is a compatible backup
restore or explicit preservation of the encrypted file in a private location
then creation of fresh offline settings with new authentication secrets.
The original portable control-flow stub showed silent exit and the correction
passed the two variant, lock, directory, Tk-failure and normal paths; compilation
passed. The new native Windows regression tests are to be qualified by fresh CI
and actual interactive retest, not by those mocked checks.

New upstream CI runs were observed in progress: Tests 51686482959, dependency
and image security 51686482858, Windows installer 51686482865, Cohere native
51686482852 and optional CPU audio 51686482869. The five green runs below are
historical at 7992a7e; do not claim new-head CI until observed successful.

**Next:** use the exact corrected source SHA and new CI state to finish
Phase A, retaining A1–A3 as prior-SHA evidence for unchanged functionality
and checking startup/lifecycle narrowly because the launcher was changed.
Retest corrupt DPAPI on both isolated variants: actual error visible, no service,
file untouched, manual recovery by preserving it and restarting to offline
demo; test real second-instance conflict visibly and safely. Complete A4
without remote execution: save a synthetic cloud profile with a non-real
destination and marker only, inspect persistence and pending status without
starting a cloud service; switch to local before starting/restarting and
verify the active local settings/mode after restart. Keep A6 negative checks
and A7 fictional EML preview/cancel (no ingestion) on a fresh connected local
fixture with no queued inputs. No model or GPU required. Close test processes,
record PASS/FAIL/BLOCKED per criterion and exact receipt hashes. Do not rerun
campaigns or access holdouts; resolve the documented upstream preservation
gate from already-authorized summary receipts or request maintainer decision.
Phase B and merge remain blocked. No source release pin or shared hub docs
changed, no new scope or build authorization.

## Historical checkpoint — 2026-12-24 (superseded for operational status/pins)

## Verified source integration at the historical checkpoint

| Reference | Commit | Tree |
|---|---|---|
| MEP main, including inference PR #47 | `bd8bf370bdeffc8688187fe3b1b5b8d2fe5f61bc` | `5c3673e6f483aabb4a378c35d7c0c82ad235d16b` |
| [MEP PR #49](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/pull/49), open draft | `7992a7e3b3d010a8a7a86ff91a31fd756061293b` | `1099dfeaf3c444670c9c7867b9263991bebb8e0a` |
| [Hub PR #109](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/109), before this docs update | `35cb05b201eb9e7c7de36429c42acdd38e6c13ad` | `e92b6a8d801b4de207dadee041d362a497c97921` |
| Hub main, most recently observed | `79e174c56c12935bc3b896b8e25fb6f2b61aebb9` | recheck live |

MEP #49 compares 9 commits ahead, 0 behind the observed source main, 43 files
changed. The previous #49 evidence head was
`8b22331e97c481b7578b6ff1def08f6122c366b2`. Nine files changed between that
and the synchronized head: CI tests workflow, CHANGELOG, both Dockerfiles,
order task prompt, independent-worker replay script and three order/replay tests.
The desktop, provider, privacy, observability and shared pipeline files and
dependency manifests did not change across that delta. This preserves relevant
component-level evidence, not acceptance of a newly built/installed product.
No changes to the inference engine are proposed here.

All five PR workflows at the synchronized head concluded successfully:
[tests](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/actions/runs/51647776519),
[dependency and image security](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/actions/runs/51647776507),
[native Cohere contract](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/actions/runs/51647776513),
[optional CPU audio](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/actions/runs/51647776532),
[Windows installer](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/actions/runs/51647776512).
The latter built both Inno installers and exercised synthetic installation,
recovery, update and removal. It also passed the real Windows loopback
llama-server step. The workflow pins llama.cpp b12900 CPU x64 archive SHA-256
`a42bf47b04636cc41a7bde6f3c8da2ce42435d8d8f5403123dc172aaf64316cc` and
stories260K.gguf revision `688f41ddf8f3622d08c6954a061ff12999b6c8d8`,
SHA-256 `047bf46455a544931cff6fef14d7910154c56afbc23ab1c5e56a72e69912c04b`.
[test_live_loopback.py](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/7992a7e3b3d010a8a7a86ff91a31fd756061293b/tests/test_live_loopback.py)
uses an actual runtime at literal IPv4 loopback, dynamic port, small context
and synthetic literal-answer schema, requiring positive completion tokens.
This is meaningful native protocol evidence, **not** a useful order-extraction
model, the external user runtime, interactive desktop acceptance or MSIX
installation. Do not download or rerun that smoke merely to repeat green CI.
No new execution performed for this checkpoint.

Both recorded #49 reviews are COMMENTED, not approvals. The latest review
explicitly gates integration on a standard-user interactive Windows acceptance
and final scope review. The previous December diagnostic executable and DPAPI
receipt, retained hashes, mocks, dependency/license/privacy research and Inno
CI do not discharge that gate.

The upstream maintainer reports the three 500-case-per-model campaigns complete,
the scoped inference improvements merged and the prompt baseline at v1.4.
Keep AUTO_ACCEPT=0. Preserve the existing campaign/replay records without
reruns, holdout access, real messages, cloud calls or further Qwen tuning.
Before merging, reconcile the existing preservation evidence against the
upstream modular-development gate. If any mandatory evidence is missing,
identify the exact gap rather than silently marking it passed or rerunning
an unauthorized campaign.

## Next action: interactive Windows acceptance, two bounded phases

Start with phase A. It needs no GPU, model, credentials, actual external
service, build or MSIX. Ask for Windows/Codex if no interactive Windows
environment is accessible. Use existing trusted Git/CPython/dependencies; if
a required dependency or tool must be provisioned, identify it and obtain
authorization first. The PC may already contain the earlier isolated diagnostic
clones; inspect only known project paths, never assume they are clean or reset
a worktree. If necessary use a new detached checkout at exact #49 head;
retrieve the exact source and current repository instructions, verify SHA/tree
and clean status, including ignored files, before testing. Do not use the
historical hub source_pin.json as the new test input.

Use a normal, non-elevated Windows account. Use a disposable user profile/data
root for the *source* desktop run; a child-process-only LOCALAPPDATA override
to a fresh directory can isolate this source test (not proof of physical
installed package state). Keep the existing user's app state unchanged.
Record OS build, architecture, interpreter, dependency versions, exact commit
and tree, privileges, fixture IDs, observed result per row, and sanitized
evidence hashes. No credentials, real correspondence or personal paths in
public receipts. If a port is already in use, do not stop unrelated processes.
No network service other than approved loopback fixtures, no real API calls.

| Phase / criterion | Evidence required | Status at checkpoint |
|---|---|---|
| A1 source UI starts as standard user | ordinary `python -m scripts.desktop` in isolated environment and `--local-only` separately; usable controls, scaling and lifecycle | PENDING |
| A2 demo | synthetic catalog and request; no model; human review, expected XLSX contents, clean separation from connected mode | PENDING at current head |
| A3 service and loopback | observe start/stop/restart, panel address literal 127.0.0.1, expected listener and no residual listener; port-collision error without interfering with other services | PENDING |
| A4 persistent settings | save profile/mode, close/reopen, change pending setting, restart applies only then; preserve profile and per-model settings; use test state only; no cloud activation | PENDING |
| A5 secrets and isolation | current-user DPAPI state with markers only, no clear marker in protected file; ordinary and local-only roots separate; corrupted/disposable state and single-instance conflict visibly fail/recover safely | PENDING |
| A6 local-only negatives | unavailable/rejected cloud profiles, direct credentials/config imports and external connectors, no port 8766 listener, no silent fallback | PENDING |
| A7 selected EML | preview synthetic file and cancel; no write on cancel; manually selected file only; check rejection/limits; do not commit an input that would invoke real inference without approval | PENDING |
| B1 real domain contract | one synthetic P001 order using actual source adapter and trusted external, genuinely local runtime/model, explicitly authorized | BLOCKED pending model/runtime and approval |
| B2 connected full acceptance | local synthetic EML, expected P001/P002 2 kg/3 kg, evidence and ambiguity handling, human review, export XLSX/JSON, restart; no-model/service/port/scope negatives | BLOCKED pending authorized B1 and fixture run |
| B3 merge gate | actual acceptance receipt, final review, exact green head, existing preservation evidence and authorized merge; if required checks differ, stop | BLOCKED |

Use [upstream desktop distribution](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/7992a7e3b3d010a8a7a86ff91a31fd756061293b/docs/DESKTOP_DISTRIBUTION.md)
for applicable details and the actual desktop implementation; record deviations.
The local-only UI uses a distinct state root; ordinary mode is needed for
upstream acceptance but must not activate cloud or connectors. Validate DPAPI
with the same disposable user, not by reading existing personal state.
A mock loopback endpoint can exercise wiring only if separately identified as
synthetic; it must not be presented as real model acceptance. Close only
processes started for this test. Mark each PASS, FAIL or BLOCKED and explain
missing evidence rather than treating approval as automatic.

For phase B use the existing [single-call runtime probe](LOCAL_RUNTIME_VALIDATION.md)
after regenerating its exact pins. Verify runtime provenance/version, actual
loopback execution and no forwarding, model origin/revision/license and CPU
feasibility, without downloading anything or using GPU unapproved. No key,
cloud fallback, schema weakening or repeated calls. Full synthetic pipeline is
separate. No need to acquire or bundle the tiny CI test model for B: use a
suitable already locally available model, or ask owner to provision one.
If the owner cannot yet provide one, complete A and preserve the blocked rows.
The current real local-domain criterion is not discharged by the CI smoke.

## Integration order and parallel work

Hub #109 had 21 commits ahead / 8 behind the last observed hub main before
this docs-only update, merge-base
`351f0b6198a7c70dc1862e174191e836e45955ba`. Its mergeability was false.
Base-side changes include other products and shared RELEASE_STATUS and
STORE_RELEASE_PLAYBOOK; those two overlap the PR. No MEP preflight file was
changed on that side at the observed revision. Main is moving; recheck
just before any authorized integration. Preserve all unrelated release work.
A previous reconciliation of those shared files was blocked by the applicable
authorization/control. Do not retry or bypass it. This isolated MEP
documentation checkpoint does not reconcile the shared files, change base,
or authorize an update to main.

When #49 gates pass, review the exact head, CI, reviews and applicable merge
rules; obtain any outstanding approval and integrate safely. Verify actual
merged source commit/tree, main post-merge CI, expected content, source
dependency inventory and source-preservation gate. Only then derive a new hub
candidate pin from that integrated revision (not the #49 draft or old
diagnostic). Reconcile #109 shared docs with current hub main with the
appropriate authorization; preserve source and other apps. Keep RapidFuzz
3.14.7 for current acceptance. Separate Dependabot #50
(`24cb15a0e462a93a8f3c6f42f0a988e052d7e5b1`) has targeted review evidence;
do not conflate dependency uplift with current gate. Verify its still-live
status, native wheels/rights/imports and complete CI separately if selected.

## Distribution gates that survive merge

- Preserve MIT upstream, full source functionality, no publisher infrastructure,
  publisher account or paid app. Persistent local/cloud and mode profiles
  apply on explicit restart. Proposed first Store edition is keyless, truly
  local and manually selected input, not a scope approval.
- Keep optional real connectors/cloud/BYOK and real third-party correspondence
  disabled/pending in Store scope until applicable terms, privacy, authorization,
  data-subject/source rights and Store policy gates are resolved. No Microsoft
  contact at present per owner decision. External OAuth/CLI or credential
  reference may reduce storage exposure but not eliminate access/permission
  obligations. No automatic external fallback. See
  [policy](RELEASE_POLICY_DECISION.md), [provider review](PROVIDER_PRIVACY_REVIEW.md),
  [data minimisation](DATA_MINIMISATION_REVIEW.md).
- Data-at-rest design, authorized retention/deletion, native DB/WAL/temp/export
  protection, crash/telemetry policy, monitored report channel and review/consent
  remain separate gates; see [storage](STORAGE_PROTECTION_REVIEW.md),
  [AI reporting](AI_REPORTING_REVIEW.md). Do not promise anonymity or encryption
  of all artifacts based on DPAPI settings alone.
- Reconcile exact final wheel/native/bundle provenance, CPython, PyInstaller,
  crypto and other native notices, model/runtime rights if applicable, SBOM,
  redistribution obligations and market/crypto classification. No conclusion
  from metadata alone.
- With separately approved private build, freeze exact integrated source,
  retain hashes, stage, construct actual MSIX, verify identity, signing, install,
  update, uninstall, state/ACL/DPAPI, capabilities, network/consent, WACK,
  accessibility, actual primary task and privacy/support/listing details.
  No Store publication, Partner Center submission, identity invention,
  signing or build inferred from CI. Separate approvals before each restricted
  distribution operation. See [product preparation](PRODUCT_PREPARATION.md)
  and [release review](RELEASE_REVIEW.md).

Reusable lesson for future apps: classify evidence by exact source and tree,
runtime/platform/case and package type; a real native CI model smoke is not
domain or installed-product acceptance. Maintain one per-product current
checkpoint and historical receipts; do not overwrite historical source pins.
Recheck live shared-base changes before integration, keep controlled release
operations explicit, and use only the selected app's documentation scope.
