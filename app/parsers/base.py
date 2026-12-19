"""Common parser interface. Every source is a subclass of BaseParser.

To add a new site:
  1. create app/parsers/<name>.py with a BaseParser subclass
  2. register it in app/parsers/__init__.py (PARSERS dict)
  3. add its name to ENABLED_SOURCES
"""
from __future__ import annotations

import hashlib
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from datetime import datetime

from app.parsers.http import PoliteClient


class ParserError(Exception):
    """Generic failure (network, unexpected response)."""


class BlockedError(ParserError):
    """The site answered with an anti-bot challenge instead of content."""


class LayoutError(ParserError):
    """Page loaded fine but no listings could be extracted: layout probably changed."""


@dataclass
class ListingData:
    source: str
    external_id: str
    url: str
    title: str = ""
    price_huf: int | None = None
    district: int | None = None  # 1..23
    rooms: int | None = None
    half_rooms: int = 0
    area: float | None = None
    photo_url: str | None = None
    published_at: datetime | None = None  # naive UTC
    furnished: bool | None = None
    pets: bool | None = None
    address: str | None = None  # street and district as shown on the site
    description: str | None = None  # from the detail page; None = not read yet
    photo_count: int | None = None
    extra: dict = field(default_factory=dict)

    def fingerprint(self) -> str | None:
        """Rough identity of the flat itself, to catch reposts across sites."""
        if not (self.district and self.area and self.price_huf):
            return None
        key = f"{self.district}|{round(self.area)}|{self.rooms}|{round(self.price_huf, -4)}"
        return hashlib.sha1(key.encode()).hexdigest()[:16]


class BaseParser(ABC):
    #: short id used in DB and ENABLED_SOURCES
    name: str = ""
    #: human-readable name for admin messages
    display_name: str = ""

    def __init__(self, list_urls: list[str]):
        self.list_urls = list_urls

    @abstractmethod
    def parse_list(self, html: str, page_url: str) -> list[ListingData]:
        """Extract listings from one search-results page. Pure function, unit-tested."""

    def parse_detail(self, html: str, item: ListingData) -> None:
        """Optionally fill extra fields (furnished, pets, ...) from a detail page."""

    #: query parameter used for result pages (page 2, 3, ...)
    page_param: str = "page"

    def page_url(self, base: str, page: int) -> str:
        if page <= 1:
            return base
        parts = urlsplit(base)
        query = [(k, v) for k, v in parse_qsl(parts.query) if k != self.page_param]
        query.append((self.page_param, str(page)))
        return urlunsplit(parts._replace(query=urlencode(query)))

    def page_has_regular_ads(self, items: list[ListingData]) -> bool:
        """True when this page already contains ordinary (non-promoted) listings,
        i.e. the newest regular listings are covered and paging can stop."""
        return True

    async def fetch_listings(self, client: PoliteClient, max_pages: int = 1, seed: bool = False) -> list[ListingData]:
        """Fetch the configured search pages and return the listings found.

        Normal run: pages 1..N until a page with regular (non-promoted) ads is reached,
        at most `max_pages`. Seed run (first start): up to `max_pages` pages.
        Raises BlockedError / LayoutError / ParserError on problems.
        """
        found: dict[str, ListingData] = {}
        for base in self.list_urls:
            for page in range(1, max(1, max_pages) + 1):
                url = self.page_url(base, page)
                html = await client.get_html(url)
                items = self.parse_list(html, url)
                if not items:
                    if page == 1:
                        raise LayoutError(f"0 listings parsed from {url} ({len(html)} bytes of HTML)")
                    break  # ran out of pages
                for it in items:
                    found.setdefault(it.external_id, it)
                if not seed and self.page_has_regular_ads(items):
                    break
        return list(found.values())

    def needs_details(self, item: ListingData) -> bool:
        return None in (item.furnished, item.pets, item.district, item.rooms, item.area)

    async def enrich(self, client: PoliteClient, item: ListingData) -> None:
        html = await client.get_html(item.url)
        self.parse_detail(html, item)
