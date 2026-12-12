# Current release checkpoint

Last updated: 2026-12-12 (r61). Read [AGENTS.md](../AGENTS.md), [Store release playbook](STORE_RELEASE_PLAYBOOK.md), [Partner Center guide](PARTNER_CENTER_GUIDE.md), [BUILD.md](../BUILD.md), and [functional acceptance](FUNCTIONAL_ACCEPTANCE.md). Earlier packaging, certification and compliance evidence remains in the [r59 checkpoint](https://github.com/DOKOS-TAYOS/Microsoft-Store/blob/c256a9e6adf3bf9d677c0e10c44fbb1f26d4adf8/docs/RELEASE_STATUS.md) and private handoffs.

## Current installed releases

| Application | Version (x64) | State |
| --- | --- | --- |
| RegressionLab | 1.1.4.0 | Certified, privately released and installed |
| DifferentialLab | 1.0.1.0 | Certified, privately released and installed |

Certification and private publication were confirmed by the publisher on 2026-12-12. The intended audience remains the single-owner private test group; no public transition authorized. A fresh private browser session resolved the earlier disabled submission-control symptom; the underlying cause remains unknown.

## r60 consumer Windows observations

- Both Store-installed apps start normally. Scientific calculations, tested exports and preference persistence passed the observed scenarios. DifferentialLab's Riccati CSV has 1000 samples; maximum absolute errors approximately 1.89e-7 for solution and 1.33e-8 for derivative. RegressionLab's linear fit visually shows slope 2, intercept 3 and R²=1; the automated copy/equation assertion and prediction remain unverified.
- Per-user DPAPI preference files observed; no plaintext LANGUAGE setting or automatic log file observed in the tested scenarios. Brief TCP/UDP snapshots were empty, not an exhaustive network/privacy test. Screens were legible at 100%, 150% and 200% scaling in tested states (RegressionLab's 150% capture partially obscured). Accessibility, full keyboard flow, privacy links, ordinary shutdown, upgrade preservation, uninstall and other untested acceptance cases remain open.
- Reproducible packaged-only defect: saving preferences triggers a failed automatic restart. DifferentialLab's direct child executable launch fails loading python312.dll (access denied). RegressionLab's execve path crashes with exception 0xc0000005 in ucrtbase.dll. Preferences persist and manual reopening works. No proof that DPAPI, the DLLs, or a particular security policy caused these failures. Do not disable Windows protections.
- r60 was run from an older local checkout lacking the latest acceptance guide; read the guide from current main without overwriting local evidence.

## r61 correction under review

[Draft PR #6](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/6) remains unmerged. Installed versions derive from recipe 157a6b1, not the new proposed change. Commit [d8aaa5b](https://github.com/DOKOS-TAYOS/Microsoft-Store/commit/d8aaa5b0e4b5c2fb3f60bc8203e18b9ab3147d94) adds Store-only registered AUMID activation via IApplicationActivationManager, with graceful close and a localized manual-reopen message if activation is rejected or returns the current process. The archived canonical scientific sources remain untouched. DifferentialLab preference dialog no longer inaccurately claims that Store settings are saved to .env. Seven isolated mocked activation tests passed; the actual Windows broker and post-save restart still require installed-package validation. Accepted activation is not proof of a functioning replacement process. No new Store version has been submitted.

Initial run [49010035482](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/49010035482) failed RegressionLab's Ruff formatter on three files. Corrected formatting only in commit [806330a](https://github.com/DOKOS-TAYOS/Microsoft-Store/commit/806330abd2d0fbb5daafd84e0879994033b00360); fresh run [49011052982](https://github.com/DOKOS-TAYOS/Microsoft-Store/actions/runs/49011052982) was queued at checkpoint time. Check current-head status and logs; do not infer success from older runs.

## Next steps

1. Complete missing acceptance cases against the existing Store installations using synthetic data, and capture authentic, clean representative application screenshots (no desktop icons, unrelated windows, personal information or fabricated UI). Prefer fresh diverse captures; historical screenshots are not automatically representative of current editions. Prepare listing updates without publishing. DifferentialLab UI is English; translated listing metadata must not claim otherwise.
2. Review new current-head CI and actual package content/licensing. Choose one incremented Store version per application only for a reviewed update; build local exact candidates when appropriate. Keep current private installations until an authorized update. Test real restart including preserved preferences, close/reopen, error paths, and no lingering duplicate process on disposable Windows or an approved private Store-signed update. No unsigned binary public CI delivery or weakening of Windows App Control.
3. Reconcile all remaining redistribution/REDIST, VCLibs, support-data and applicable contractual obligations described in the r59 checkpoint and license checklist before wider distribution. Certification is not functional acceptance or legal clearance.
4. Review the draft PR against current main and integrate only after authorization and all required checks. Keep upstream archives intact unless a general application defect warrants separate maintenance. Obtain fresh explicit authorization for each new submission and any wider/public availability. Preserve the private handoff and original candidate hashes.

