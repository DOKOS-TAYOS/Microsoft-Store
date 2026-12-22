# Historical r168 current-host System32 provider diagnostic

A narrowly scoped, non-equivalent follow-up to the r170 provider scope and the successful r168 diagnostic. The immutable compact roster was derived from the exact retained **text-only** r168 archive (artifact 17486751344), joining actual historical graph identity, inventory and projected full file ledger using the integrated r170 verifier. Its 1,293 external name/symbol pairs comprise 1,267 named direct System32 pairs across 40 DLL names, five Common Controls activation-context pairs (including ordinals) and 21 optional TBB pairs. The latter two groups remain explicitly pending; the 3,573 packaged-basename pairs are separate and not probed. The roster and offline derivation record pin the source inputs and exact release-module bytes.

This workflow runs the portable guards and one fresh isolated native AMD64 Windows 10.0.26100 host process. It loads only allowlisted System32 DLLs or API-set contracts, checks actual module identities and direct export owners in System32, and records the native OS build and servicing revision. All 1,267 pairs are attempted and individual results retained. Failures are not silently accepted. It uses the existing restricted resolver but **does not call** the final-candidate `run_windows_probe` or relax its requirements for an actual frozen tree.

No original r168 binary was retained from its CI; this is a check of **the historical import roster against the current host**, not of the current application, package, transitive or dynamic loads, all packaged providers, activation context, optional backend, minimum Windows 19041, or installed acceptance. No app/frozen PE is loaded, no rebuild, MSIX, installation, real device access, production choice or rights decision. The only CI artifact is the JSON report; do not rerun equivalent successful diagnostics.

Offline derivation (requires the exact privately retained archive and trusted release modules):
```
python -I preflight/TransToolsSystemProviders/derive_historical_roster.py --release-modules release/TransTools --artifact <exact-r168-text.zip> --output <new-roster.json>
```
