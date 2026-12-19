"""alberlet.hu — rentals in Budapest.

The bot's only source: it answers ordinary requests (no anti-bot challenge)
and its robots.txt allows crawling the search pages.

Search:  https://www.alberlet.hu/kiado-alberlet?ingatlan-tipus=lakas&megye=budapest
Pages:   .../kiado-alberlet?ingatlan-tipus=lakas&megye=budapest/page:2
Order:   new and recently refreshed listings first, 24 per page.
Card:    <div class="advert" data-id="786495"> with .price, .rooms, .address and
         an <a href="/kiado-alberlet/budapest-XI-kerulet-banat-utca-44m2-2-szoba_786495">.
Photos:  /hirdetes-kep/<slug>_<id>-<photo>@500x70xpng.webp; the same path with
         @800x600xjpg.jpg serves a JPEG, which Telegram accepts as a photo.
Detail:  furniture in the "Berendezés" field, pets in the description.
"""
from __future__ import annotations

import json
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from app.parsers.base import BaseParser, ListingData
from app.parsers.common import norm, parse_area, parse_district, parse_pets, parse_price_huf, parse_rooms

BASE = "https://www.alberlet.hu"
_PHOTO_SIZE = re.compile(r"@[^/]*$")
_AREA = re.compile(r"(\d+(?:[.,]\d+)?)\s*m\s*2?", re.I)


def jpeg_photo(src: str | None) -> str | None:
    if not src:
        return None
    url = urljoin(BASE, src)
    return _PHOTO_SIZE.sub("@800x600xjpg.jpg", url) if "/hirdetes-kep/" in url else url


def furnished_from_field(value: str) -> bool | None:
    v = norm(value).lower()
    if not v:
        return None
    if v.startswith(("berendezetlen", "bútorozatlan", "üres", "nem")):
        return False
    if "berendezett" in v or "bútorozott" in v:
        return True  # also "részben berendezett"
    return None


class AlberletParser(BaseParser):
    name = "alberlet"
    display_name = "alberlet.hu"
    #: the first run reads this many pages (~24 flats each) so matches show up at once
    seed_pages = 40

    def page_url(self, base: str, page: int) -> str:
        return base if page <= 1 else f"{base}/page:{page}"

    def page_has_regular_ads(self, items: list[ListingData]) -> bool:
        # Listings are ordered by last refresh, so new ones can sit a page or two
        # down after a burst of refreshes: always read MAX_PAGES_PER_RUN pages.
        return False

    def parse_list(self, html: str, page_url: str) -> list[ListingData]:
        soup = BeautifulSoup(html, "lxml")
        out: list[ListingData] = []
        for card in soup.select("div.advert[data-id]"):
            ext = card["data-id"].strip()
            link = card.select_one(".advert-data a[href]") or card.select_one("a[href*='_%s']" % ext)
            if not ext.isdigit() or link is None:
                continue
            url = urljoin(page_url, link["href"])
            price_el = card.select_one(".price")
            price = parse_price_huf(norm(price_el.get_text(" ")) + " Ft") if price_el else None
            rooms_el = card.select_one(".rooms")
            rooms, halves = parse_rooms(norm(rooms_el.get_text(" "))) if rooms_el else (None, 0)
            text = norm(card.get_text(" "))
            m = _AREA.search(text)
            area = float(m.group(1).replace(",", ".")) if m else parse_area(text)
            addr_el = card.select_one(".address")
            address = norm(addr_el.get_text(" ")) if addr_el else ""
            img = card.select_one("[data-src]")
            photos = {_PHOTO_SIZE.sub("", e.get("data-src", "")) for e in card.select("[data-src]")
                      if "/hirdetes-kep/" in e.get("data-src", "")}
            label = norm(card.select_one(".labels").get_text(" ")) if card.select_one(".labels") else ""
            title_bits = [b for b in (address.replace(" Budapest,", ","), label) if b]
            out.append(ListingData(
                source=self.name, external_id=ext, url=url,
                title=" · ".join(title_bits)[:200] or f"alberlet.hu #{ext}",
                price_huf=price, district=parse_district(address, url), rooms=rooms, half_rooms=halves,
                area=area, photo_url=jpeg_photo(img.get("data-src") if img else None),
                address=address.replace(" Budapest,", ",")[:300] or None, photo_count=len(photos),
            ))
        return out

    def parse_detail(self, html: str, item: ListingData) -> None:
        soup = BeautifulSoup(html, "lxml")
        fields = {}
        for box in soup.select(".advert-infos .col"):
            title, value = box.select_one(".advert-info-title"), box.select_one(".advert-info-text")
            if title and value:
                fields[norm(title.get_text(" ")).lower()] = norm(value.get_text(" "))
        if item.furnished is None:
            item.furnished = furnished_from_field(fields.get("berendezés", ""))
        description = ""
        for sc in soup.find_all("script", type="application/ld+json"):
            try:
                description = json.loads(sc.string or "{}", strict=False).get("description", "") or description
            except (ValueError, AttributeError):
                continue
        item.description = norm(description)[:4000]
        if item.pets is None:
            item.pets = parse_pets(fields.get("kisállat", "") or description)
        if not item.photo_url:
            og = soup.find("meta", property="og:image")
            if og and og.get("content"):
                item.photo_url = og["content"]
                item.photo_count = max(item.photo_count or 0, 1)

    def needs_details(self, item: ListingData) -> bool:
        # the description is needed for the scam check, so every new listing is opened once
        return item.description is None or super().needs_details(item)
