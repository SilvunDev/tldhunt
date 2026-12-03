"""RDAP domain lookups."""

from __future__ import annotations

import json
import urllib.error

from . import net


def vcard(entity: dict | None) -> str:
    """Extract the `fn` and `org` values of an RDAP entity's vCard."""
    if not entity:
        return ""
    out = []
    for item in (entity.get("vcardArray") or [None, []])[1]:
        # Some registries return truncated vCard items: check the length first.
        if len(item) > 3 and item[0] in ("fn", "org") and item[3]:
            out.append(str(item[3]))
    return " / ".join(out)


def _entity_with_role(entities: list[dict], role: str) -> dict | None:
    return next((e for e in entities if role in e.get("roles", [])), None)


def parse(data: dict) -> dict[str, str]:
    """Turn an RDAP domain object into our flat record."""
    events = {e["eventAction"]: e["eventDate"][:10] for e in data.get("events", [])}
    entities = data.get("entities", [])
    return {
        "status": "taken",
        "created": events.get("registration", ""),
        "expires": events.get("expiration", ""),
        "registrar": vcard(_entity_with_role(entities, "registrar")),
        "holder": vcard(_entity_with_role(entities, "registrant")),
    }


def lookup(base_url: str, domain: str) -> dict[str, str]:
    """Query an RDAP server. A 404 means the domain is free."""
    try:
        data = json.loads(net.get(base_url.rstrip("/") + "/domain/" + domain, timeout=15))
    except urllib.error.HTTPError as err:
        return {"status": "free" if err.code == 404 else f"rdap {err.code}"}
    except Exception as err:
        return {"status": f"rdap error {type(err).__name__}"}
    return parse(data)
