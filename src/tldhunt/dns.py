"""DNS NS lookups through Cloudflare DNS-over-HTTPS."""

from __future__ import annotations

import json
import time
import urllib.parse

from . import net

DOH_URL = "https://cloudflare-dns.com/dns-query"
NS_TYPE = 2
NETWORK_FAILURE = -1


def ns(domain: str, retries: int = 4) -> tuple[int, list[str]]:
    """Return (DNS status, nameservers). Status -1 means every attempt failed."""
    url = f"{DOH_URL}?name={urllib.parse.quote(domain)}&type=NS"
    for attempt in range(retries):
        try:
            body = net.get(url, timeout=9, headers={"accept": "application/dns-json"})
            data = json.loads(body)
            servers = [
                a["data"].rstrip(".") for a in data.get("Answer", []) if a.get("type") == NS_TYPE
            ]
            return data.get("Status", NETWORK_FAILURE), servers
        except Exception:
            time.sleep(0.7 * (attempt + 1))
    return NETWORK_FAILURE, []
