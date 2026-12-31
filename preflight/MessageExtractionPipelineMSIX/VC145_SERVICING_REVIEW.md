# VC145 servicing and redistribution review

Status: **REVIEW_REQUIRED**. Supplemental technical note for the MEP preflight;
see [integration checkpoint](INTEGRATION_CHECKPOINT.md) and
[product preparation](PRODUCT_PREPARATION.md). This note does not authorize
a build, a provider change, distribution, or release.

## Finding

A read-only comparison against the x64 payload extracted from Microsoft's
stable VC++ redistributable installer found that the three app-local runtime
providers (`msvcp140.dll`, `vcruntime140.dll`, `vcruntime140_1.dll`) are not
byte-identical to the corresponding candidate files. The reported extracted
file version is 14.52.37025.0, versus 14.52.37029.0 for the existing providers.
Both sets were reported to be signed. This establishes a difference, not
that either set is unsuitable, newer in servicing terms, or interchangeable.
The installer was inspected without executing it or the embedded MSI.
No provider replacement has been accepted.

## Acceptance procedure

1. Establish exact publisher-authenticated provenance, supported release
   channel, REDIST eligibility and current servicing for the selected, coherent
   x64 provider set; retain full private receipts separately.
2. Identify the minimum runtime required by all packaged native consumers.
   Microsoft's documented v14 compatibility rule requires the redistributable
   to be at least as recent as the relevant MSVC build tools. A lower file
   version must not be selected simply because its archive is stable.
3. Compare normal and delayed imports, direct exports, ordinal imports and
   forwarders for all affected consumers and cross-provider dependencies.
   A complete symbol match is necessary evidence but is not sufficient proof
   of ABI compatibility, supported servicing, or successful execution.
4. If a change is justified, use a fresh derived candidate, preserve the
   original and its ledger, keep provider bytes unmodified, and regenerate
   the final ledger and applicable notices/SBOM. Re-test on the supported
   Windows baseline with no development-runtime fallback. Do not mix provider
   sets or re-pin a dependency solely on the basis of this comparison.
5. Review the applicable license terms, REDIST list, downstream protections,
   third-party notices and delivery of source where required. Redistribution
   authorization and actual acceptance by recipients are separate from binary
   compatibility and signatures. Keep third-party open-source rights intact.

## Transferable conclusion

The same comparison method can inform other products only when their actual
runtime provenance, architecture and native requirements match. It is not a
reason to republish an unrelated product or to silently change its runtime.
A host capability query is also not a substitute for a clean, licensed guest
or physical-device acceptance test. Record those gates separately.

## References

- [Microsoft supported Visual C++ Redistributables](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist)
- [Microsoft runtime servicing FAQ](https://learn.microsoft.com/en-us/lifecycle/faq/visual-c-faq)
- [Visual Studio 2026 redistribution list](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution)
- [Visual Studio Community 2026 terms](https://visualstudio.microsoft.com/license-terms/vs2026-ga-community/)
- [WiX documented Burn extraction](https://docs.firegiant.com/wix/tools/wixexe/#wix-burn-extract-subcommand)
