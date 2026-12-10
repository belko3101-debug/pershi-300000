"""A ready search link for a filter on alberlet.hu, opened in the user's browser.

URL format (taken from the site's own search form):
  /kiado-alberlet?ingatlan-tipus=lakas&megye=budapest&berleti-dij=200-300-ezer-ft&szoba=2-&meret=40-70-m2
Price is in thousand HUF; either end may be empty. The site's district parameter
does not filter, so districts are left to the bot's own matching.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from app.db.models import Filter
from app.services.currency import to_huf

ALBERLET = "https://www.alberlet.hu/kiado-alberlet?ingatlan-tipus=lakas&megye=budapest"


@dataclass
class SearchLink:
    site: str
    label: str  # "" = whole city
    url: str


def alberlet_url(f: Filter) -> str:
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
    return [SearchLink("alberlet.hu", "", alberlet_url(f))]
