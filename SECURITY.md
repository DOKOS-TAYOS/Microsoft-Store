# Security policy

This hub coordinates vulnerability handling for Microsoft Store editions and their distribution infrastructure. The original source repositories remain the canonical scientific/application projects. Archival of source code does not mean that a published Store package is automatically safe or that it receives upstream dependency fixes.

## Report privately

For suspected vulnerabilities use GitHub private vulnerability reporting if available, or contact the maintainer privately using the email in the relevant [privacy policy](privacy/README.md). Do not publish exploit details, credentials, personal datasets, model inputs, or identifying logs in public issues. Include the affected app, exact installed version and architecture, observed impact, and a minimal synthetic example. For ordinary non-security problems see [SUPPORT.md](SUPPORT.md).

The published versions recorded in [the release checkpoint](docs/RELEASE_STATUS.md) and reviewed distribution candidates are tracked separately in [the maintenance ledger](docs/SECURITY_MAINTENANCE.md). Support is best-effort; do not infer a promised patch deadline or support end date. The maintainer will assess applicable vulnerability and incident-reporting obligations for each case. A disclosed vulnerability, advisory version match, confirmed reachable defect and an actual incident are different states.

## Maintenance

The [surveillance workflow](.github/workflows/store-security-monitor.yml) queries public advisory metadata against explicit version records without installing dependencies, executing application code, or rebuilding any package. Findings require review; they never authorize automatic dependency replacement, alert dismissal or distribution. Do not send private evidence to this public repository. See the [security maintenance worklist](docs/SECURITY_MAINTENANCE.md) for coverage and remaining gates.
