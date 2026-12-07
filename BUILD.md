# Centralized Store build

The archived upstream projects remain the canonical scientific source. The Store editions are generated from exact public commits, with small reviewed per-app patches. No private repository, history, authentication token, local path, or unpublished privacy notice is needed to reconstruct the build.

## Source preparation

Run from the root with Python 3.12 and Git:

```powershell
python scripts/prepare_source.py RegressionLab
python scripts/prepare_source.py DifferentialLab
```

Each command creates a new checkout under `.work/`, fetches the pinned public commit, checks and applies the patch, verifies every adapted Git blob against the recorded expected value, and rejects unexpected changed paths. The working directory must not already exist. Use `--destination` for another fresh checkout. The patches preserve each original's MIT copyright and include the latest reviewed build/test dependency floors.

The app-specific build scripts and tests are kept unchanged from the previous successful packaging candidates. The central orchestration is shared; internal build-script deduplication can follow verified parity rather than precede it.

## CI activation

`ci/store-build.yml` is an inactive template. Before moving it to `.github/workflows/store-build.yml`, verify the patch reconstruction for both apps, run actionlint, verify the pinned build-tool availability, and review current Actions security and billing rules. No workflow runs merely because this template is present.

The proposed workflow uses standard Windows x64 hosted runners, Python 3.12, read-only permissions, no persisted checkout credentials, one app at a time, no redundant push build, and a manual application selector. Source lint, formatting, full tests and applicable type checks gate a clean build. It deliberately does not upload MSIX binaries or publish releases before the release license checklist is satisfied. It records SHA-256 digests in the run log.

GitHub Actions' public runner compute is free for eligible standard hosted runners. Artifact storage and other billable resources are separate; keep future diagnostic artifacts short-lived and only upload reviewed redistributable contents. Do not add a private-source token to this public workflow.

## Release gates still pending

- Validate source reconstruction and current CI before merging this migration.
- Run the Windows build from the reconstructed source. Check actual dependencies and redistribution notices using [RELEASE_LICENSE_CHECKLIST.md](RELEASE_LICENSE_CHECKLIST.md).
- Add bounded frozen-application startup and representative numerical/GUI smoke checks; distinguish Windows Server runner behavior from Windows 11 consumer behavior. Test installation, upgrade and removal and WACK wherever supported. No unsigned test package should be installed by weakening host security.
- Generate authentic listing screenshots from validated applications, review runtime data flows and final privacy notices, and resolve outstanding IARC answers.
- Do not submit to Microsoft Store or delete the previous repositories until reproducibility, remaining unique work and user approval are established.

Public source licenses are preserved under each app directory. Original license/notice files are also included by the existing build scripts.
