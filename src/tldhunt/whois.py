"""Port-43 WHOIS fallback for registries without RDAP."""

from __future__ import annotations

import re
import socket

# TLDs without RDAP: their port-43 WHOIS server.
SERVERS = {
    "gg": "whois.gg",
    "je": "whois.je",
    "io": "whois.nic.io",
    "co": "whois.registry.co",
    "eu": "whois.eu",
    "me": "whois.nic.me",
    "us": "whois.nic.us",
    "de": "whois.denic.de",
    "be": "whois.dns.be",
    "ch": "whois.nic.ch",
    "li": "whois.nic.ch",
    "it": "whois.nic.it",
    "es": "whois.nic.es",
    "pt": "whois.dns.pt",
    "lu": "whois.dns.lu",
    "ae": "whois.aeda.net.ae",
    "uk": "whois.nic.uk",
    "nl": "whois.domain-registry.nl",
    "ca": "whois.cira.ca",
}

FREE_MARKERS = (
    "not found",
    "no match",
    "no data found",
    "does not exist",
    "status: available",
    "status: free",
)
CREATED_KEYS = ("creation date", "created", "registered on", "registration date")
HOLDER_KEYS = ("registrant:", "registrant organization", "registrant name")


_MONTHS = {
    m: i
    for i, m in enumerate(
        ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"), 1
    )
}


def normalize_date(raw: str) -> str:
    """Turn the many WHOIS date styles into YYYY-MM-DD; return `raw` if unknown.

    Handles "2026-11-08T14:04:47Z", "08th November 2026", "14-Sep-1996",
    "1996.09.14", "14/09/1996" (day first) and "September 14 1996".
    """
    s = raw.strip()
    m = re.match(r"(\d{4})[-./](\d{1,2})[-./](\d{1,2})", s)
    if m:
        y, mo, d = m.groups()
        return f"{int(y):04d}-{int(mo):02d}-{int(d):02d}"
    m = re.match(r"(\d{1,2})[-./](\d{1,2})[-./](\d{4})\b", s)
    if m:
        d, mo, y = m.groups()
        return f"{int(y):04d}-{int(mo):02d}-{int(d):02d}"
    m = re.match(r"(\d{1,2})(?:st|nd|rd|th)?[\s-]+([A-Za-z]{3})[A-Za-z]*\.?[\s-]+(\d{4})", s)
    if m and m.group(2).lower() in _MONTHS:
        d, mo, y = m.groups()
        return f"{int(y):04d}-{_MONTHS[mo.lower()]:02d}-{int(d):02d}"
    m = re.match(r"([A-Za-z]{3})[A-Za-z]*\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", s)
    if m and m.group(1).lower() in _MONTHS:
        mo, d, y = m.groups()
        return f"{int(y):04d}-{_MONTHS[mo.lower()]:02d}-{int(d):02d}"
    return s


def _value(line: str, next_line: str) -> str:
    """Value after the first ':' of `line`, or the next line when it is empty."""
    value = line.split(":", 1)[1].strip() if ":" in line else ""
    return value or next_line


def parse(text: str) -> dict[str, str]:
    """Extract state, creation date, holder and registrar from a WHOIS answer."""
    low = text.lower()
    if any(marker in low for marker in FREE_MARKERS):
        return {"status": "free"}
    info = {"status": "taken"}
    lines = [line.strip() for line in text.splitlines()]
    for i, line in enumerate(lines):
        lower = line.lower()
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if not info.get("created") and lower.startswith(CREATED_KEYS):
            if lower.startswith("registered on"):
                # Nominet style: "Registered on: 14-Sep-1996" (optionally "... at 10:00").
                rest = line[len("registered on") :].lstrip(": ").split(" at ")[0].strip()
                raw = rest or nxt
            else:
                raw = _value(line, nxt)
            info["created"] = normalize_date(raw)
        if not info.get("holder") and lower.startswith(HOLDER_KEYS):
            info["holder"] = _value(line, nxt)
        if not info.get("registrar") and lower.startswith("registrar:"):
            info["registrar"] = _value(line, nxt)
    return info


def lookup(server: str, domain: str) -> dict[str, str]:
    """Query a WHOIS server on port 43."""
    try:
        with socket.create_connection((server, 43), timeout=12) as sock:
            sock.sendall((domain + "\r\n").encode())
            buf = b""
            while chunk := sock.recv(4096):
                buf += chunk
    except Exception as err:
        return {"status": f"whois error {type(err).__name__}"}
    return parse(buf.decode("utf-8", "replace"))
