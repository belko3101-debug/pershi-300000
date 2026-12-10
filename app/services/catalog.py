"""Listings already in the DB that match a filter (shown right after a filter is saved)."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Filter, HiddenRule, Listing
from app.services.matching import matches_filter, matches_hidden
from app.utils import utcnow

LOOKBACK = timedelta(days=30)
WINDOW = 1000  # newest listings scanned in Python


async def matching_listings(session: AsyncSession, f: Filter) -> list[Listing]:
    """All recent listings matching the filter, newest first; reposts collapsed."""
    newest = func.coalesce(Listing.published_at, Listing.first_seen_at)
    rows = (await session.scalars(
        select(Listing).where(Listing.first_seen_at > utcnow() - LOOKBACK)
        .order_by(newest.desc()).limit(WINDOW)
    )).all()
    rules = (await session.scalars(select(HiddenRule).where(HiddenRule.user_id == f.user_id))).all()
    out, seen_fp = [], set()
    for l in rows:
        if not matches_filter(l, f) or any(matches_hidden(l, r) for r in rules):
            continue
        if l.fingerprint:
            if l.fingerprint in seen_fp:
                continue
            seen_fp.add(l.fingerprint)
        out.append(l)
    return out
