"""jofogas.hu — rentals (kiadó lakás) in Budapest.

Real estate lives on ingatlan.jofogas.hu. The rentals search is
  https://ingatlan.jofogas.hu/budapest/lakas?st=u      (st=u = "Kiadó", newest first)
The page is a Next.js app: all listings are in the __NEXT_DATA__ JSON
(props.pageProps.adList.ads), which is far more stable than the markup.
HTML card parsing is kept as a fallback.

Listing URLs look like:
  https://ingatlan.jofogas.hu/budapest/Keletinel_butorozott_lakas_kiado_163254770.htm
"""
from __future__ import annotations

import json
import logging
import re
from datetime import UTC, datetime
from urllib.parse import urljoin, urlparse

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
    parse_hu_date,
    parse_pets,
    parse_price_huf,
    parse_rooms,
)

log = logging.getLogger(__name__)
IMG_BASE = "https://img.jofogas.hu/620x620aspect/"
_NEXT = re.compile(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S)

_ID = re.compile(r"_(\d{6,12})\.htm")
_DATE_RX = re.compile(
    r"\b(?:ma|tegnap)\s*,?\s*\d{1,2}:\d{2}|\b(?:jan|feb|márc|ápr|máj|jún|júl|aug|szept|okt|nov|dec)\.?\s*\d{1,2}\.,?\s*(?:\d{1,2}:\d{2})?",
    re.IGNORECASE,
)


def jofogas_id(url: str) -> str | None:
    p = urlparse(url)
    if not p.netloc.endswith("jofogas.hu"):
        return None
    m = _ID.search(p.path)
    return m.group(1) if m else None


class JofogasParser(BaseParser):
    name = "jofogas"
    display_name = "jofogas.hu"
    page_param = "o"

    def page_has_regular_ads(self, items: list[ListingData]) -> bool:
        # Pages 1-2 are usually all promoted ("paid_position") ads; regular new
        # listings start after them, newest first.
        return any(not it.extra.get("paid") for it in items)

    def parse_list(self, html: str, page_url: str) -> list[ListingData]:
        ads = _next_ads(html)
        if ads is not None:
            out = [x for x in (self._from_json(ad, page_url) for ad in ads) if x]
            if out:
                return out
            log.warning("jofogas: __NEXT_DATA__ present but no usable ads, trying HTML")
        return self._parse_html(html, page_url)

    def _from_json(self, ad: dict, page_url: str) -> ListingData | None:
        try:
            ext = str(ad["list_id"])
            url = urljoin(page_url, ad.get("url") or "")
        except (KeyError, TypeError):
            return None
        if (ad.get("type") or {}).get("value") not in (None, "u"):
            return None  # not a rental
        params = {p.get("key"): p.get("values") or [] for p in ad.get("parameters") or []}

        def label(key: str) -> str:
            vals = params.get(key) or []
            return norm(" ".join(str(v.get("label", "")) for v in vals))

        def value(key: str):
            vals = params.get(key) or []
            return vals[0].get("value") if vals else None

        price = (ad.get("price") or {}).get("value")
        try:
            price = int(price) if price not in (None, "") else None
        except (TypeError, ValueError):
            price = parse_price_huf(str((ad.get("price") or {}).get("label", "")))
        if price is not None and not 20_000 <= price <= 20_000_000:
            price = None

        district = (
            parse_district(label("zipcode")) or parse_district(label("city"))
            or parse_district(str(value("zipcode") or "")) or parse_district(ad.get("subject", ""), url)
        )
        rooms, halves = parse_rooms(label("rooms"))
        if rooms is None and str(value("rooms") or "").isdigit():
            rooms = int(value("rooms"))
        if label("half_room"):
            _, h = parse_rooms(label("half_room") + " fél szoba")
            halves = halves or h
        area = parse_area(label("size"))
        if area is None and value("size"):
            try:
                area = float(value("size"))
            except (TypeError, ValueError):
                area = None

        furn = label("has_furniture").lower()
        furnished = True if furn.startswith(("igen", "részben")) else False if furn.startswith("nem") else None
        pets_l = label("animal_friendly").lower()
        pets = True if pets_l.startswith("igen") else False if pets_l.startswith("nem") else None

        photo = None
        images = ad.get("images") or []
        if images and isinstance(images[0], dict) and images[0].get("name"):
            name = images[0]["name"]
            photo = name if name.startswith("http") else IMG_BASE + name

        published = None
        lt = ad.get("list_time") or {}
        try:
            published = datetime.fromtimestamp(int(lt.get("value")), UTC).replace(tzinfo=None)
        except (TypeError, ValueError):
            published = parse_hu_date(str(lt.get("label", ""))) if lt.get("label") else None

        street = label("jfg_street")
        title = norm(ad.get("subject", ""))
        return ListingData(
            source=self.name, external_id=ext, url=url, title=title[:200], price_huf=price,
            district=district, rooms=rooms, half_rooms=halves, area=area, photo_url=photo,
            published_at=published, furnished=furnished, pets=pets,
            extra={"street": street, "company": ad.get("company_name"),
                   "paid": bool(ad.get("paid_position"))},
        )

    def _parse_html(self, html: str, page_url: str) -> list[ListingData]:
        soup = BeautifulSoup(html, "lxml")
        out: list[ListingData] = []
        for ext, (url, card) in find_cards(soup, page_url, jofogas_id).items():
            text = norm(card.get_text(" "))
            price = parse_price_huf(text)
            area = parse_area(text)
            if price is None and area is None:
                continue
            rooms, halves = parse_rooms(text)
            date_el = card.select_one(".time, time, [class*=date]")
            date_text = norm(date_el.get_text(" ")) if date_el else ""
            if not date_text:
                m = _DATE_RX.search(text)
                date_text = m.group(0) if m else ""
            loc_el = card.select_one(".cityname, [class*=city], [class*=location]")
            loc = norm(loc_el.get_text(" ")) if loc_el else text
            subject = card.select_one(".subject, .item-title, h3 a, h2 a")
            title = norm(subject.get_text(" ")) if subject else card_title(card)
            out.append(
                ListingData(
                    source=self.name,
                    external_id=ext,
                    url=url,
                    title=title[:200] or text[:120],
                    price_huf=price,
                    district=parse_district(loc, url) or parse_district(text),
                    rooms=rooms,
                    half_rooms=halves,
                    area=area,
                    photo_url=first_image(card, page_url),
                    published_at=parse_hu_date(date_text) if date_text else None,
                    furnished=parse_furnished(text),
                    pets=parse_pets(text),
                )
            )
        return out

    def parse_detail(self, html: str, item: ListingData) -> None:
        # The JSON on the list page already has furniture/pets; only fill gaps.
        if None not in (item.furnished, item.pets, item.district, item.rooms, item.area):
            return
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


def _next_ads(html: str) -> list[dict] | None:
    m = _NEXT.search(html)
    if not m:
        return None
    try:
        data = json.loads(m.group(1))
        return data["props"]["pageProps"]["adList"]["ads"]
    except (ValueError, KeyError, TypeError):
        return None
