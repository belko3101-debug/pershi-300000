"""Parser registry."""
from __future__ import annotations

from app.config import settings
from app.parsers.base import BaseParser, BlockedError, LayoutError, ListingData, ParserError
from app.parsers.ingatlan import IngatlanParser

__all__ = [
    "BaseParser", "BlockedError", "LayoutError", "ListingData", "ParserError", "get_parsers",
]


def _registry() -> dict[str, BaseParser]:
    from app.parsers.alberlet import AlberletParser
    from app.parsers.jofogas import JofogasParser

    return {
        "alberlet": AlberletParser(settings.alberlet_urls),
        "ingatlan": IngatlanParser(settings.ingatlan_urls),
        "jofogas": JofogasParser(settings.jofogas_urls),
        # "facebook": FacebookParser(...)  # future, see app/parsers/facebook.py
    }


def get_parsers() -> dict[str, BaseParser]:
    reg = _registry()
    return {name: reg[name] for name in settings.enabled_sources if name in reg}
