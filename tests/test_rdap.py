import io
import json
import urllib.error

from tldhunt import rdap

DOMAIN = {
    "events": [
        {"eventAction": "registration", "eventDate": "2001-02-03T00:00:00Z"},
        {"eventAction": "expiration", "eventDate": "2030-02-03T00:00:00Z"},
    ],
    "entities": [
        {"roles": ["registrar"], "vcardArray": ["vcard", [["fn", {}, "text", "Some Registrar"]]]},
        {"roles": ["registrant"], "vcardArray": ["vcard", [["org", {}, "text", "Acme Inc"]]]},
    ],
}


def test_vcard_ignores_truncated_items():
    entity = {"vcardArray": ["vcard", [["fn"], ["fn", {}], ["fn", {}, "text", "Alex Martin"]]]}
    assert rdap.vcard(entity) == "Alex Martin"
    assert rdap.vcard(None) == ""
    assert rdap.vcard({}) == ""


def test_lookup_taken(monkeypatch):
    seen = []
    monkeypatch.setattr(
        "tldhunt.net.get", lambda url, *a, **k: seen.append(url) or json.dumps(DOMAIN)
    )
    info = rdap.lookup("https://rdap.example/", "foo.org")
    assert seen == ["https://rdap.example/domain/foo.org"]
    assert info == {
        "status": "taken",
        "created": "2001-02-03",
        "expires": "2030-02-03",
        "registrar": "Some Registrar",
        "holder": "Acme Inc",
    }


def _http_error(code):
    return urllib.error.HTTPError("u", code, "m", {}, io.BytesIO(b""))


def test_lookup_404_is_free(monkeypatch):
    def raise_404(*a, **k):
        raise _http_error(404)

    monkeypatch.setattr("tldhunt.net.get", raise_404)
    assert rdap.lookup("https://r/", "foo.org") == {"status": "free"}


def test_lookup_other_errors(monkeypatch):
    def raise_429(*a, **k):
        raise _http_error(429)

    monkeypatch.setattr("tldhunt.net.get", raise_429)
    assert rdap.lookup("https://r/", "foo.org") == {"status": "rdap 429"}

    def raise_timeout(*a, **k):
        raise TimeoutError

    monkeypatch.setattr("tldhunt.net.get", raise_timeout)
    assert rdap.lookup("https://r/", "foo.org") == {"status": "rdap error TimeoutError"}
