"""District market data from the bot's own listings: price score and scam warning.

Medians are recalculated every hour (scheduler job "medians") and kept in memory, so building
an alert never waits for the database.
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import timedelta
from statistics import median

from sqlalchemy import func, select

from app.db.models import Listing
from app.db.session import Session
from app.parsers.common import ROMAN_BY_NUM
from app.utils import utcnow

log = logging.getLogger(__name__)

WINDOW = timedelta(days=30)
MIN_LISTINGS = 10  # fewer listings in a district -> no score, "Not enough data yet"
FAIR_BAND = 0.05  # within ±5% of the median = fair price
SUSPICIOUS_BELOW = 0.40  # 40% or more below the median = suspicious


@dataclass(frozen=True)
class DistrictStat:
    district: int
    count: int
    median_ppm2: float  # HUF per m² per month
    median_rent: float  # HUF per month


_stats: dict[int, DistrictStat] = {}


def price_per_m2(price_huf: int | None, area: float | None) -> float | None:
    if not price_huf or not area or price_huf <= 0 or area <= 0:
        return None
    return price_huf / area


def district_stat(district: int | None) -> DistrictStat | None:
    """Median data for a district, only if it has enough listings."""
    st = _stats.get(district) if district else None
    return st if st and st.count >= MIN_LISTINGS else None


async def refresh_medians() -> dict[int, DistrictStat]:
    """Median price per m² and median rent per district over the last 30 days."""
    global _stats
    since = utcnow() - WINDOW
    async with Session() as s:
        rows = (await s.execute(
            select(Listing.district, Listing.price_huf, Listing.area, Listing.fingerprint)
            .where(Listing.first_seen_at > since, Listing.district.is_not(None),
                   Listing.price_huf > 0, Listing.area > 0)
            .order_by(func.coalesce(Listing.published_at, Listing.first_seen_at).desc())
        )).all()
    seen_fp: set[str] = set()
    by_district: dict[int, list[tuple[int, float]]] = {}
    for district, price, area, fp in rows:
        if fp:  # one flat reposted by several agencies counts once
            if fp in seen_fp:
                continue
            seen_fp.add(fp)
        by_district.setdefault(district, []).append((price, area))
    _stats = {
        d: DistrictStat(
            district=d, count=len(v),
            median_ppm2=median(p / a for p, a in v), median_rent=median(p for p, _ in v),
        )
        for d, v in by_district.items()
    }
    log.info("district medians: %d districts, %d with enough data", len(_stats),
             sum(1 for st in _stats.values() if st.count >= MIN_LISTINGS))
    return _stats


def district_name(district: int) -> str:
    return f"District {ROMAN_BY_NUM[district]}"


def price_score_line(listing: Listing) -> str | None:
    """🟢 / 🟡 / 🔴 line for the alert, or None when there is not enough data."""
    st = district_stat(listing.district)
    ppm2 = listing.price_per_m2 or price_per_m2(listing.price_huf, listing.area)
    if st is None or ppm2 is None or st.median_ppm2 <= 0:
        return None
    diff = (ppm2 - st.median_ppm2) / st.median_ppm2
    name = district_name(listing.district)
    pct = round(abs(diff) * 100)
    if diff <= -FAIR_BAND:
        return f"🟢 {pct}% below market for {name}"
    if diff >= FAIR_BAND:
        return f"🔴 {pct}% above market for {name}"
    return f"🟡 Fair price for {name}"


# Phrases typical of rental scams, in English, Hungarian and Russian (matched case-insensitively)
SCAM_PHRASES = [
    # English
    "owner abroad", "owner is abroad", "i am abroad", "i'm abroad", "i live abroad", "currently abroad",
    "send deposit", "send the deposit", "send a deposit", "send me the deposit", "transfer the deposit",
    "western union", "moneygram", "only whatsapp", "whatsapp only", "only via whatsapp",
    "only on whatsapp", "contact only by whatsapp", "pay before viewing", "payment before viewing",
    "deposit before viewing", "pay before the viewing", "pay before you see",
    # Hungarian
    "külföldön vagyok", "külföldön élek", "külföldön tartózkodom", "tulajdonos külföldön",
    "a tulajdonos külföldön", "küldje el a kauciót", "küldd el a kauciót", "utalja el a kauciót",
    "utald el a kauciót", "kauciót előre", "előre utal", "csak whatsapp", "kizárólag whatsapp",
    "megtekintés előtt fizet", "megtekintés előtt utal", "megtekintés előtti fizetés",
    # Russian
    "владелец за границей", "хозяин за границей", "я за границей", "нахожусь за границей",
    "живу за границей", "отправьте депозит", "переведите депозит", "отправьте залог",
    "переведите залог", "предоплата до просмотра", "оплата до просмотра", "оплатить до просмотра",
    "только whatsapp", "только ватсап", "только вотсап", "только по whatsapp", "вестерн юнион",
]
_SCAM_RX = re.compile("|".join(re.escape(p) for p in SCAM_PHRASES), re.IGNORECASE)

SCAM_WARNING = "⚠️ Be careful: this listing looks suspicious\nNever pay before you see the flat."


def scam_reasons(listing: Listing) -> list[str]:
    """Why a listing looks suspicious; empty list = nothing found. The listing is never hidden."""
    reasons = []
    st = district_stat(listing.district)
    ppm2 = listing.price_per_m2 or price_per_m2(listing.price_huf, listing.area)
    if st and ppm2 is not None and ppm2 <= st.median_ppm2 * (1 - SUSPICIOUS_BELOW):
        reasons.append("price far below the district median")
    if not listing.address and not listing.district:
        reasons.append("no address and no district")
    if not listing.photo_url or listing.photo_count == 0:
        reasons.append("no photos")
    text = f"{listing.title or ''}\n{listing.description or ''}"
    if _SCAM_RX.search(text):
        reasons.append("suspicious phrase in the description")
    return reasons
