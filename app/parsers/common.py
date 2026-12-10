"""Parsing helpers shared by Hungarian real-estate sites.

The extractors work on visible card text with regexes instead of relying only on
CSS class names, so small redesigns do not break them.
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta
from urllib.parse import urljoin

from bs4 import BeautifulSoup, Tag

from app.config import settings
from app.utils import from_local

ROMAN = {
    "I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6, "VII": 7, "VIII": 8, "IX": 9,
    "X": 10, "XI": 11, "XII": 12, "XIII": 13, "XIV": 14, "XV": 15, "XVI": 16, "XVII": 17,
    "XVIII": 18, "XIX": 19, "XX": 20, "XXI": 21, "XXII": 22, "XXIII": 23,
}
ROMAN_BY_NUM = {v: k for k, v in ROMAN.items()}

_SPACES = re.compile(r"[\s   ]+")


def norm(text: str | None) -> str:
    return _SPACES.sub(" ", text or "").strip()


def _num(s: str) -> float:
    s = s.replace(" ", "").replace(" ", "").replace(" ", "")
    if "," in s and "." not in s:
        s = s.replace(",", ".")
    elif "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif s.count(".") >= 1 and len(s.split(".")[-1]) == 3:
        s = s.replace(".", "")  # 250.000 thousands separator
    return float(s)


# ---------------------------------------------------------------- price

_NUM = r"(\d{1,3}(?:[ .  ]\d{3})+|\d+(?:[.,]\d+)?)"
_PRICE_HUF = re.compile(
    _NUM + r"\s*(millió|mill?\.?|M|ezer|e\.?|E)?\s*(?:Ft|HUF)\b", re.IGNORECASE
)
_PRICE_EUR = re.compile(r"(?:€\s*" + _NUM + r"|" + _NUM + r"\s*(?:€|EUR\b))", re.IGNORECASE)


def parse_price_huf(text: str, eur_huf: float | None = None) -> int | None:
    """'250 000 Ft/hó' -> 250000; '350 E Ft' -> 350000; '1,2 millió Ft' -> 1200000;
    '650 €' -> 650 * rate."""
    text = norm(text)
    m = _PRICE_HUF.search(text)
    if m:
        value = _num(m.group(1))
        mult = (m.group(2) or "").lower().rstrip(".")
        if mult.startswith("mil") or mult == "m":
            value *= 1_000_000
        elif mult in {"ezer", "e"}:
            value *= 1_000
        price = int(round(value))
        # monthly rent sanity range
        if 20_000 <= price <= 20_000_000:
            return price
    m = _PRICE_EUR.search(text)
    if m:
        value = _num(m.group(1) or m.group(2))
        rate = eur_huf or settings.eur_huf_fallback
        if 50 <= value <= 50_000:
            return int(round(value * rate))
    return None


# ---------------------------------------------------------------- district

_DIST_ROMAN = re.compile(r"\b([IVX]{1,5})\.?\s*(?:kerület|ker\b|ker\.)", re.IGNORECASE)
_DIST_BP_ROMAN = re.compile(r"Budapest\s*[,\-–]?\s*([IVX]{1,5})\b\.?", re.IGNORECASE)
_DIST_ARABIC = re.compile(r"\b(\d{1,2})\.\s*(?:kerület|ker\b|ker\.)", re.IGNORECASE)
_POSTCODE = re.compile(r"\b1(0[1-9]|1\d|2[0-3])\d\b")
_URL_DIST = re.compile(r"/([ivx]{1,5})-ker(?:ulet)?\b", re.IGNORECASE)


def _roman(s: str) -> int | None:
    return ROMAN.get(s.upper())


def parse_district(text: str, url: str = "") -> int | None:
    if url:
        m = _URL_DIST.search(url)
        if m and _roman(m.group(1)):
            return _roman(m.group(1))
    text = norm(text)
    for rx in (_DIST_ROMAN, _DIST_BP_ROMAN):
        for m in rx.finditer(text):
            d = _roman(m.group(1))
            if d:
                return d
    m = _DIST_ARABIC.search(text)
    if m and 1 <= int(m.group(1)) <= 23:
        return int(m.group(1))
    m = _POSTCODE.search(text)
    if m:
        return int(m.group(1))
    return None


def district_label(d: int | None) -> str:
    return f"{ROMAN_BY_NUM[d]}." if d in ROMAN_BY_NUM else "?"


# ---------------------------------------------------------------- rooms / area

_ROOMS = re.compile(
    r"(\d{1,2})\+?\s*(?:\+\s*(\d{1,2})\s*fél)?\s*(?:szoba|szobás|szob\.|rooms?\b)", re.IGNORECASE
)
_ROOMS_LABEL = re.compile(
    r"(?:szobák(?: száma)?|szobaszám)\s*:?\s*(\d{1,2})(?:\s*\+\s*(\d{1,2})\s*fél)?",
    re.IGNORECASE,
)
_HALF_AFTER = re.compile(r"\s*\+\s*(\d{1,2})\s*fél\s*szob", re.IGNORECASE)
_HALF_ONLY = re.compile(r"(\d{1,2})\s*fél\s*szob", re.IGNORECASE)
_AREA = re.compile(r"(\d{1,4}(?:[.,]\d{1,2})?)\s*(?:m²|m2|nm|négyzetméter)(?!\s*telek)", re.IGNORECASE)


def parse_rooms(text: str) -> tuple[int | None, int]:
    text = norm(text)
    m = _ROOMS_LABEL.search(text) or _ROOMS.search(text)
    if m:
        rooms = int(m.group(1))
        halves = int(m.group(2)) if m.group(2) else 0
        if not halves:  # "1 szoba + 1 félszoba"
            h = _HALF_AFTER.match(text, m.end())
            halves = int(h.group(1)) if h else 0
        if 0 <= rooms <= 20:
            return rooms, halves
    m = _HALF_ONLY.search(text)
    if m:  # e.g. "2 fél szoba" only
        return 0, int(m.group(1))
    return None, 0


def parse_area(text: str) -> float | None:
    for m in _AREA.finditer(norm(text)):
        val = _num(m.group(1))
        if 8 <= val <= 1000:
            return val
    return None


# ---------------------------------------------------------------- dates

HU_MONTHS = {
    "jan": 1, "feb": 2, "márc": 3, "marc": 3, "ápr": 4, "apr": 4, "máj": 5, "maj": 5,
    "jún": 6, "jun": 6, "júl": 7, "jul": 7, "aug": 8, "szept": 9, "szep": 9, "okt": 10,
    "nov": 11, "dec": 12,
}
_TIME = re.compile(r"(\d{1,2}):(\d{2})")


def parse_hu_date(text: str, now_local: datetime | None = None) -> datetime | None:
    """'ma 14:32', 'tegnap 09:10', 'dec. 3., 12:00', '2026. 12. 03.' -> naive UTC."""
    text = norm(text).lower()
    if not text:
        return None
    now_local = now_local or datetime.now(settings.tz).replace(tzinfo=None)
    tm = _TIME.search(text)
    hh, mm = (int(tm.group(1)), int(tm.group(2))) if tm else (12, 0)

    day = None
    if re.search(r"(?<![a-záéíóöőúüű])ma(?![a-záéíóöőúüű])", text):
        day = now_local.date()
    if day is None and "tegnap" in text:
        day = (now_local - timedelta(days=1)).date()
    if day is None:
        m = re.search(r"(\d{4})\.\s*(\d{1,2})\.\s*(\d{1,2})", text)
        if m:
            day = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))).date()
    if day is None:
        m = re.search(r"([a-záéíóöőúüű]+)\.?\s*(\d{1,2})\.", text)
        if m:
            key = next((k for k in HU_MONTHS if m.group(1).startswith(k)), None)
            if key:
                month, d = HU_MONTHS[key], int(m.group(2))
                year = now_local.year if month <= now_local.month else now_local.year - 1
                day = datetime(year, month, d).date()
    if day is None:
        return None
    local = datetime(day.year, day.month, day.day, hh, mm)
    return min(from_local(local, settings.tz), from_local(now_local, settings.tz))


# ---------------------------------------------------------------- furnished / pets

_FURN_FIELD = re.compile(r"bútorozott(?:ság)?\s*:?\s*(igen|nem|részben|megegyezés szerint)", re.I)
_PETS_FIELD = re.compile(
    r"(?:kisállat|háziállat|állattartás)\s*:?\s*(nem hozható|hozható|nem megengedett|megengedett|"
    r"igen|nem|megegyezés szerint)",
    re.I,
)


def parse_furnished(text: str) -> bool | None:
    t = norm(text).lower()
    m = _FURN_FIELD.search(t)
    if m:
        v = m.group(1)
        return True if v in {"igen", "részben"} else (False if v == "nem" else None)
    if re.search(r"bútorozatlan|nem bútorozott|üresen kiadó|unfurnished", t):
        return False
    if re.search(r"bútorozott|berendezett|fully furnished|furnished", t):
        return True
    return None


def parse_pets(text: str) -> bool | None:
    t = norm(text).lower()
    m = _PETS_FIELD.search(t)
    if m:
        v = m.group(1)
        if v in {"hozható", "megengedett", "igen"}:
            return True
        if v in {"nem hozható", "nem megengedett", "nem"}:
            return False
        return None
    if re.search(r"állat nélkül|kisállat nem|háziállat nem|no pets|állattartás nem", t) or re.search(
        r"(?:kis|házi)?állat[^.!\n\-–;]{0,40}nem (?:hozható|jöhet|lehet|megengedett)", t
    ):
        return False
    if re.search(r"kisállat(?:tal)? (?:is )?hozható|állatbarát|pet friendly|pets allowed", t) or re.search(
        r"(?:kis|házi)állat[^.!\n\-–;]{0,40}(?:hozható|jöhet|megengedett)", t
    ):
        return True
    return None


# ---------------------------------------------------------------- card discovery


def find_cards(
    soup: BeautifulSoup, page_url: str, id_from_url
) -> dict[str, tuple[str, Tag]]:
    """Find listing cards by their links.

    For every <a> whose absolute URL yields an id via `id_from_url`, climb up the
    tree to the largest ancestor that still contains only that one listing id.
    Returns {external_id: (absolute_url, card_tag)}.
    """
    links: dict[str, str] = {}
    anchors: list[tuple[str, Tag]] = []
    for a in soup.find_all("a", href=True):
        url = urljoin(page_url, a["href"])
        ext = id_from_url(url)
        if ext:
            links.setdefault(ext, url.split("#")[0])
            anchors.append((ext, a))

    def ids_inside(tag: Tag) -> set[str]:
        out = set()
        for a in tag.find_all("a", href=True):
            ext = id_from_url(urljoin(page_url, a["href"]))
            if ext:
                out.add(ext)
        return out

    cards: dict[str, tuple[str, Tag]] = {}
    for ext, a in anchors:
        if ext in cards:
            continue
        card: Tag = a
        parent = a.parent
        steps = 0
        while isinstance(parent, Tag) and parent.name not in ("body", "html") and steps < 12:
            if ids_inside(parent) - {ext}:
                break
            card = parent
            parent = parent.parent
            steps += 1
        cards[ext] = (links[ext], card)
    return cards


def first_image(card: Tag, page_url: str) -> str | None:
    for img in card.find_all(["img", "source"]):
        for attr in ("data-src", "data-lazy-src", "src", "data-original", "srcset", "data-srcset"):
            val = img.get(attr)
            if not val:
                continue
            val = val.split(",")[0].strip().split(" ")[0]
            if val.startswith("data:") or val.endswith(".svg") or "placeholder" in val:
                continue
            return urljoin(page_url, val)
    return None


def card_title(card: Tag, fallback_anchor_text: str = "") -> str:
    for sel in ("h2", "h3", "h4", "[class*=title]", "[class*=address]"):
        el = card.select_one(sel)
        if el and norm(el.get_text(" ")):
            return norm(el.get_text(" "))[:200]
    return norm(fallback_anchor_text)[:200]
