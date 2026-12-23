# Maintainer and AI instructions

This repository is the shared distribution and support hub for Windows Microsoft Store editions. The original public application repositories remain the canonical scientific sources.

## Start here

- [README.md](README.md): project scope and public support.
- [docs/STORE_RELEASE_PLAYBOOK.md](docs/STORE_RELEASE_PLAYBOOK.md): architecture, decisions, reusable workflow, licensing, Store configuration, maintenance.
- [docs/PARTNER_CENTER_GUIDE.md](docs/PARTNER_CENTER_GUIDE.md): onboarding another app, portal preparation, private-session troubleshooting, certification and staged availability.
- [docs/RELEASE_STATUS.md](docs/RELEASE_STATUS.md): dated current state, evidence, remaining gates and exact next action.
- [BUILD.md](BUILD.md): actual build commands and workflow.
- [RELEASE_LICENSE_CHECKLIST.md](RELEASE_LICENSE_CHECKLIST.md): release-specific compliance.
- [docs/FUNCTIONAL_ACCEPTANCE.md](docs/FUNCTIONAL_ACCEPTANCE.md): installed scientific smoke and consumer validation.

Check current branch, relevant PRs, evidence and the actual recipe before executing. The checkpoint may describe unmerged work; never assume it is on main. Update the checkpoint after material progress rather than creating another historical handoff as the primary source of truth.

## Operational invariants

- For every application and update, review and satisfy all applicable requirements in the [mandatory release compliance checklist](docs/STORE_RELEASE_PLAYBOOK.md#mandatory-release-compliance), including associated listings, websites and services. Record evidence or justified non-applicability; unresolved applicable requirements block public publication. Reuse valid evidence for unchanged inputs. Store certification does not replace legal compliance.

- Preserve scientific source and licenses, user data, unrelated work and repository safeguards. Do not delete original or earlier private repositories without checking unique work and authorization.
- Start each continuation at the latest checkpoint's current-state summary and the relevant permanent guide. Reuse verified evidence for unchanged inputs; do not repeat resolved owner confirmations, broad tests, unchanged legal searches, or completed packaging work just because a new conversation starts. Record the exact trigger for any retest, new legal review or rebuild. Keep the checkpoint current, promote reusable lessons into the permanent guide, and retain irreplaceable evidence privately with archive hashes before temporary artifacts expire.
- Reuse the current supported build workflow. Do not trigger equivalent CI solely to repeat successful evidence. Scope changes and tests to actual changed inputs. For new apps prefer the simplest supported packaging model; the current native import-normalization recipe is conditional and is not a universal requirement.
- Review actual final payload and third-party rights; never interpret an MIT license, a valid signature, a fingerprint match, or WACK success as a blanket redistribution approval. Keep precise evidence and distinguish startup from installed functional tests and Store certification from legal compliance.
- Do not disable Smart App Control, signing policy, protections, required reviews or checks. Do not upload unpublished binaries to public artifacts; exact distribution authorization and review are separate from code integration. Use private preparation and approved test channels as appropriate.
- Investigate new doubts from official sources and actual evidence first. Do not send the maintainer to support for an already answered question. For the complete-but-disabled submission symptom, try a fresh private browser session using the actual owner account before repeating builds or portal automation; see the guide for the observed workaround and its limits. Ask only for a necessary decision, Windows execution, or authenticated portal action unavailable to the agent, with exact instructions.
- Publish or integrate only through authorized, protected paths. Do not invent certification or publication status, privacy guarantees, rating or screenshots. Do not expose private contracts, credentials, portal data or personal paths.
