"""Tiny HTTPS GET helper shared by the other modules."""

from __future__ import annotations

import ssl
import urllib.request

from . import __version__

USER_AGENT = f"tldhunt/{__version__} (+https://github.com/SilvunDev/tldhunt)"
SSL_CONTEXT = ssl.create_default_context()


def get(url: str, timeout: float = 12, headers: dict[str, str] | None = None) -> str:
    """Fetch `url` and return the body decoded as UTF-8 (invalid bytes replaced)."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout, context=SSL_CONTEXT) as resp:
        return resp.read().decode("utf-8", "replace")
