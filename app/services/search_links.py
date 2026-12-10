"""Ready-made search links for a filter, opened in the user's own browser.

ingatlan.com and jofogas.hu block automated visitors (Cloudflare / AWS WAF), so the
bot often cannot read listings itself. A link to the site's own search page with
the filter applied always works for a person: one tap shows the matching flats.

URL formats (taken from the sites' own search pages):
  ingatlan.com: /lista/kiado+lakas+havi-130-170-ezer-Ft+ii-ker+ix-ker   (price in thousand HUF)
                /lista/kiado+lakas+budapest                             (no district chosen)
  alberlet.hu:  /kiado-alberlet?ingatlan-tipus=lakas&megye=budapest&berleti-dij=200-300-ezer-ft&szoba=2-&meret=40-70-m2
  jofogas:      /budapest/ii-kerulet/lakas?st=u                         (one district per page)
                /budapest/lakas?st=u                                    (whole city)
Rooms, size, furniture and pets are not put into the links: the sites' parameters
for them are not confirmed, and a wrong one could break the page. The user narrows
those on the site itself.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from app.db.models import Filter
from app.parsers.common import ROMAN_BY_NUM
from app.services.currency import to_huf

ALBERLET = "https://www.alberlet.hu/kiado-alberlet?ingatlan-tipus=lakas&megye=budapest"
INGATLAN = "https://ingatlan.com/lista/"
JOFOGAS = "https://ingatlan.jofogas.hu/budapest/"
#: above this many districts one whole-city jofogas link is clearer than many links
JOFOGAS_MAX_DISTRICT_LINKS = 6
#: upper bound used when only a minimum price is set (thousand HUF)
NO_MAX_THOUSANDS = 50_000


@dataclass
class SearchLink:
    site: str
    label: str  # district part of the label, "" for the whole city
    url: str


def _districts(f: Filter) -> list[int]:
    return sorted(d for d in (f.districts or []) if d in ROMAN_BY_NUM)


def _price_thousands(f: Filter) -> tuple[int, int] | None:
    if f.price_min is None and f.price_max is None:
        return None
    lo = to_huf(f.price_min, f.currency) // 1000 if f.price_min is not None else 0
    hi = math.ceil(to_huf(f.price_max, f.currency) / 1000) if f.price_max is not None else NO_MAX_THOUSANDS
    return lo, max(hi, lo + 1)


def ingatlan_url(f: Filter) -> str:
    parts = ["kiado", "lakas"]
    price = _price_thousands(f)
    if price:
        parts.append(f"havi-{price[0]}-{price[1]}-ezer-Ft")
    ds = _districts(f)
    if ds:
        parts += [f"{ROMAN_BY_NUM[d].lower()}-ker" for d in ds]
    else:
        parts.append("budapest")
    return INGATLAN + "+".join(parts)


def jofogas_urls(f: Filter) -> list[tuple[str, str]]:
    ds = _districts(f)
    if not ds or len(ds) > JOFOGAS_MAX_DISTRICT_LINKS:
        return [("", JOFOGAS + "lakas?st=u")]
    return [
        (f"{ROMAN_BY_NUM[d]}.", f"{JOFOGAS}{ROMAN_BY_NUM[d].lower()}-kerulet/lakas?st=u")
        for d in ds
    ]


def alberlet_url(f: Filter) -> str:
    """Price (thousand HUF), minimum rooms and size go into the URL; the site's
    district parameter does not filter, so districts are left to the bot."""
    parts = [ALBERLET]
    if f.price_min is not None or f.price_max is not None:
        lo = to_huf(f.price_min, f.currency) // 1000 if f.price_min is not None else ""
        hi = math.ceil(to_huf(f.price_max, f.currency) / 1000) if f.price_max is not None else ""
        parts.append(f"berleti-dij={lo}-{hi}-ezer-ft")
    if f.rooms:
        parts.append(f"szoba={min(f.rooms)}-")
    if f.area_min is not None or f.area_max is not None:
        parts.append(f"meret={f.area_min if f.area_min is not None else ''}-"
                     f"{f.area_max if f.area_max is not None else ''}-m2")
    return "&".join(parts)


def search_links(f: Filter) -> list[SearchLink]:
    out = [SearchLink("alberlet.hu", "", alberlet_url(f)), SearchLink("ingatlan.com", "", ingatlan_url(f))]
    out += [SearchLink("jofogas.hu", label, url) for label, url in jofogas_urls(f)]
    return out
