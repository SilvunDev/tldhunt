# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-03

### Added

- Initial release.
- Scan a name across every IANA TLD and every ICANN public suffix (Public Suffix List).
- DNS NS lookups through Cloudflare DNS-over-HTTPS, with a wildcard control.
- Registry data through RDAP (IANA bootstrap) with a port-43 WHOIS fallback.
- HTTP redirect following and `--target` flagging.
- Table output, `--csv` export and `--json` output.
- `--list fast|full` and `--threads` options.

[Unreleased]: https://github.com/SilvunDev/tldhunt/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/SilvunDev/tldhunt/releases/tag/v0.1.0
