# MEP integration checkpoint and Windows acceptance

2026-12-24. This is a draft integration record, not a release authorization.
Recheck live branches, CI, review requirements and repository instructions before
acting. Do not copy the historical diagnostic pin into a release.

## Latest continuation — 2026-12-27 (sync verified; B2 negative procedural FAIL)

Owner returned sanitized Windows receipts for the dispatched task. Both attached files' actual SHA-256 verified against the reported values: Markdown `254d4685d5f6e0827abc626fb81851049b107e05c2fe768351da9ff9cb12b4a8`; JSON `f692859fa3fb0496810522b64b5ff4f2dbef9521f08bad4d1380ae665a372cba`. Retain receipt bytes privately in the cumulative handoff, not raw database/log/message fixtures in GitHub.

**Upstream #49 synchronization verified.** [Current PR](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/pull/49) remains open/draft/unmerged at `93e345a9db83ec138df2f0954367642fa5deb28b`; receipt tree `eae04a69a0b07adb5e2b45dddb4a22d214b326fa`, reported parents `57f366d86d17215f467e1cd2227164d9e7e90bd1` and `56d67a1b89d869b547ccf6fd21abbec9fa830356`. Connector independently verifies head, both prior-head/main ancestry via compares, merge message and exact four-path delta, but does not expose tree/parent object fields; tree and direct parent list are receipt evidence. Current base 56d67a1, 11 ahead/0 behind; compare from 57f366d changes only README.md, docs/INSTALLATION.md, scripts/demo.py and tests/test_demo_startup.py. Reviewed actual README patch: #53 hidden-password CLI instructions retained; no desktop/provider/worker/schema/dependency delta. Prior exact-pin Phase A/B evidence remains historical, relevant to unchanged paths; not a new complete interactive run. CPython 3.12.10 x64, pytest 9.2.0, six focused files: 48 passed, 16 subtests, three deprecation warnings; pip check and diff check PASS per receipt.

**All five automatic current-head workflows now verified success**: [Tests 52151073356](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/actions/runs/52151073356), [Dependency and image security 52151073370](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/actions/runs/52151073370), [Windows installer 52151073398](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/actions/runs/52151073398) (was in progress at receipt, now success), [Cohere 52151073392](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/actions/runs/52151073392), [Optional CPU audio 52151073429](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/actions/runs/52151073429). Tests workflow job 161261888272, Ubuntu 3.13, independently verified successful "Compare independent baseline and candidate worker checkouts" step; other four test/quality jobs successful. No manual dispatch/rerun. This synthetic independent replay is partial preservation evidence, not the required matched real-model 75-case evaluation. Two previous PR reviews are COMMENTED, not approvals.

**B2 runtime-OFF: FAIL_PROCEDURAL_RETRY_OCCURRED; authorization consumed.** One fictional EML, fresh isolated local-only/Connected, native non-elevated Windows 11 Home build 26300, CPython 3.12.10, `AUTO_ACCEPT=0`, timeout 600, literal unused IPv4 loopback endpoint, llama.cpp off, fallback blank, daily/monthly calls 1. Existing EML parser and signed local ingress used directly; visual preview/import picker not used for this negative. Receipt confirms one retained message, one queued job, zero orders, one reserved attempted endpoint request, zero actual inference, first persisted unavailable/network event. Before stop a second worker claim occurred; budget blocked the second request before access, final persisted pause budget/inference_budget_exhausted, two claims. No second EML or real model request, no own listeners/processes remained. Network evidence scoped to observed local endpoint/listeners; no broader egress proof. This delivers the message-retention, no-applied-order and finite-call protections, but fails the specified stop-before-retry and final unavailable/network condition. Do not label original procedure PASS or repeat this one-off authorization.

**Source review of the observed behavior (no code change/test):** [settings](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/93e345a9db83ec138df2f0954367642fa5deb28b/app/settings.py) default transient retry 30 s, max 900 s, action 900 s; desktop state constructs Settings directly, not arbitrary env overrides. [claim_next](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/93e345a9db83ec138df2f0954367642fa5deb28b/app/inbox.py) rejects fresh claims while persisted next_retry_at is future; [inference_store](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/93e345a9db83ec138df2f0954367642fa5deb28b/app/inference_store.py) atomically requeues and updates pause; [worker](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/93e345a9db83ec138df2f0954367642fa5deb28b/app/worker.py) reserves before each provider request; [retry policy](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/93e345a9db83ec138df2f0954367642fa5deb28b/app/recovery.py) deliberately retries and prioritizes budget after exhaustion. Observed result is consistent with intended retry/accounting; receipt lacks timestamps/next_retry_at on first event, so cannot prove backoff elapsed or diagnose timing violation. No demonstrated extra provider access, loss or application of fictional order. Do not change inference/normal retry behavior to satisfy a race-prone test. Existing unit tests exercise pause retry/stale claim, atomic reservation and rollback. If strict retest needed, separate explicit authorization: automate read-only polling of persisted first failure from service start, immediately stop using documented service lifecycle and record timestamps/retry deadline; verify no second claim, one attempt, queued retained message, first/final unavailable/network, no runtime, no real inference, no visual picker claim unless actually tested. Preflight bounded monitor before any import; no new model, no old fixture touch. Alternatively maintainer can explicitly accept narrower functional safety evidence with procedural FAIL preserved and no second test; not yet decided.

**Independent preservation gate remains unresolved.** [Current rule](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/93e345a9db83ec138df2f0954367642fa5deb28b/docs/MODULAR_DEVELOPMENT.md#orders-preservation-gate) requests exact baseline 086cae965575cdb34e6ea7d5ca09d58cce180a61 vs proposed head, matched 75 cases/model configuration and identical captured responses, 1800 s cap per live run; report exact matches, mandatory review recall, unsafe-without-review. Read-only review of existing [#37](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/issues/37) aggregate campaign records, handoff and green independent synthetic replay does not establish that exact gate. No access to reserved datasets, per-case archives or new replay/campaign. Request an already-existing qualifying sanitized summary or explicit maintainer-reviewed resolution of the documented applicability/criteria (separate decision, not a silent waiver) before #49 integration. #49 remains draft; no B3, merge, package, Store contact, real data or external services. #109 remains draft and no release pin; reconcile shared base once upstream validated. CP314 compatibility/installed privacy, licenses, rights and separate approvals remain.

## Latest continuation — 2026-12-27 (maintenance review complete; resume bounded B2)

Owner reports shared maintenance work finished and asks to reuse the other agents' advances. Remote review of the shared hub, RL/DL, TNE/TT and MEP confirms the following; this ends the coordination pause, not any security, preservation, candidate or release gate. **Upstream #49 is still draft at `57f366d86d17215f467e1cd2227164d9e7e90bd1` (tree `34cddecfc82e5a7609c5a4a1ecfe20219e337576`); main advanced to `56d67a1b89d869b547ccf6fd21abbec9fa830356`.** One new main commit: [MEP #53](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/pull/53), offline console demo credential-disclosure fix, hidden temporary password, private TTY, fail closed without echo suppression; exact four changed paths README.md, docs/INSTALLATION.md, scripts/demo.py and tests/test_demo_startup.py. #49 is 10 ahead/1 behind; only README overlaps. Confirmed all three exposed #53 PR workflows passed (52093942335, 52093942325, 52093942318), both exposed merged-main push workflows passed (52095299053, 52095299153). Do not infer CodeQL alert dismissal from those runs. Reviewed actual patch: main() and imports change, create_examples() unchanged (desktop_service imports create_examples, not CLI main); no worker, provider, schema, constraints or desktop-service delta on main. Preserve #53, recheck branch and merge using nonrewriting sync into existing #49 (only trivial README reconciliation, preserve both instructions and desktop section). Verify actual merge delta and targeted console-demo / desktop import/startup/security regressions, push only the existing branch when safe, leave draft, inspect automatically triggered new-head CI without manual repeat. Do not silently use past CI as current-head proof.

**Next Windows gate:** execute the already approved, unconsumed single synthetic runtime-OFF negative only after sync review confirms B2 paths and fixtures remain compatible. Isolated local-only connected state, new fictional EML, literal unused IPv4 loopback endpoint, llama.cpp off, no fallback, one-call daily/monthly caps, AUTO_ACCEPT=0, stop service immediately after first failure before retry, verify queued/retained original message, unavailable/network pause persisted, zero applied orders/actual inference, no remote connections or unrelated process changes, clean closure; do not touch prior B2 state. No model/GPU/WSL, no new calls or real-data/connectors; if new source delta materially changes paths or fail-closed conditions, stop before import. Return sanitized exact commit/tree, code/dependency delta, tests, receipt and hashes. Separate exact preservation gate still requires already-existing matching sanitized summary or explicit maintainer resolution under repository process; no holdout access, campaign or B3. No #49 merge yet.

### Reusable shared work and MEP-specific deltas

- **Central operation:** [#173](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/173) merged lightweight infrastructure-only validation (actionlint, 8 routing tests, synthetic Windows artifact smoke; 16 heavyweight product workflows retain scoped product paths and manual route). [#174](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/174) merged maintenance setup and owner-confirmed security settings; use the [central ledger](https://github.com/DOKOS-TAYOS/Microsoft-Store/blob/5cd1440abcd6664a35bcf2ffd351b605c905fe1f/docs/SECURITY_MAINTENANCE.md), no duplicate monitor, auto-rebuild or alert dismissal. Direct scheduled-job log verification: [51942758214](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/51942758214) 2026-12-26 daily OSV completed 105 pairs, NVD not scheduled; [52103697097](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/52103697097) 2026-12-27 OSV 105 and NVD 14 mapped CPEs completed. Eight offline tests passed both; exit 1 intentional advisory review, no compatible fixed Pillow 13.1.0 wheel seen. No OSV Python version match attributed to either recorded MEP snapshot in quoted results; this is not security clearance, native mappings for MEP final CP314 are still incomplete and optional runtime/model security separate. Scheduled execution demonstrated; notification delivery not independently verified. Do not launch redundant checks.
- **RL/DL:** [#175](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/175) / [#177](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/177) installed exact-file passive evidence supersedes earlier unavailable report; specific ImageMath implementation absent and pip build-only at inspected published versions, not blanket waiver. [#184](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/184) bilingual privacy correction avoids claiming automatic rejection of identifying inputs; MEP explicitly handles ordinary authorized correspondence, so adapt the precision (no claim local-only equals anonymity, no automatic rejection guarantee, no copying scientific-app terms). [#193](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/193) is still draft at `3530c074aa596527ce8c1cfee8de77b4ff2a0b10`; [its checkpoint](https://github.com/DOKOS-TAYOS/Microsoft-Store/blob/3530c074aa596527ce8c1cfee8de77b4ff2a0b10/docs/RL_DL_MAINTENANCE_CHECKPOINT.md) records package-free adapter/manifest checks, prior installed DL child process failing to access python314.dll and subsequent source-tested Store-only worker broker. MEP's desktop service is a thread (app/desktop_service.py), not DL multiprocessing; no reason to copy a broker. Preserve actual installed standard-user browser/loopback/service-start-stop, external runtime accessibility, DLL search-path isolation and clean process closure checks; distinguish source/frozen/installed and original app version vs Store package version. MEP already pins defusedxml==0.7.1 alongside openpyxl==3.1.5; RL's XML safety lesson suggests inspect existing benign parser regression and actual frozen presence, not add duplicate dependency or claim entire XLSX parser is safe.
- **TNE/TT:** [#185](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/185) and [#189](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/189) merged portable binding from reviewed Git tree to exact wheel bytes, RECORD, notices, actual offline pip install report/roster. Earlier trial wheels contained stale source despite correct tree. MEP freezes directly from verified clean source, not a local application wheel; use new untouched exact source checkout/output, actual wheelhouse and independently reviewed hashes, retain genuine pip --report and reconcile installed roster/identity before freeze; no reuse of another app's lock or unnecessary app-wheel split. Existing candidate_freeze.py already validates source/tree, installer hash, wheelhouse lock and installed versions; review the install-report binding as a targeted pre-candidate strengthening rather than recreate generic tooling. [#182](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/182) exact passive package implementation test is useful method but not MEP's direct gate (no Pillow in reviewed MEP production closure; artwork-only separate). [#192](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/192) presently open: reviewed input acquisition/install only, no final TNE/TT freeze or approval. [TNE #27](https://github.com/DOKOS-TAYOS/Tensor-Network-Editor/pull/27) and [TT #103](https://github.com/DOKOS-TAYOS/TransTools/pull/103) are independent release-preparation PRs, not ours to merge.
- **Specific CP314 compatibility finding:** [Python 3.14 pathlib docs](https://docs.python.org/3.14/library/pathlib.html#querying-file-type-and-status) explain that is_file/exists suppress all OS OSErrors unlike earlier versions. TNE #25 distinguished inaccessible from absent. At current MEP pin app/settings.py:85–102 checks optional default .env/pipeline.toml via is_file; inaccessible default can appear absent on CP314, potentially bypassing intended settings (not reproduced, not a current CP312 security incident). Explicitly configured paths already reject missing/inaccessible, though error says does not exist. app/desktop_service.py:116 fails closed for missing connected workbooks; integrations/email_file.py:148 already uses stat. Before the maintained-runtime candidate, test and correct implicit config absence vs PermissionError/other OSError using stat and safe diagnostics, preserve explicit config precedence and no silent fallbacks, run relevant synthetic tests on supported source CP312/313 and regular CP314 x64; no changes to inference or schema, no blanket replacement of all predicates. Current source CI tests 3.12/3.13 only. Reuse 3.14.11 reviewed conventional x64 direction and compatible current runtime/native rights, keep 3.12 B2 evidence separate; do not jump to CP315 merely because newer. No runtime or constraint change in B2.
- **Hub synchronization:** live #109 at prior `554c7954810fa7e1a3e024df7258c763425bd3fe`, main `5cd1440abcd6664a35bcf2ffd351b605c905fe1f`, 38 ahead/60 behind at review. Shared RELEASE_STATUS and STORE_RELEASE_PLAYBOOK changed on both branches. Preserve latest shared main and reconcile MEP-only additions once upstream validated; no stale overwrite or repeated synchronizations. MEP package_stage.py imports TT final_file_ledger and manifest_contract.APPROVED_SHAPES, BASE_PATHS, _png_dimensions, _verify_pe_header; current main TT manifest contract changed floor but these imported symbols/definitions compare identical to #109 snapshot. Review dependent helpers and run MEP portable tests once against actual reconciled tree after integration. Do not inherit TT product identity, consent, version, native or worker design. Retain prior private evidence and exact candidate/stage/pack/sign/install gates.

No source or dependency edit, model execution, new CI dispatch, package, Store contact, integration or shared maintenance modification performed by this review. Resume #49 synchronization and B2 only. The sender exclusion/Gmail/prefilter ideas stay deferred and upstream-general.

## Earlier continuation — 2026-12-25 (owner approves bounded B2 negative; maintenance pause)

The owner explicitly authorizes **one additional fictional EML import only to verify runtime-OFF recovery in a fresh disposable local-only state**, with llama.cpp stopped, unused literal loopback endpoint, no fallback, finite one-call budget, zero actual inference/generation, no retries or previous B2 fixture touches. Stop the service after the first connection failure before automatic retry. Preserve `AUTO_ACCEPT=0`; verify original message retained, queued work and persisted unavailable/network pause (or report actual safe/error behavior accurately), zero applied orders and clean process/listener closure. No model, GPU, WSL, cloud, real data, connector, campaign, holdout, B3, new inference or release authorization. Approval is unconsumed; owner asks to wait for other-agent shared maintenance work before continuing. Accordingly, no Windows execution request yet. Recheck exact upstream head/tree, dependencies, applicable maintenance changes and whether this bounded negative remains appropriate before resuming; if inputs change materially, review impact instead of assuming historical evidence or broadening this approval.

**Cross-agent coordination (read-only verification):** [Store #169](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/169) merged at `cb19ba37d1efc06308c7c9d21767a16cf5675ebb`; [central maintenance worklist](https://github.com/DOKOS-TAYOS/Microsoft-Store/blob/main/docs/SECURITY_MAINTENANCE.md) includes all six current Store tracks and nine reference/candidate inventories, including MEP historical diagnostic and proposed CP314 closure. Daily OSV, weekly NVD for mapped native components and Pillow-wheel metadata watch, no rebuild/install/store actions. Exact initial push run [51790350571](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/51790350571) completed with failure; current shared checkpoint records expected exit 1 review signal, eight offline tests, 105 unique PyPI pairs, no fixed wheel; not surveillance clearance or a package-specific vulnerability proof. First scheduled execution, notification delivery, authenticated security settings and exact final-payload/native coverage remain pending. [#172](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/172) merged at `68411389f402cb4e3bea6db2282b32ad56726976`; shared status records inconclusive RegressionLab/DifferentialLab passive inspection (no retained bytes/installed app on tested host), primary Pillow advisory and withdrawn duplicate. MEP reviewed diagnostic/proposed runtime evidence had no Pillow; artwork tooling is separate, check actual final frozen payload and use reviewed fixed artwork tooling when available. Shared maintenance and other application branches stay intact. Upstream #49 and hub #109 remain independent drafts; do not merge or synchronize repeatedly, modify the inventory prematurely, trigger redundant CI or rebuild. On resumption reuse the central maintenance checklist and exact evidence, reconcile hub main once at stable integration checkpoint, register the actual final candidate and its native/runtime coverage as required. No dependency on unrelated apps' full release or publication unless a genuinely shared gate warrants it.

**Deferred upstream prefilter enhancement — explicit sender/customer exclusions (owner proposal):** user-configurable, persistent, scope-aware denylist (e.g. email address, normalized phone, connector-scoped sender/customer ID) for known non-customers or contacts not using the order system. Check locally before inference reservation, minimize ingested content where supported and authorized, no automatic contact with provider or data upload. Match exact normalized source identity within the relevant account/connector/tenant; avoid unsafe broad display-name, domain or substring inference, distinguish untrusted EML header / spoofable source from verified identifier. Exclusions should be explicit, locally editable/reversible, persist across restart, and provide minimally logged skipped counts/reason and manual override/review without silently deleting source mail or erasing an existing order. Optional preview/shadow mode, no automatic blanket exclusion of unknown senders, preserve correction/cancellation/thread context and ambiguous messages when not explicitly excluded; evaluate false negatives and source permissions using fictional tests only. Protect stored identifiers as personal data, no raw list in GitHub/cloud logs, no new model calls. Compatible with the earlier [admission triage and Gmail proposal](RELEASE_POLICY_DECISION.md#18-follow-up-2026-12-25-gmail-filters-user-owned-automation-and-inference-admission-proposals-not-approved-scope); generic upstream enhancement after first release, no implementation now, no Store-specific functionality removal.

## Earlier continuation — 2026-12-25 (B2 partial; both authorized model calls consumed)

Owner-relayed Windows B2 report: **PARTIAL**. Live upstream draft #49 remains at `57f366d86d17215f467e1cd2227164d9e7e90bd1`, hub #109 was at `f2e73fad9e8aa72ed60b58808c74cd5fcdab5ad6` when reviewed. The B2 local receipts reportedly preserve actual pins/config/versions/digests, but only owner summary and receipt hashes are available to coordinator; do not infer CPU/GPU, exact local runtime configuration or actual local pin bytes from the live head. [Upstream receipt summary](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/pull/49#issuecomment-8072468352).

- Primary fictional EML: one inference; P001 tomato 2 kg, P002 potato 3 kg, no date/issues, reviewed and saved manually. XLSX UI export validated. JSON generated/validated separately via existing export functions; do not claim a JSON UI export control.
- Ambiguous fictional EML: one inference; missing quantity flagged, no lines or invented quantity, remains pending review, neither approved nor reprocessed.
- Daily/monthly call caps 1→2 persisted across restart. Both authorized actual calls consumed. All test processes closed and no owned listeners 8765/8766/49861 reported. Network observation limited to loopback; not verified process egress isolation or full firewall audit.
- UI did not expose per-line evidence fragments; synthetic EML and visible text manually compared. Do not equate this with line-specific grounding UI acceptance or a broad quality benchmark.
- **Pending:** application with runtime stopped. No B3. No extra inference, new EML under previous approval, campaign, holdout, external services, package, merge or release authorization.
- Owner-reported SHA-256 Markdown `d5e0dfa42a91d18f14bdbfffbf03f0d0a0aa508673f85bbf2f925ef54669643a`, JSON `8fbb25be591e3fe1e9c1a35b53fb66f3d42321f20b22c3beec815e7a829089bc`; local Windows files not attached/read/rehashed here.

Source-only recovery review at exact planned upstream pin: [worker](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/57f366d86d17215f467e1cd2227164d9e7e90bd1/app/worker.py) reserves attempted calls before provider access; [recovery](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/57f366d86d17215f467e1cd2227164d9e7e90bd1/app/recovery.py) classifies httpx transport errors unavailable/network (timeout separately); [inference_store](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/57f366d86d17215f467e1cd2227164d9e7e90bd1/app/inference_store.py) atomically returns claimed job to queued, records persisted pause/next retry and waiting count. Expected negative is retained queued message, not necessarily review state. Any actual Windows no-runtime test involving a third synthetic import needs separately bounded owner approval; fresh disposable local-only DB, literal unused loopback endpoint, runtime off, no fallback, finite one-call budget, stop after first failure before retry, verify persisted pause, original message, zero applied orders and no actual inference/remote calls; no touching either previous B2 fixture. A source/mock check is distinct from Windows interactive behavior. Preserve AUTO_ACCEPT=0. Independent preservation gate/maintainer decision, review CI and integrated pinned revision, Store license/privacy/security/permissions and package gates remain open.

Owner's new ideas recorded separately in [release policy §18](RELEASE_POLICY_DECISION.md#18-follow-up-2026-12-25-gmail-filters-user-owned-automation-and-inference-admission-proposals-not-approved-scope), commit `e9cc573206ef5bec7644c3ac6ad60a6c943f7a9c`: optional Gmail native filtering/user-owned Apps Script feasibility (no OAuth/terms/legal exemption), and upstream reversible deterministic pre-inference triage (no extra classification call, protect uncertain/correction cases). Deferred, no first-release scope changes, no implementation or external activation.

## Earlier continuation — 2026-12-25 (B1 controlled retry PASS; B2 separately gated)

Owner-relayed second B1 receipt, one explicitly authorized fictional call through actual MEP source `57f366d86d17215f467e1cd2227164d9e7e90bd1` and hub `82c6e5afc886dca24cb2e6bb63e30622fff91ca4`: **PASS / fictional_record_matched**, expected synthetic P001, 2 kg, 8.6 s, server log 22 generated tokens. No raw response stored/reproduced; finish_reason not separately available in preserved log/receipt (the unchanged adapter accepts only complete non-refused stop responses; this is a code-path inference, not raw response evidence). Earlier 195.28 s / 512 tokens / FAIL remains historical, not overwritten. The model/runtime stayed on the reviewed native CPU path, context 2048 and output cap 512 retained; explicit --reasoning off, restrictive same-origin CORS instead of wildcard. This is strong practical evidence for the compatibility configuration, not proof of the first failure's exact cause or a benchmark of Windows vs WSL, model quality or throughput. No source/engine/schema change, no GPU/WSL, no extra inference or B2. Owner reported receipts SHA-256 Markdown `7559c408dba0352fceca4f82b17cc5332f202ec4c7198c816fb5ac243fbe6e8d`, JSON `f2c2281cff835e4f3e107cadbcd0be20c54a483d3fb5258b0c5814e65e0382a3`; local links not accessible to coordinator, hashes not independently rechecked.

Reported preflight PASS: identified process bound only to literal IPv4 loopback; zero observed remote TCP connections and UDP endpoints for runtime; all three Windows firewall profiles enabled, no policy changes; exact b13647 help confirms same-origin `--cors-origins localhost`, UI/agent/MCP/RPC inactive. Process stopped and no owned residual listeners reported. A point-in-time network observation and CORS are not egress isolation or authentication; actual personal data/public deployment require separate trust/security/privacy controls. Preserve optional user-managed WSL route only as separately validated alternative, not a dependency or required retry.

B1 is complete for this narrow fictional contract at these pins, read-only coordination evidence, no further B1 call authorized/needed. B2 remains distinct: [fixture plan](PRODUCT_PREPARATION.md), fresh disposable connected local-only state, real synthetic EML P001/P002 2 kg/3 kg plus separately bounded ambiguity fixture if approved, source-linked evidence, mandatory manual review, XLSX/JSON and settings/service restart, error/no-model/port/scope negatives; no silent cloud fallback. Do not equate this small B1 record with whole pipeline or installed package acceptance; no-model/error negatives must not cause uncontrolled automatic retries. Request explicit B2 permission for the finite fixture scope; no real data, GPU, external services, holdouts, campaigns, release build or MSIX. Independent upstream preservation/maintainer decision, review/merge requirements, Store security/privacy/licensing and release scope remain pending. Current live upstream #49 and hub #109 remain draft; recheck heads before any action. Prior authorization sections below are historical. Neither raw receipt is attached here.

### B2 authorization update — 2026-12-25 (not yet executed)

Owner explicitly approved the bounded B2 scope: up to two fictional EML fixtures (primary P001/P002 2 kg/3 kg and distinct ambiguity case), manual review and export XLSX/JSON where supported, persistent local settings/restart and narrowly targeted security/lifecycle negatives; no retries, real data, cloud, campaigns, holdouts, MSIX, merge or publication. Owner additionally permits GPU if useful/necessary for speed, not an instruction to optimize Qwen or rerun B1. Prefer the already verified native CPU model/runtime path for this contract; do not activate GPU or substitute unverified native artifacts merely to compare speed. If a distinct GPU build is materially required, stop before generation to verify exact official binary/dependency provenance, rights, security and 6 GiB VRAM feasibility and record configuration; no extra inference or retry on CPU/GPU switch. Same model/digest, explicit reasoning off, literal loopback, restrictive CORS and no unnecessary runtime features, preflight independent before any inference. No WSL start. No service changes, firewall weakening or external traffic. Choose adequate bounded context and timeout for the actual full-domain schema before requests, document existing limits, no schema/prompt changes. Finite daily/monthly calls one for primary; only after its successful verification and service stop raise to two in the same disposable DB for the ambiguity fixture, restart and verify counters persist. If first call fails or is incomplete, stop, do not spend second approval on retry. Approval does not waive independent preservation/maintainer decision, review, #49/#109 integration or installed/release gates. B2 receipt pending.

### B2 bounded execution planning (not yet executed)

Source-side review at unchanged upstream pin: [settings.py](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/57f366d86d17215f467e1cd2227164d9e7e90bd1/app/settings.py) defaults to 35-second timeout, 2000 output tokens, no finite call limit unless configured. [desktop UI](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/57f366d86d17215f467e1cd2227164d9e7e90bd1/scripts/desktop.py) exposes timeout, fallback and restart-applied [call budgets](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/57f366d86d17215f467e1cd2227164d9e7e90bd1/scripts/desktop_options.py#L28-L82); [worker](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/57f366d86d17215f467e1cd2227164d9e7e90bd1/app/worker.py#L64-L74) reserves a call before inference, supports fallback and retry recovery. At B2, use the same verified model/runtime/reasoning-off and restrictive CORS, local-only connected UI in isolated state, no fallback, `AUTO_ACCEPT=0`, finite profile timeout (up to documented 600 s) chosen before processing. Use supported UI budgets: daily and monthly call caps 1 for the first approved fixture; after first verified successful receipt and only if a second fixture is authorized, stop, change both to 2 on same disposable DB, restart and verify counters do not reset. No resetting counters or permitting an actual second model call after a failed first fixture. Use actual full-domain schema/budget (not B1's artificial 512 cap); assess required prompt/schema + output context and RAM before model requests, choose a sufficient bounded context using the same model if 2048 is inadequate; if unsupported, stop rather than truncate, alter schema or silently retune. Document actual timeout, context and limits, not assumed compatibility. A1–A7 not repeated; B2 targeted connected lifecycle/negative tests only. No-model, port/scope negatives separately exercise controlled disposable state without additional actual model generations; never interfere with unrelated processes. Signed JSON source if required by eventual Store scope remains separate if not exercised, no hidden extra real inference. Full acceptance, preservation and release gates are not waived by one valid fixture.

## Earlier continuation — 2026-12-25 (first B1 attempted once; FAIL, diagnosis only)

Owner-relayed private Windows receipt at upstream `57f366d86d17215f467e1cd2227164d9e7e90bd1` (tree `34cddecfc82e5a7609c5a4a1ecfe20219e337576`) and hub `d139246c2ef70d29bda18691deaad3db3e89e1f4` (reported tree `1576728659dbbbee153b678921b8d05c070bdf36`). Both live draft PRs checked at those heads before recording. [Upstream B1 receipt summary](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/pull/49#issuecomment-8065975105). Reported Windows Home x64 build 26300 (Windows 10 label in B1 conflicts with Phase A's Windows 11 label; do not infer OS edition/version beyond reported build), standard user, i7-9750H AVX2, 15.85 GiB RAM, Python 3.12.10, isolated venv, pip check PASS, RapidFuzz 3.14.7. Runtime CPU-only, context 2048, one slot. Owner reports official llama.cpp b13647 / `00756dea4c6d7499958f37f013e723f0c47f101b` MIT CPU archive SHA-256 `0790a8f8f9e6ba030a528b4cab45bc823c522a37454e9aa893c163c69ce66659` and SLSA workflow attestation verified (self-hosted runners rejected). Qwen3.5-4B Q4_K_M pinned model SHA-256 `217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14` matched LFS OID, model loaded. Coordinator did not download artifacts or independently rehash the owner's files.

The one authorized synthetic request terminated in 195.28 s with **FAIL / response_contract**, no retry or schema relaxation. Listener on literal IPv4 loopback observed; UI/MCP/RPC inactive; keyless/default wildcard CORS warning remains an independent limitation, no egress proof or firewall changes. Process stopped, no owned listeners reported, local model/runtime retained. No B2, GPU, real data, cloud, campaigns, holdouts, source changes, package or CI execution. Owner provided receipt SHA-256 (Markdown `b3d94c7df40d41ee385a8cfc29190a286a7df8878789af37171dd421a95538b82`; JSON `8c115a304ee34a1872ea765c8bef8d1a664840fbd1ae5b35d1c509f129f2ec12`, local bytes not supplied/verified). Phase A evidence remains unchanged.

### Read-only B1 diagnosis received — 2026-12-25

Owner-relayed local log review: `n_gen=512` and final generation summary 512 generated tokens, server generation ~192.83 s consistent with probe 195.28 s. This confirms reaching the helper's requested 512-token generation cap, not the exact HTTP finish_reason or invalid-output type. The old helper discarded the response; `response_contract` is irreducibly broad; `truncated=0` refers to no reported context truncation, not JSON validity. Runtime started with default reasoning auto (no --reasoning off reported); thinking consumption remains a plausible hypothesis, not a confirmed cause. No native Windows exception/fault found in reviewed logs. The OS label discrepancy is unresolved; build 26300 is the reported common fact. `wsl --list --verbose` reported two stopped distributions; no WSL start or version/configuration for the owner's habitual llama.cpp verified. No new call, install, change or configuration relaxation. The owner supplied local receipt links but not accessible bytes; prior hashes remain owner-reported.

Next decision: request owner approval for one native CPU retry with the **same pinned artifact, input, 512 output cap, context, adapter/schema and one slot**, explicit `--reasoning off`, and required independent security preflight. Restrict CORS using the exact runtime's documented same-origin option, disable UI/agent/MCP/RPC and verify literal loopback listener/no unnecessary exposure; a CORS tightening is a security control, not an inference change. Do not equate loopback/CORS with authenticated access or verified egress isolation; keyless operation is for fictional private contract testing only. If any condition cannot be established, stop before a model request. Do not use WSL for this controlled comparison or change model/budget/prompt, run extra warmup inference, alter firewall or start any existing service. Use the updated probe's fixed diagnostic and record stop category/token count only if available, without raw response/exception text. At most one request **only after explicit approval**; do not make B2 contingent solely on this result. No merge, package or release authorization. No new proof of egress isolation, no change to other gates.

**Authorization update (2026-12-25):** The owner explicitly approved exactly one B1 retry on the existing verified native runtime with `--reasoning off`, restrictive CORS and identical fictional input/schema/512 output-token limit, CPU only, no B2. If security/identity/configuration preflight fails, make zero inference requests. No WSL start, additional retries, cloud, GPU, real data, changes to engine, campaigns/holdouts, merge, build, package, signing or submission are authorized. The earlier 'no retry presently authorized' text below describes the historical state before this update; the one new approval is consumed by the first attempted inference call, regardless of outcome. Record separate sanitized receipt using updated diagnostic helper at the newly verified hub pin, keep original B1 FAIL unchanged. Owner approval is not proof of successful or secure operation; result pending.

### Diagnose before any further call

Static check: helper calls the actual LlamaCppProvider with 512 max output tokens. [Upstream parser](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/57f366d86d17215f467e1cd2227164d9e7e90bd1/app/providers.py#L82-L100) refuses non-stop/refusal (length → output_limit), validates JSON/schema, and generic helper catches these as response_contract. The [Qwen model card](https://huggingface.co/Qwen/Qwen3.5-4B/tree/851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a) documents default thinking; [exact llama.cpp server docs](https://github.com/ggml-org/llama.cpp/blob/00756dea4c6d7499958f37f013e723f0c47f101b/tools/server/README.md) specify --reasoning on/off/auto (auto default), output parsing, and thinking budget. Default thinking exhausting 512 tokens is a credible hypothesis, not a confirmed root cause. The elapsed time by itself proves neither token limit nor native Windows fault. First inspect only existing private run logs/receipts/process arguments without restarting a runtime or sending requests: sanitized generated token count, stop category, template thinking setting, and whether response facts were retained, no raw prompts, outputs, exception text or personal paths. If no such evidence, say indistinguishable. Do not recover or reconstruct discarded model text.

The Store preflight-only helper now preserves its original PASS/FAIL reason and constraints but adds a fixed redacted diagnostic on response_contract (output_limit, response_refused, response_incomplete, schema_or_json_validation, invalid_response_json, invalid_response_shape, unclassified_value_error). No inference behavior, max tokens, schema, transport, calls or approval gate changed. Offline Linux portable unittest: 12/12 passed (Python 3.12.16, httpx 0.28.1, pydantic 2.13.4); independent 7/7 in-memory cases against exact fetched upstream providers.py/observability.py with MockTransport, one mocked call each, no sockets, model or GPU; not Windows acceptance or CI. Prior generic receipt cannot be recategorized retroactively from these tests.

User normally uses llama.cpp inside WSL. Treat it as optional separately validated user-managed runtime, not mandatory Store dependency or proven fix. [Microsoft WSL interop](https://learn.microsoft.com/en-us/windows/dev-environment/wsl-interop) and [networking](https://learn.microsoft.com/en-us/windows/wsl/networking) describe localhost forwarding/mirrored configurations. Inspect existing WSL runtime/config only if authorized; no new install/launch/port proxy, LAN bind, firewall or WSL config change. A later Windows-client to WSL-runtime probe must independently verify actual process/model/version, pinned bytes, loopback on both boundaries/no exposed listener, no cloud forwarding or unexpected egress. Prefer one controlled change after diagnosis, not switching OS and model settings together. Exact b13647 docs support restricted CORS (`--cors-origins localhost`, same-origin rather than wildcard) and disabled UI/agent/MCP; CORS is not authentication or egress isolation. Before another synthetic keyless call, review restrictive CORS and actual reachability; any real-data release needs an independent external-runtime trust/security design. If permitted later and existing evidence supports the token/think hypothesis, a single explicitly authorized unchanged input/schema/budget retest with documented `--reasoning off` is a narrow compatibility check, not Qwen optimization. No retry is presently authorized. B2 remains distinct; #49 preservation and merge gates pending, #109 draft not integrated. No Store candidate/signing/publication approval.

## Earlier continuation — 2026-12-25 (Phase A continuation receipt accepted; B and preservation pending)

Live source [MEP #49](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/pull/49) remains draft, mergeable at `57f366d86d17215f467e1cd2227164d9e7e90bd1`, reported tree `34cddecfc82e5a7609c5a4a1ecfe20219e337576`, main `bd8bf370bdeffc8688187fe3b1b5b8d2fe5f61bc`. The owner supplied sanitized JSON and Markdown acceptance receipts (SHA-256 `5fcf8697f93a04d66043811ca475ecc001e646f20f3576d3039f1dfe1727ddd1` and `66fc44e31ece3a5db66a0ae365ae20bbfbd0cffbe2d431d444b4e34b36d1385c`). The coordinator checked both attachments and reconciled all 10 code/dependency/document hashes in the JSON to the current source with Windows CRLF line endings; verified exactly one commit/four files changed from the earlier pin, and independently confirmed all five workflows at the new head are completed/success: Tests [51686482959](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/actions/runs/51686482959), security [51686482858](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/actions/runs/51686482858), Windows installer [51686482865](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/actions/runs/51686482865), Cohere native 51686482852 and optional audio 51686482869. No CI rerun. Two reviews remain COMMENTED, no inline review threads returned; no new approval. [Sanitized upstream PR receipt](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/pull/49#issuecomment-8051794528). Actual Windows observations are owner-relayed, not remotely reproduced; raw receipt/fixtures remain private.

| Criterion | Status and evidence |
|---|---|
| A1 | Prior head full visible GUI/lifecycle PASS; 57f366d limited standard-user visible Demo/Local startup/close smoke PASS. Do not claim full visual/scaling retest. |
| A2 | PASS historical 7992a7e: DEMO-01 reviewed manually, P001 3 kg / P003 2 boxes, XLSX inspected. No repeat at 57f366d. |
| A3 | PASS historical 7992a7e: literal loopback, lifecycle and owned port conflict. No full repeat at 57f366d; A4/A7 current start/stop with no residual listeners. |
| A4 | PASS current: Nube/Conectado persisted without starting connected cloud, Local and Nube independent, active Demo/Local unchanged until explicit restart into Demo/Nube; no remote requests or inference reported. DPAPI synthetic marker absent in plaintext. Earlier instruction preferred switching to Local before restart; actual run was Demo/Nube only, not connected/cloud inference. The reviewed worker has a demo skip-model path ([app/worker.py](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/57f366d86d17215f467e1cd2227164d9e7e90bd1/app/worker.py)); do not claim remote recipient consent/behavior tested. |
| A5 | PASS current for visible corrupt-state recovery in ordinary and local-only, preserved hashes, independent roots, visible same-root second-instance conflict and normal relaunch. Prior DPAPI synthetic decryption evidence retained. |
| A6 | PASS for observed local-only selector/absent connector controls/stopped EML/no residual listeners. Direct cloud/credential/state rejection and no listener before validation covered by existing green [keyless tests](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/57f366d86d17215f467e1cd2227164d9e7e90bd1/tests/test_keyless_desktop.py), not all newly observed interactively. |
| A7 | PASS current for malformed/oversize EML rejection (2 MiB limit), valid preview then cancel without import, zero messages/orders/inference_calls; initial consent-reject contract separately covered by [source-access tests](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/57f366d86d17215f467e1cd2227164d9e7e90bd1/tests/test_desktop_source_access.py), not a newly observed initial decline. |
| B1/B2/B3 | BLOCKED at this record: real local model contract, separate full connected synthetic test, preservation/maintainer decision, scope/review/merge requirements. |

Phase A continuation results suffice to move forward with planning B without repeating A2/A3 or green CI; they do not prove final installed app, real local inference, protected business storage or broad refusal/consent coverage. Actual environment Windows 11 Home build 26300 x64 standard user, CPython 3.12.10 / Tcl/Tk 8.6.15, Git 2.55.0 / PowerShell 7.7.0, reused isolated venv, pip check PASS, RapidFuzz 3.14.7, AUTO_ACCEPT=0. No GPU, local model, external services/accounts, real data, build or MSIX. A1 full visual check and additional relevant negatives can be integrated into later purpose-specific installed tests without duplicating Phase A.

### Preservation reconciliation (read-only summaries)

[Current modular development gate](https://github.com/DOKOS-TAYOS/message-extraction-pipeline/blob/57f366d86d17215f467e1cd2227164d9e7e90bd1/docs/MODULAR_DEVELOPMENT.md#orders-preservation-gate) specifically calls for comparing baseline `086cae965575cdb34e6ea7d5ca09d58cce180a61` and proposed head at provider boundary, identical captured responses, a matched 75-case holdout with 1800-second budget and exact/mandatory-review/unsafe-without-review metrics, before maintainer-authorized integration. Handoff `03_MOTOR_METRICAS_Y_BACKLOG.md` records three complete 500-case-per-model campaigns, archived 500-per-provider replays for #45/#46, targeted 24-case #47 cancellation pilot, prompt 1.4 and five synthetic independent-worker scenarios with exact transition flag. These are relevant reported or CI-verified evidence, but no already-authorized summary demonstrating the exact mandatory matched 75-case baseline/head and full-worker replay for current #49 was present. Do not access files, holdouts or rerun campaigns. A maintainer must supply a sanitized already-existing qualifying summary or explicitly resolve the rule under the repo's own documented process before #49 integration. Do not change the gate or infer waiver from this record.

### Concrete local-runtime/model option for B1 (passive research; not provisioned)

Use a separately provisioned model/runtime, not bundled, no developer server/API/account. Before any download or call, prefer an existing vetted local installation if compatible; otherwise the proposed CPU-only portable path is:
- Upstream [llama.cpp b13647](https://github.com/ggml-org/llama.cpp/releases/tag/b13647), released 2026-12-23, GitHub verified commit prefix `00756de`, [release attestation listing](https://github.com/ggml-org/llama.cpp/attestations/85690243), published Windows x64 CPU and CUDA variants. The [project MIT license](https://github.com/ggml-org/llama.cpp/blob/master/LICENSE) is verified; exact tagged license/asset SHA-256 and attestation of the downloaded archive remain to verify at provisioning (expanded asset/API inaccessible in passive review; no binary bytes downloaded). Verify actual current security status, exact publisher/asset, archive integrity and signature/attestation where available, safe unpack in private isolated path, no elevation, no global install or PATH changes. Do not assume the previous b12900 CI protocol smoke qualifies this different build or model.
- [ggml-org/Qwen3.5-4B-GGUF](https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/commit/8d43d974efc48399cb58957ad49c8b26bf5a109c), conversion commit `8d43d974efc48399cb58957ad49c8b26bf5a109c`, file [Qwen3.5-4B-Q4_K_M.gguf](https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/blob/main/Qwen3.5-4B-Q4_K_M.gguf), advertised 3.03 GB, SHA-256 `217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14` observed in file pointer while main at that revision. GGML repo metadata lists Apache-2.0 and automatic conversion; its [.src_sha](https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/blob/main/.src_sha) identifies [original Qwen revision](https://huggingface.co/Qwen/Qwen3.5-4B/tree/851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a) `851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a`, Apache-2.0 metadata and [original license](https://huggingface.co/Qwen/Qwen3.5-4B/blob/main/LICENSE). Apache terms support use and conditional redistribution (license copy/change notices/attribution/NOTICE where applicable); no model redistribution from MEP, no model bits copied/downloaded, no independent rehash or full conversion audit yet. Verify pinned file bytes and provenance before loading; no full 19.8 GB model repo, multimodal projector/MTP or unrelated weights needed for the text task. Same family as historical Qwen but not proof of same quantization or benchmark equivalence; do not compare or retune model now.
- RTX 2060 6 GiB user-reported; 3.03 GB weights alone do not establish total memory/throughput. CPU-only first after verifying CPU/RAM/free disk/actual compatible runtime; no GPU until explicit permission, no purchase or performance promise. Bound context/parallelism to the current test requirements and actual RAM rather than use model maximum. Verify exact binary flags from its own help; use a single local model file, literal IPv4 loopback, one disposable process, no router/auto-download, external peer/tunnel, remote RPC, tools/agent, browser UI, MCP proxy, forwarding, or service startup; do not trust a loopback URL by itself. Current official [server documentation](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md) confirms the server can expose optional UI/agent/tool/network features; use only the necessary text API and reject any unexpected egress. [Official GGUF parser advisory GHSA-96jg-mvhq-q7q7](https://github.com/ggml-org/llama.cpp/security/advisories/GHSA-96jg-mvhq-q7q7) and [CVE-2026-137567 RPC advisory](https://access.redhat.com/security/cve/cve-2026-137567) reinforce trusted model and no RPC policy. No vulnerable file, exploit attempt or actual port/network operation performed. A current release tag is a candidate, not a vulnerability-free attestation; validate the actual installed version/asset before loading.
- After owner specifically authorizes provisioning and one local fictional request, use the existing bounded [runtime contract helper](LOCAL_RUNTIME_VALIDATION.md) at the verified current hub SHA and current #49 source SHA. One request, no retry/remodel, no schema weakening, no external traffic/credentials, sanitize receipt. A failure is an observation; B2 connected full-domain synthetic acceptance is separate permission; no source or Store release pin change. Do not execute historical quoted prompt/old pines.

**Authorization update (2026-12-25):** The owner approved the proposed bounded B1 operation in chat: inspect existing compatible vetted installation first, otherwise provision the exact reviewed CPU-only portable llama.cpp/runtime and pinned GGUF independently of MEP/MSIX; verify provenance/integrity and run at most one fictional local contract request using the unchanged helper. No GPU, cloud calls, external service activation, real data, retries, B2, release build or integration authorization. Public downloads of those approved artifacts and ordinary pinned dependency preparation are permitted solely for B1; check RAM/disk/CPU and stop if verification or compatibility fails, not substitute a different model/runtime unilaterally. The local execution receipt remains pending.

Parallel legal/security work already documented in [release review](RELEASE_REVIEW.md): local preferences/conditional consent, panel authority defense-in-depth, automated OneDrive backup recommendation, measured panel accessibility, workbook protection boundaries. New model/runtime rights and security assessment here are conditional and specific to B1, not final redistribution or Store policy clearance. Hub #109 remains draft and no shared docs/source pin changed.

## Historical continuation — 2026-12-25 (Phase A partial before retest; superseded)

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
