import io
import urllib.error

from tldhunt import http


class FakeOpener:
    """Scripted opener: maps URL to ('redirect', location) or ('ok', status) or ('error', code)."""

    def __init__(self, script):
        self.script = script

    def open(self, req, timeout=None):
        kind, value = self.script[req.full_url]
        if kind == "ok":
            return type("R", (), {"status": value})()
        headers = {"Location": value} if kind == "redirect" else {}
        code = 301 if kind == "redirect" else value
        raise urllib.error.HTTPError(req.full_url, code, "m", headers, io.BytesIO(b""))


def _patch(monkeypatch, script):
    monkeypatch.setattr("urllib.request.build_opener", lambda *a: FakeOpener(script))


def test_follows_redirects(monkeypatch):
    _patch(
        monkeypatch,
        {
            "http://a.org/": ("redirect", "https://www.b.com/home"),
            "https://www.b.com/home": ("redirect", "/final"),
            "https://www.b.com/final": ("ok", 200),
        },
    )
    assert http.final_url("a.org") == ("https://www.b.com/final", 200)


def test_http_error_without_redirect(monkeypatch):
    _patch(monkeypatch, {"http://a.org/": ("error", 403)})
    assert http.final_url("a.org") == ("http://a.org/", 403)


def test_redirect_loop(monkeypatch):
    _patch(monkeypatch, {"http://a.org/": ("redirect", "http://a.org/")})
    assert http.final_url("a.org")[1] == "too many redirects"


def test_points_to():
    assert http.points_to("https://www.example.com/x", "example.com")
    assert http.points_to("https://shop.example.com/", "https://www.Example.com/")
    assert not http.points_to("https://evilexample.com/", "example.com")
    assert not http.points_to("https://a.org/", "")


def test_normalize_target():
    assert http.normalize_target("https://www.Site.com/path") == "site.com"
    assert http.normalize_target("site.com/x") == "site.com"
