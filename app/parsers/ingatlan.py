"""ingatlan.com — rentals (kiadó lakás) in Budapest.

Listing URLs look like:
  https://ingatlan.com/xiii-ker/kiado+lakas/tegla-epitesu-lakas/34512345
  https://ingatlan.com/34512345
"""
from __future__ import annotations

import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup

from app.parsers.base import BaseParser, ListingData
from app.parsers.common import (
    card_title,
    find_cards,
    first_image,
    norm,
    parse_area,
    parse_district,
    parse_furnished,
    parse_pets,
    parse_price_huf,
    parse_rooms,
)

_ID = re.compile(r"/(\d{7,10})/?$")


def ingatlan_id(url: str) -> str | None:
    p = urlparse(url)
    if not p.netloc.endswith("ingatlan.com") or "/lista/" in p.path or "/szukites/" in p.path:
        return None
    m = _ID.search(p.path)
    return m.group(1) if m else None


class IngatlanParser(BaseParser):
    name = "ingatlan"
    display_name = "ingatlan.com"

    def parse_list(self, html: str, page_url: str) -> list[ListingData]:
        soup = BeautifulSoup(html, "lxml")
        out: list[ListingData] = []
        for ext, (url, card) in find_cards(soup, page_url, ingatlan_id).items():
            text = norm(card.get_text(" "))
            price = parse_price_huf(text)
            # A real card always has a price or an area; skips stray links (e.g. "similar" widgets)
            area = parse_area(text)
            if price is None and area is None:
                continue
            rooms, halves = parse_rooms(text)
            title = card_title(card) or text[:120]
            out.append(
                ListingData(
                    source=self.name,
                    external_id=ext,
                    url=url,
                    title=title,
                    price_huf=price,
                    district=parse_district(text, url),
                    rooms=rooms,
                    half_rooms=halves,
                    area=area,
                    photo_url=first_image(card, page_url),
                    furnished=parse_furnished(text),
                    pets=parse_pets(text),
                )
            )
        return out

    def parse_detail(self, html: str, item: ListingData) -> None:
        soup = BeautifulSoup(html, "lxml")
        text = norm(soup.get_text(" "))
        if item.furnished is None:
            item.furnished = parse_furnished(text)
        if item.pets is None:
            item.pets = parse_pets(text)
        if item.district is None:
            item.district = parse_district(text)
        if item.rooms is None:
            item.rooms, item.half_rooms = parse_rooms(text)
        if item.area is None:
            item.area = parse_area(text)
        if not item.photo_url:
            og = soup.find("meta", property="og:image")
            if og and og.get("content"):
                item.photo_url = og["content"]
