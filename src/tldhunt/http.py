"""Follow HTTP redirects by hand and report where a domain finally lands."""

from __future__ import annotations

import ssl
import urllib.error
import urllib.parse
import urllib.request

from .net import USER_AGENT

MAX_REDIRECTS = 8
REDIRECT_CODES = (301, 302, 303, 307, 308)
# Certificates are not verified on purpose: we only read redirect headers and
# send no data, and parked domains often have broken certificates.
_NO_VERIFY = ssl._create_unverified_context()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def final_url(domain: str, timeout: float = 10) -> tuple[str, int | str]:
    """Return (final URL, HTTP status or error name) for `http://domain/`."""
    url = f"http://{domain}/"
    opener = urllib.request.build_opener(
        _NoRedirect, urllib.request.HTTPSHandler(context=_NO_VERIFY)
    )
    for _ in range(MAX_REDIRECTS):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT}, method="GET")
        try:
            return url, opener.open(req, timeout=timeout).status
        except urllib.error.HTTPError as err:
            location = err.headers.get("Location")
            if err.code in REDIRECT_CODES and location:
                url = urllib.parse.urljoin(url, location)
                continue
            return url, err.code
        except Exception as err:
            return url, type(err).__name__
    return url, "too many redirects"


def host_of(url: str) -> str:
    """Hostname of `url` without a leading 'www.'."""
    host = urllib.parse.urlparse(url).hostname or ""
    return host.removeprefix("www.")


def points_to(url: str, target: str) -> bool:
    """True if `url` lands on `target` or one of its subdomains."""
    target = normalize_target(target)
    host = host_of(url)
    return bool(target) and (host == target or host.endswith("." + target))


def normalize_target(target: str) -> str:
    """Reduce 'https://www.Example.com/path' to 'example.com'."""
    target = target.strip().lower()
    if "//" in target:
        target = urllib.parse.urlparse(target).hostname or ""
    return target.split("/")[0].removeprefix("www.")
