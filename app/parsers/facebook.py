"""Placeholder for a future Facebook groups source. NOT part of the MVP.

Facebook groups require login and Facebook forbids automated collection, so
this module is intentionally not implemented and not registered. A future
version should use an official/permitted channel (e.g. posts that group admins
forward to the bot) rather than scraping.
"""
from __future__ import annotations

from app.parsers.base import BaseParser, ListingData


class FacebookParser(BaseParser):  # pragma: no cover
    name = "facebook"
    display_name = "Facebook groups"

    def parse_list(self, html: str, page_url: str) -> list[ListingData]:
        raise NotImplementedError("Facebook source is not part of the MVP")
