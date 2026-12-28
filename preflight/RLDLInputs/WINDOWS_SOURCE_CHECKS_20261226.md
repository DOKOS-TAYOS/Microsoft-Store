# Windows source checks — owner-relayed evidence (2026-12-26)

Scope: isolated source tests and current-user framework inventory only.
No freeze, MSIX, installation modification or publication. The owner
relayed the Windows findings; the raw session is not independently
re-executed here. The tested Store commit was
`174b7512a3339cd32f8a64ca1046c00d473498eb`. GitHub tree comparison confirms
the four adapter source.json/source.patch blobs remain identical in
`8ff1d0fb5b905e2f5ef4950f474f0a9740563478`; both source PR heads remain unchanged.

## Source and settings

| App | Exact source / adapter SHA-256 | Result |
| --- | --- | --- |
| DL | `13cae397465bbafa1bba4dfed28a1640ae9a3027` / `4bf20550bc56f1ae11d05f03a11938037235c79e14291707646412001886ba46` | CPython 3.14.11 x64; clean checkout, git apply --check and temporary application PASS. |
| RL | `49b751ea304409cb49e8ee1e3a1e8c9c761328a1` / `ab5a292caccfa44059511d0cb64fcc6594f24eed98e6a22b775d25a5c592f065` | Same runtime and patch preflight PASS. |

DL: `test_frozen_settings_survive_fresh_app_import` and
`test_real_dpapi_round_trip_restart_and_corruption` both PASS (1 each).
Both apps' source-adapter DPAPI and frozen-path checks now have reported
Windows evidence. No repeat required without material change. Installed
settings/upgrade and actual frozen-process checks remain for final acceptance.

## SQLite exclusion

- DL: import main_program, representative ODE and PNG rendering PASS with
  sqlite3 and _sqlite3 blocked. No SQLite module loaded. This supports a
  **proposed** analysis-time exclusion on the later DL candidate, conditioned
  on final module/native inspection and accepted representative functionality.
  It is not proof of all dynamic paths or actual packaged absence.
- RL Windows initial attempt: INDETERMINATE because pandas and openpyxl were unavailable in
  the interpreter. Superseded by the exact locked follow-up below.
- RL Linux: independent bounded source probe PASS on the exact pinned
  source archive (65 Python blobs matched) and applied adapter; CPython
  3.12.16 and different scientific dependency versions, not the Windows
  diagnostic target. Both synthetic CSV/XLSX loaders returned matching
  numeric data, fit y = 2x + 3, 22,250-byte PNG, no attempted or loaded
  SQLite module. See [result](rl-sqlite-source-linux-reference.json).
  This was preliminary evidence; the Windows follow-up below supersedes
  the uncertainty for the representative paths. The reproducible [probe](probe_rl_without_sqlite.py)
  can enforce conventional Windows x64 CP314.11 and every exact
  candidate version with `--require-candidate`.

## Current-user Microsoft frameworks

All eight returned packages reported IsFramework=True, Status=Ok.
AllUsers enumeration denied; not a full machine inventory.

| Name | Version | Architectures |
| --- | --- | --- |
| Microsoft.VCLibs.140.00 | 14.0.33519.0 | x86, x64 |
| Microsoft.VCLibs.140.00.UWPDesktop | 14.0.33728.0 | x86, x64 |
| Microsoft.VCLibs.120.00.UWPDesktop | 12.0.40653.0 | x86, x64 |
| Microsoft.VCLibs.110.00.UWPDesktop | 11.0.61135.0 | x86, x64 |

The 140 Desktop framework is installed, not selected as a final provider.
Framework package version is not a PE file version; no ABI, import-name
coverage, intended manifest minimum, or redistribution rights were proven.
The exact hashed alias cannot be assumed satisfied by it. No change to
the framework or app-local binaries. Existing rights/provider gate remains.

## Completed RL follow-up (2026-12-26)

The owner reported PASS on Store commit
`37f31466e87b7e5d8509fdb765a222a7e90ee924` with the exact RL source
and previously verified adapter. Comparison with the later checkpoint
`68afe6b03d7b6a52e01b8abbd0aeb257581a5d9a` confirmed the two adapters,
RL diagnostic lock and probe blobs are identical.
All 19 exact wheels were obtained and installed offline using the locked
hashes in an isolated CP314.11 conventional Windows x64 venv. Reported
`pip check` PASS; the probe with `--require-candidate` passed. CSV/XLSX
five rows, fit y = 2x + 3, 25,165-byte PNG; zero SQLite import attempts
and no loaded SQLite modules. See the [sanitized owner-relayed
result](rl-sqlite-source-windows-reference.json), not the raw session file.
This supersedes only the previously indeterminate RL Windows result.

Both apps now have representative Windows source evidence supporting
analysis-time SQLite exclusions. No repeat required without changed
inputs or new evidence. Draft exclusion-only patches in
`recipe-drafts/{RegressionLab,DifferentialLab}/` are bound to exact
adapter postimages. They are not active recipes. Final candidate
CArchive/PYZ and loose/nested files must demonstrate absence of SQLite
modules and native binaries and pass installed acceptance. Do not remove
DLLs after freezing or waive security checks. No executable/MSIX built.
