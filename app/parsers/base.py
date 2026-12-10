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

    async def fetch_listings(self, client: PoliteClient) -> list[ListingData]:
        """Fetch all configured search pages and return the listings found.

        Raises BlockedError / LayoutError / ParserError on problems.
        """
        found: dict[str, ListingData] = {}
        for url in self.list_urls:
            html = await client.get_html(url)
            items = self.parse_list(html, url)
            if not items:
                raise LayoutError(f"0 listings parsed from {url} ({len(html)} bytes of HTML)")
            for it in items:
                found.setdefault(it.external_id, it)
        return list(found.values())

    def needs_details(self, item: ListingData) -> bool:
        return None in (item.furnished, item.pets, item.district, item.rooms, item.area)

    async def enrich(self, client: PoliteClient, item: ListingData) -> None:
        html = await client.get_html(item.url)
        self.parse_detail(html, item)
