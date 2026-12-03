import csv
import json

import pytest

from tldhunt import cli


@pytest.fixture
def fake_world(monkeypatch):
    """Two active domains: foo.org (redirects to the target) and foo.co.uk (wildcard DNS)."""
    monkeypatch.setattr("tldhunt.sources.fetch_suffixes", lambda mode: ["com", "org", "co.uk"])
    monkeypatch.setattr("tldhunt.sources.fetch_bootstrap", lambda: {"org": "https://rdap.org/"})

    def ns(domain):
        if domain == "foo.org":
            return 0, ["ns1.x.net"]
        if domain.endswith(".co.uk"):  # wildcard zone: random label also resolves
            return 0, ["ns.wild.net"]
        return 3, []

    monkeypatch.setattr("tldhunt.dns.ns", ns)
    monkeypatch.setattr(
        "tldhunt.rdap.lookup",
        lambda base, d: {"status": "taken", "created": "2001-01-01", "holder": "Acme"},
    )
    monkeypatch.setattr("tldhunt.http.final_url", lambda d: ("https://www.target.com/", 200))


def test_normalize_name():
    assert cli.normalize_name("  FooBar ") == "foobar"
    assert cli.normalize_name("bücher") == "xn--bcher-kva"
    with pytest.raises(ValueError):
        cli.normalize_name("bad name!")


def test_scan_filters_wildcards_and_flags_target(fake_world):
    rows, failed = cli.scan(
        "foo", ["com", "org", "co.uk"], {"org": "https://rdap.org/"}, 2, "target.com"
    )
    assert failed == []
    assert [r["domain"] for r in rows] == ["foo.org"]
    assert rows[0]["to_target"] == "YES"
    assert rows[0]["holder"] == "Acme"


def test_main_table_csv_and_json(fake_world, tmp_path, capsys):
    out = tmp_path / "out.csv"
    assert cli.main(["foo", "--target", "target.com", "--csv", str(out)]) == 0
    captured = capsys.readouterr()
    assert "foo.org" in captured.out
    assert "YES" in captured.out
    assert "1 active domains" in captured.err
    with out.open(encoding="utf-8-sig", newline="") as f:
        assert list(csv.DictReader(f))[0]["domain"] == "foo.org"

    assert cli.main(["foo", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["domain"] == "foo.org"


def test_main_rejects_invalid_name(capsys):
    assert cli.main(["bad name"]) == 2
    assert "invalid name" in capsys.readouterr().err


def test_main_reports_download_failure(monkeypatch, capsys):
    def boom(mode):
        raise OSError("offline")

    monkeypatch.setattr("tldhunt.sources.fetch_suffixes", boom)
    assert cli.main(["foo"]) == 1
    assert "cannot download" in capsys.readouterr().err
