"""Public data sources: IANA TLD list, IANA RDAP bootstrap, Public Suffix List."""

from __future__ import annotations

import json

from . import net

IANA_TLDS_URL = "https://data.iana.org/TLD/tlds-alpha-by-domain.txt"
IANA_RDAP_URL = "https://data.iana.org/rdap/dns.json"
PSL_URL = "https://publicsuffix.org/list/public_suffix_list.dat"
PSL_ICANN_END = "===END ICANN DOMAINS==="

# Registries missing from the IANA bootstrap that still run a public RDAP server.
RDAP_FALLBACK = {"fr": "https://rdap.nic.fr/"}


def parse_tlds(text: str) -> list[str]:
    """Parse the IANA TLD list (comments start with '#')."""
    lines = (line.strip() for line in text.splitlines())
    return [line.lower() for line in lines if line and not line.startswith("#")]


def parse_bootstrap(data: dict) -> dict[str, str]:
    """Map each TLD to its RDAP base URL from the IANA bootstrap document."""
    boot: dict[str, str] = {}
    for tlds, urls in data.get("services", []):
        for tld in tlds:
            boot[tld.lower()] = urls[0]
    for tld, url in RDAP_FALLBACK.items():
        boot.setdefault(tld, url)
    return boot


def parse_psl(text: str) -> list[str]:
    """Return ICANN public suffixes (e.g. com.fr, co.uk) as ASCII/punycode.

    The private section and wildcard/exception rules are skipped.
    """
    icann = text.split(PSL_ICANN_END)[0]
    suffixes = []
    for raw in icann.splitlines():
        line = raw.strip().lower()
        if not line or line.startswith(("//", "*", "!")):
            continue
        suffixes.append(line if line.isascii() else line.encode("idna").decode())
    return suffixes


def fetch_tlds() -> list[str]:
    return parse_tlds(net.get(IANA_TLDS_URL))


def fetch_bootstrap() -> dict[str, str]:
    return parse_bootstrap(json.loads(net.get(IANA_RDAP_URL)))


def fetch_suffixes(mode: str = "full") -> list[str]:
    """Return the suffixes to scan: `fast` = IANA TLDs only, `full` = TLDs + PSL."""
    tlds = fetch_tlds()
    if mode == "fast":
        return tlds
    return list(dict.fromkeys(tlds + parse_psl(net.get(PSL_URL))))
