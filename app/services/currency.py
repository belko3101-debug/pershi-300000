"""EUR/HUF rate: refreshed from a free ECB-based API, with an env fallback."""
from __future__ import annotations

import logging

import httpx

from app.config import settings

log = logging.getLogger(__name__)
_rate: float = settings.eur_huf_fallback


def eur_huf() -> float:
    return _rate


def huf_to_eur(huf: int | None) -> int | None:
    return None if huf is None else int(round(huf / _rate))


def to_huf(amount: int, currency: str) -> int:
    return int(round(amount * _rate)) if currency == "EUR" else amount


async def refresh_rate() -> None:
    global _rate
    try:
        async with httpx.AsyncClient(timeout=15) as c:
            r = await c.get("https://api.frankfurter.app/latest", params={"from": "EUR", "to": "HUF"})
            r.raise_for_status()
            value = float(r.json()["rates"]["HUF"])
        if 250 < value < 700:
            _rate = value
            log.info("EUR/HUF rate updated: %.2f", value)
    except Exception as e:  # keep the previous value
        log.warning("EUR/HUF rate refresh failed, using %.2f: %r", _rate, e)
