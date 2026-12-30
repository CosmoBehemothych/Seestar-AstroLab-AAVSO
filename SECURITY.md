# Security Policy

## Supported Versions

Use the current supported release and its matching installer/source checksums from the official GitHub release page. Security fixes are issued through the project's authorized releases.

## Reporting a Vulnerability

If you discover a security issue, unexpected network behavior, or a data-integrity flaw:

1. **Email privately:** [CosmoBehemothych@gmail.com](mailto:CosmoBehemothych@gmail.com) with subject `[SECURITY] Seestar AstroLab AAVSO`.
2. **Or use GitHub Security Advisories:** open a private report via the repository's **Security → Advisories** tab.

Please include steps to reproduce and the affected version. You can expect an acknowledgment within **72 hours** and a coordinated fix in the next patch release.

## Verifying source and builds

Follow [BUILD.md](BUILD.md) and [VERIFY.txt](VERIFY.txt). The local build script
has no GitHub write permissions, release publication or automatic signing.
Its installer checksum confirms exact-file consistency, not publisher identity.
An unsigned installer requires independent validation before distribution.

## Credential handling

Native desktop stores AAVSO credentials using Windows user-scoped DPAPI.
Where secure persistence is unavailable, the credential is memory-only.
Credentials are not written into the JavaScript settings mirror or diagnostic
reports. Loopback RPC is disabled by default and requires explicit opt-in via
`ASTROLAB_ENABLE_LOOPBACK_RPC=1`, a random token and local endpoint checks.
Native authenticated requests use HTTPS certificate validation and deny
cross-host redirects. Review logs before sharing: diagnostic data can include
observational metadata, local paths and relative timing.

## Privacy & Network Scope

Seestar AstroLab AAVSO does not implement analytics telemetry or upload FITS images. Astronomy and weather queries do send target names or coordinates to external services; authenticated read requests also send the corresponding API credential. Export is local and is not a WebObs submission. Typical endpoints include:

- **AAVSO** (`aavso.org`) — VSX, VSP comparison star charts, AID light curves, urgent target alerts
- **CDS SIMBAD** (`simbad.cds.unistra.fr`) — canonical star names and J2000.0 coordinates
- **Open-Meteo** (`open-meteo.com`) & **USNO** (`aa.usno.navy.mil`) — local sky clarity and Moon phase
- **GitHub Releases API** (`api.github.com`) — one-time startup version check (no auto-download)
