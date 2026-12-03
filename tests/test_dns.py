import json

from tldhunt import dns


def test_ns_returns_nameservers(monkeypatch):
    body = {
        "Status": 0,
        "Answer": [{"type": 2, "data": "ns1.example.net."}, {"type": 1, "data": "x"}],
    }
    monkeypatch.setattr("tldhunt.net.get", lambda *a, **k: json.dumps(body))
    assert dns.ns("a.com") == (0, ["ns1.example.net"])


def test_ns_nxdomain(monkeypatch):
    monkeypatch.setattr("tldhunt.net.get", lambda *a, **k: json.dumps({"Status": 3}))
    assert dns.ns("a.com") == (3, [])


def test_ns_network_failure_after_retries(monkeypatch):
    calls = []

    def boom(*a, **k):
        calls.append(1)
        raise OSError("down")

    monkeypatch.setattr("tldhunt.net.get", boom)
    assert dns.ns("a.com", retries=3) == (-1, [])
    assert len(calls) == 3
