# Recipient licensing: public reference notes

2026-12-29. Maintainer reference only; not customer license terms, a source offer or approval to distribute any package. The project-specific review remains a separate release gate.

- [Visual Studio 2026 redistribution list](https://learn.microsoft.com/en-us/visualstudio/releases/2026/redistribution): verify that proposed unmodified runtime files are eligible under the applicable licensed Visual Studio edition; debug-only files are excluded. Compare actual file identities with the eligible origin rather than assuming eligibility from filenames.
- [Windows app process and packaging](https://learn.microsoft.com/en-us/windows/apps/get-started/intro-pack-dep-proc) distinguishes Win32 desktop app configurations from the Desktop Bridge container route addressed by the [Desktop Bridge C++ framework guidance](https://learn.microsoft.com/en-us/troubleshoot/developer/visualstudio/cpp/libraries/c-runtime-packages-desktop-bridge). Assess the actual package type and applicable requirements before choosing a runtime deployment mechanism; neither page independently grants redistribution approval.
- The [public App Developer Agreement](https://learn.microsoft.com/en-us/legal/windows/agreements/app-developer-agreement) assigns the publisher responsibility for third-party license compliance and permits publisher terms or a link through listing materials, subject to applicable customer usage rights. The [MSIX listing guide](https://learn.microsoft.com/en-us/windows/apps/publish/publish-your-app/msix/add-additional-information) describes URL and plain-text additional-license presentation. Verify actual delivery and effective terms; do not extend Microsoft-only conditions to independently licensed open-source software.
- The [LGPLv3 text](https://opensource.org/license/lgpl-3-0) distinguishes the applicable source/application-code recombination option from a suitable shared-library mechanism and addresses installation information when required. An engineering test is evidence for a technical route, not a license decision.
- [MPL 2.0 sections 3.1–3.4](https://www.mozilla.org/en-US/MPL/2.0/) address corresponding covered source access and preservation of notices. Verify the source form corresponding to the actual covered software and make access instructions effective for recipients.

## Maintenance continuity

Use the existing [TNE/TransTools notice-material review](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/192#issuecomment-8166448874) and [TransTools technical checkpoint](https://github.com/DOKOS-TAYOS/Microsoft-Store/pull/192#issuecomment-8197886713) for the documented project scope and limitations. Keep TNE first and TransTools independent. Do not equate already recorded diagnostics with legal sufficiency. Preserve the existing versioned material identity records and provide effective recipient access only through the separately reviewed and approved delivery channel.

A final release review must distinguish component identity, technical compatibility, applicable license conditions, notice/source delivery, and authorization. Keep the prior scoped Pillow payload assessment and separate source security gates unchanged. No release, tag, or package publication is authorized by these notes.

## Step 115 scoped follow-up

- [Zstandard threading attribution and material availability](ZSTANDARD-THREADING-REVIEW.md): exact source-only supplement, absent attribution confirmed in existing candidates; no redistribution clearance.
- [OpenBLAS runtime license evidence](../OPENBLAS_RUNTIME_LICENSE_REVIEW.md): scoped GCC, MinGW and winpthreads source review, independently integrated in #201.
