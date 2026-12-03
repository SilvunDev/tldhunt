"""Command-line interface and scan orchestration."""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor

from . import __version__, dns, http, rdap, sources, whois

WILDCARD_PREFIX = "zqxjk83hdw7"
LABEL_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")
HTTP_WORKERS = 8
CELL_WIDTH = 40


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tldhunt",
        description="Scan a name across every TLD and ICANN public suffix.",
    )
    p.add_argument("name", help="name without extension, e.g. example")
    p.add_argument("--target", help="flag domains that redirect to this site, e.g. site.com")
    p.add_argument(
        "--list",
        choices=["full", "fast"],
        default="full",
        help="full = IANA TLDs + Public Suffix List (com.fr, co.uk...), fast = IANA TLDs only",
    )
    p.add_argument("--threads", type=int, default=25, help="parallel DNS lookups (default: 25)")
    p.add_argument("--csv", metavar="FILE", help="also write results to a CSV file")
    p.add_argument("--json", action="store_true", help="print JSON instead of a table")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def normalize_name(raw: str) -> str:
    """Lowercase, IDNA-encode and validate the label to scan."""
    name = raw.lower().strip()
    if not name.isascii():
        name = name.encode("idna").decode()
    if not LABEL_RE.match(name):
        raise ValueError(f"invalid name: {raw!r} (use letters, digits and hyphens only)")
    return name


def detail(domain: str, suffix: str, nameservers: list[str], boot: dict[str, str]) -> dict:
    """Registry data (RDAP, else WHOIS) plus the HTTP landing page of one domain."""
    root = suffix.split(".")[-1]
    if root in boot:
        info = rdap.lookup(boot[root], domain)
    elif root in whois.SERVERS:
        info = whois.lookup(whois.SERVERS[root], domain)
    else:
        info = {"status": "taken (registry silent)"}
    url, code = http.final_url(domain)
    return {"domain": domain, **info, "dns": ", ".join(nameservers), "lands_on": url, "http": code}


def scan(name: str, suffixes: list[str], boot: dict[str, str], threads: int, target: str = ""):
    """Run the whole pipeline. Returns (rows, suffixes whose DNS lookup failed)."""
    with ThreadPoolExecutor(threads) as pool:
        results = dict(
            zip(suffixes, pool.map(lambda s: dns.ns(f"{name}.{s}"), suffixes), strict=True)
        )
    active = [s for s, (_, servers) in results.items() if servers]
    failed = [s for s, (status, _) in results.items() if status == dns.NETWORK_FAILURE]

    # Wildcard control: a random label must not have NS records.
    with ThreadPoolExecutor(threads) as pool:
        wild = dict(
            zip(
                active,
                pool.map(lambda s: dns.ns(f"{WILDCARD_PREFIX}{name}.{s}")[1], active),
                strict=True,
            )
        )
    active = [s for s in active if not wild[s]]

    with ThreadPoolExecutor(min(threads, HTTP_WORKERS)) as pool:
        rows = list(pool.map(lambda s: detail(f"{name}.{s}", s, results[s][1], boot), active))
    for row in rows:
        row["to_target"] = "YES" if target and http.points_to(row["lands_on"], target) else ""
    return rows, failed


def columns(with_target: bool) -> list[str]:
    cols = [
        "domain",
        "status",
        "created",
        "expires",
        "holder",
        "registrar",
        "lands_on",
        "http",
        "dns",
    ]
    if with_target:
        cols.insert(1, "to_target")
    return cols


def render_table(rows: list[dict], cols: list[str]) -> str:
    cols = [c for c in cols if c != "dns"]
    cells = [[_clip(str(r.get(c, ""))) for c in cols] for r in rows]
    widths = [max(len(c), *(len(row[i]) for row in cells)) for i, c in enumerate(cols)]
    lines = [" | ".join(c.ljust(w) for c, w in zip(cols, widths, strict=True))]
    lines.append("-+-".join("-" * w for w in widths))
    lines += [" | ".join(v.ljust(w) for v, w in zip(row, widths, strict=True)) for row in cells]
    return "\n".join(line.rstrip() for line in lines)


def _clip(text: str) -> str:
    return text if len(text) <= CELL_WIDTH else text[: CELL_WIDTH - 1] + "…"


def write_csv(path: str, rows: list[dict], cols: list[str]) -> None:
    # utf-8-sig so Excel opens accented characters correctly.
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, cols, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    try:
        name = normalize_name(args.name)
    except ValueError as err:
        print(f"tldhunt: {err}", file=sys.stderr)
        return 2
    if args.threads < 1:
        print("tldhunt: --threads must be at least 1", file=sys.stderr)
        return 2

    try:
        suffixes = sources.fetch_suffixes(args.list)
        boot = sources.fetch_bootstrap()
    except OSError as err:
        print(f"tldhunt: cannot download the TLD lists: {err}", file=sys.stderr)
        return 1
    print(f"Testing {len(suffixes)} extensions for '{name}'...", file=sys.stderr)

    target = http.normalize_target(args.target or "")
    rows, failed = scan(name, suffixes, boot, args.threads, target)
    cols = columns(bool(target))

    if args.csv:
        write_csv(args.csv, rows, cols)
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    elif rows:
        print(render_table(rows, cols))
    summary = f"\n{len(rows)} active domains. Network failures: {', '.join(failed) or 'none'}."
    if args.csv:
        summary += f" CSV: {args.csv}"
    print(summary, file=sys.stderr)
    return 0
