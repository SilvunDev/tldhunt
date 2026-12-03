# tldhunt

[![CI](https://github.com/SilvunDev/tldhunt/actions/workflows/ci.yml/badge.svg)](https://github.com/SilvunDev/tldhunt/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

Scan a name across **every TLD** and **every ICANN public suffix** (`com`, `fr`, `com.fr`, `co.uk`...).
For each domain that exists, see who holds it, since when, and **where it redirects**.
Useful to find look-alike or defensive registrations of a brand, or to check which extensions are taken.

- Standard library only: no runtime dependency.
- Public sources only: IANA, Public Suffix List, Cloudflare DNS-over-HTTPS, registry RDAP/WHOIS.
- Table in the terminal, plus CSV and JSON export.

## Install

```bash
pipx install git+https://github.com/SilvunDev/tldhunt
```

Or from a clone: `pip install .` (Python 3.10 or newer).

## Usage

```text
tldhunt <name> [--target site.com] [--list full|fast] [--threads N] [--csv out.csv] [--json]
```

| Option | Meaning |
| --- | --- |
| `name` | Name without extension, e.g. `example`. |
| `--target SITE` | Flag domains whose final URL is `SITE` or one of its subdomains. |
| `--list full` | IANA TLDs + Public Suffix List (`com.fr`, `co.uk`...). Default. |
| `--list fast` | IANA TLDs only. |
| `--threads N` | Parallel DNS lookups (default 25). |
| `--csv FILE` | Also write the results to a CSV file. |
| `--json` | Print JSON instead of the table. |

Examples:

```bash
tldhunt example
tldhunt example --list fast
tldhunt example --target mysite.com --csv example.csv
tldhunt example --json > example.json
```

Progress and the summary go to stderr, results go to stdout, so piping works.

## Sample output

`tldhunt google --list fast --target google.com` (excerpt of a real run, columns
`expires`, `registrar` and `dns` trimmed):

```text
domain          | to_target | status | created    | holder                            | lands_on                   | http
----------------+-----------+--------+------------+-----------------------------------+----------------------------+-----
google.com      | YES       | taken  | 1997-09-15 |                                   | http://www.google.com/     | 200
google.org      |           | taken  | 1998-10-21 |                                   | https://www.google.org/    | 200
google.fr       | YES       | taken  | 2000-07-26 | Google Ireland Holdings Unlimited | http://www.google.com/     | 200
google.io       |           | taken  | 2002-10-01 | REDACTED                          | https://io.google/2026/    | 200
google.gg       | YES       | taken  | 2003-04-30 | Google LLC                        | http://www.google.com/     | 200
google.ventures |           | taken  | 2014-01-28 |                                   | https://www.gv.com/        | 200
google.ai       | YES       | taken  | 2017-12-16 | Domain Administrator / Google LLC | https://www.google.com/... | 200
```

`to_target` shows `YES` when the domain redirects to the `--target` site.
An empty `holder` usually means the registry hides it (privacy/GDPR).

## How it works

1. **Lists.** Downloads the IANA TLD list and, with `--list full`, the ICANN section of the Public Suffix List.
2. **DNS.** Looks up NS records of `name.suffix` through Cloudflare DNS-over-HTTPS. No NS record: the domain is skipped.
3. **Wildcard control.** Looks up a random label under each active suffix. If it also answers, the zone is a wildcard and is dropped.
4. **Registry data.** RDAP through the IANA bootstrap file. Registries without RDAP use a port-43 WHOIS server from a built-in table.
5. **Redirects.** Follows HTTP redirects by hand (up to 8) and records the final URL and status.
6. **Target.** With `--target`, flags every domain that lands on that site.

## Limitations

- **Domains without DNS are not detected.** A registered domain with no NS records looks free to step 2.
- **Private suffixes are not scanned.** Only the ICANN section of the Public Suffix List is used
  (so no `github.io`, `blogspot.com`...).
- **Rate limits.** Cloudflare, RDAP and WHOIS servers may throttle you. Failed DNS lookups are retried and
  listed in the summary; RDAP/WHOIS errors appear in the `status` column. Lower `--threads` if you see many.
- **Incomplete registry data.** Some registries return no holder, a different date format, or only WHOIS data that differs per TLD.
- **HTTP certificates are not verified** when following redirects: only redirect headers are read.
- Without a `--target`, a run covers about 1,400 names (`fast`) or more (`full`) and sends one DNS query per name.

## Responsible use

`tldhunt` queries public data only, but it still generates traffic towards registries and the scanned sites.
Use it on names you own, represent or have a legitimate reason to research, respect the terms of the
services involved, and follow the laws that apply to you. Registrant data returned by registries may be
personal data: do not collect, publish or reuse it for harassment, spam or any unlawful purpose.
The software is provided as is, without warranty (see [LICENSE](LICENSE)).

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md). Quick start:

```bash
pip install -e ".[dev]"
ruff check . && ruff format --check . && pytest
```

## License

[MIT](LICENSE)
