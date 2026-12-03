from tldhunt import sources

TLDS = "# Version 2026, Last Updated\nCOM\nFR\nORG\n"
PSL = """// comment
com
uk
co.uk
*.ck
!www.ck
bücher.de
// ===BEGIN PRIVATE DOMAINS===
===END ICANN DOMAINS===
github.io
"""


def test_parse_tlds():
    assert sources.parse_tlds(TLDS) == ["com", "fr", "org"]


def test_parse_bootstrap_adds_fr_fallback():
    data = {"services": [[["com", "NET"], ["https://rdap.verisign.com/com/v1/"]]]}
    boot = sources.parse_bootstrap(data)
    assert boot["com"] == "https://rdap.verisign.com/com/v1/"
    assert boot["net"] == "https://rdap.verisign.com/com/v1/"
    assert boot["fr"] == "https://rdap.nic.fr/"


def test_parse_psl_skips_rules_and_private_section():
    assert sources.parse_psl(PSL) == ["com", "uk", "co.uk", "xn--bcher-kva.de"]


def test_fetch_suffixes_fast_and_full(monkeypatch):
    pages = {sources.IANA_TLDS_URL: TLDS, sources.PSL_URL: PSL}
    monkeypatch.setattr("tldhunt.net.get", lambda url, *a, **k: pages[url])
    assert sources.fetch_suffixes("fast") == ["com", "fr", "org"]
    full = sources.fetch_suffixes("full")
    assert full[:3] == ["com", "fr", "org"]
    assert "co.uk" in full
    assert len(full) == len(set(full))
