from tldhunt import whois


def test_parse_free():
    assert whois.parse("No match for domain FOO.UK") == {"status": "free"}


def test_parse_registered_on_nominet_style():
    text = (
        "Domain name:\n  foo.co.uk\n"
        "Registered on: 14-Sep-1996 at 10:00:00\n"
        "Registrar:\n  Some Registrar Ltd\n"
    )
    info = whois.parse(text)
    assert info["status"] == "taken"
    assert info["created"] == "1996-09-14"
    assert info["registrar"] == "Some Registrar Ltd"


def test_parse_registered_on_value_on_next_line():
    assert whois.parse("Registered on:\n  01-Jan-2000\n")["created"] == "2000-01-01"


def test_parse_generic_fields():
    text = (
        "Creation Date: 2010-05-06T00:00:00Z\n"
        "Registrant Organization: Acme Inc\n"
        "Registrar: Reg Co\n"
    )
    info = whois.parse(text)
    assert info["created"] == "2010-05-06"
    assert info["holder"] == "Acme Inc"
    assert info["registrar"] == "Reg Co"


def test_lookup_uses_socket_and_handles_errors(monkeypatch):
    class FakeSocket:
        def __init__(self):
            self.sent = b""
            self.chunks = [b"Registrar: Reg Co\n", b""]

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def sendall(self, data):
            self.sent = data

        def recv(self, n):
            return self.chunks.pop(0)

    fake = FakeSocket()
    monkeypatch.setattr("socket.create_connection", lambda addr, timeout: fake)
    assert whois.lookup("whois.example", "foo.io")["registrar"] == "Reg Co"
    assert fake.sent == b"foo.io\r\n"

    def refuse(*a, **k):
        raise ConnectionRefusedError

    monkeypatch.setattr("socket.create_connection", refuse)
    assert whois.lookup("whois.example", "foo.io") == {
        "status": "whois error ConnectionRefusedError"
    }


import pytest  # noqa: E402


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("2026-11-08T14:04:47Z", "2026-11-08"),
        ("08th November 2026", "2026-11-08"),
        ("14-Sep-1996", "1996-09-14"),
        ("1996.09.14", "1996-09-14"),
        ("14/09/1996", "1996-09-14"),
        ("September 14, 1996", "1996-09-14"),
        ("unknown format", "unknown format"),
    ],
)
def test_normalize_date(raw, expected):
    assert whois.normalize_date(raw) == expected
