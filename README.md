# Microsoft Store applications by Alejandro Mata Ali

A shared catalogue and support hub for free scientific Windows applications by [Alejandro Mata Ali (DOKOS-TAYOS)](https://github.com/DOKOS-TAYOS).

## Applications

| Application | Description | Public source code | Microsoft Store |
| --- | --- | --- | --- |
| RegressionLab | Curve fitting, experimental data analysis and plotting. | [RegressionLab](https://github.com/DOKOS-TAYOS/RegressionLab) | [Microsoft Store](https://apps.microsoft.com/detail/9MWSB69HRS4R?gl=ES&hl=es-ES) |
| DifferentialLab | Numerical differential equation solving and visualization. | [DifferentialLab](https://github.com/DOKOS-TAYOS/DifferentialLab) | [Microsoft Store](https://apps.microsoft.com/detail/9NMFN3JQW7N9?gl=ES&hl=es-ES) |

Both Microsoft Store editions were publicly released in Spain on 2026-12-15, free of charge and without paid features or subscriptions. The public source projects remain available under their respective licenses. This repository provides distribution information, support and reproducible Store build adaptations. The full scientific source remains in the original projects.

## Choose your workflow

### Users of the original applications

The original scientific source and usage documentation remain in their respective
repositories: [RegressionLab documentation](https://github.com/DOKOS-TAYOS/RegressionLab#readme)
and [DifferentialLab documentation](https://github.com/DOKOS-TAYOS/DifferentialLab#readme).
Source installation and Store installation are different distribution paths.
RegressionLab also retains its original standalone and Streamlit web entry points.

### Store users and authorized private testers

Use the Microsoft Store links in the application catalogue for the reported
public releases in Spain. Check the release checkpoint for availability and
remaining verification limits. For private testing, use the publisher's
authorized distribution instructions and test account.

The last recorded publicly released versions were RegressionLab 1.1.5.0
and DifferentialLab 1.0.2.0. Separately, the publisher has privately tested
RegressionLab 1.2.0.0 and DifferentialLab 1.1.1.0; these updates are not
publicly released. DifferentialLab retains scientific-source version 1.1.0
(including the in-app version label). Check your actual installed version
in Windows Settings or the application's version information before reporting
a problem. Use [Support](SUPPORT.md) with a minimal synthetic example; do not
upload private datasets or identifying logs.

DifferentialLab MP4 export is optional and requires a separately installed
FFmpeg executable available on the system PATH. It is not bundled with
the Store edition. Without it, MP4 export is unavailable; ordinary solving,
visualization, and other export options do not require FFmpeg.

### Maintainers

Start with the build guide, release checkpoint and acceptance guide below.
Build validation, certification, authorization and actual distribution are
separate states. Do not rebuild or publish solely because this README changes.

## Build infrastructure

See [BUILD.md](BUILD.md) for pinned source reconstruction, shared Windows build orchestration and outstanding release gates. Both first submissions were certified and privately released on 2026-12-12. The publisher reports updated private Store versions RegressionLab 1.1.5.0 and DifferentialLab 1.0.2.0, installed on 2026-12-13. Representative numerical, restart, preference-protection and main-menu scaling checks passed within the documented scope. The validated source recipes are integrated into main. Both public-availability updates passed certification and are reported live in Submission 3 as of 2026-12-15. RegressionLab 1.1.5.0 x64 was confirmed in the published submission; DifferentialLab retains the certified 1.0.2.0 x64 candidate, although its live package detail was not rechecked. Public listing access without sign-in was verified in the publisher's report; search indexing and acquisition by an account outside the private test group remain unverified. See the current checkpoint for evidence, licensing considerations and test limitations.

For maintainers and AI agents, start with [AGENTS.md](AGENTS.md), the [Store release playbook](docs/STORE_RELEASE_PLAYBOOK.md), the [new-application and Partner Center guide](docs/PARTNER_CENTER_GUIDE.md), the [current release checkpoint](docs/RELEASE_STATUS.md), and the [installed-package acceptance guide](docs/FUNCTIONAL_ACCEPTANCE.md). These document reusable decisions, actual evidence, open questions and next steps; a checkpoint may describe work on an unmerged PR.

## Release compliance

See [Security maintenance and compliance worklist](docs/SECURITY_MAINTENANCE.md) for ongoing advisory surveillance, exact inventory gaps and prioritized follow-up. Report vulnerabilities via [SECURITY.md](SECURITY.md).

Each Store publication or update must pass the [release license checklist](RELEASE_LICENSE_CHECKLIST.md), including inspection of the actual distributed packages.

## Support

Use the [issue tracker](https://github.com/DOKOS-TAYOS/Microsoft-Store/issues/new/choose) for installation problems, bug reports and feature requests related to the Microsoft Store editions. Include the application name, version and a reproducible example. See [SUPPORT.md](SUPPORT.md) before sharing any files.

## Privacy

See the [privacy policy index](privacy/README.md) for the status of each Windows edition's privacy notice.

## More projects and educational resources

- [GitHub profile and other software](https://github.com/DOKOS-TAYOS)
- [When Physics on YouTube](https://www.youtube.com/@whenphysics)
- [Developer links](https://linktr.ee/Dokos_Tayos)

This is an independent developer support repository, not a Microsoft service.
