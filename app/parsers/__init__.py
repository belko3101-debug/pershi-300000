"""Parser registry.

Only alberlet.hu is used: ingatlan.com (Cloudflare) and jofogas.hu (AWS WAF)
answer every automated request with an anti-bot challenge, so they were removed.
"""
from __future__ import annotations

import logging

from app.config import settings
from app.parsers.alberlet import AlberletParser
from app.parsers.base import BaseParser, BlockedError, LayoutError, ListingData, ParserError

__all__ = [
    "BaseParser", "BlockedError", "LayoutError", "ListingData", "ParserError", "get_parsers",
]
log = logging.getLogger(__name__)


def _registry() -> dict[str, BaseParser]:
    return {"alberlet": AlberletParser(settings.alberlet_urls)}


def get_parsers() -> dict[str, BaseParser]:
    """Sources named in ENABLED_SOURCES that exist; unknown names (such as the
    removed "ingatlan" and "jofogas") are ignored, and if none is left every
    available source runs, so an old Railway variable cannot switch the bot off."""
    reg = _registry()
    chosen = {name: reg[name] for name in settings.enabled_sources if name in reg}
    unknown = [n for n in settings.enabled_sources if n not in reg]
    if unknown:
        log.info("ENABLED_SOURCES: ignoring removed or unknown sources %s", ", ".join(unknown))
    return chosen or reg
