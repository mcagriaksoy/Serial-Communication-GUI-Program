# Code Signing Policy

This policy documents how **AFCOM** intends to sign Windows release binaries
using free code signing provided by [SignPath.io](https://signpath.io/), with a
certificate issued by the [SignPath Foundation](https://signpath.org/).

## Project Roles

- **Author & Maintainer / Approver / Reviewer:** Mehmet Cagri Aksoy ([@mcagriaksoy](https://github.com/mcagriaksoy))
- Changes to release workflows, signing configuration, or policy documents require review and approval by a maintainer.

## Build & Signing Process

- All signed binaries are built exclusively from source code in this repository via GitHub Actions ([`.github/workflows/release.yml`](.github/workflows/release.yml)).
- Releases are triggered only by version tags (`v*`) matching `APP_VERSION` in `src/constants.py` on the `main` / `master` branch.
- Every release artifact is accompanied by a GitHub build-provenance attestation.
- Signing requests are manually approved by a maintainer before distribution.

## Privacy & Security

- AFCOM operates strictly locally on the user's machine.
- It does not collect telemetry, track users, or transmit serial port data over the network.
- Network requests occur only when the user explicitly clicks **Help → Check for Updates** (GitHub Tags API) or opens external project/support links.
- Security vulnerabilities should be reported privately as described in [`SECURITY.md`](SECURITY.md).
