"""APScheduler jobs: scraping each source, dispatching alerts, housekeeping."""
from __future__ import annotations

import logging
from datetime import timedelta

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import and_, delete, not_, select

from app.config import settings
from app.db.models import Delivery, Favorite, GameAnswer, Listing
from app.db.session import Session
from app.parsers import get_parsers
from app.services import currency, market, watch, weekly
from app.services.expiry import check_expirations
from app.services.notifier import dispatch
from app.services.nudge import send_nudges
from app.services.scraper import run_source
from app.utils import utcnow

log = logging.getLogger(__name__)


async def cleanup() -> None:
    """Keep the DB small: old deliveries and old listings that nobody saved."""
    cutoff = utcnow() - timedelta(days=30)
    async with Session() as s:
        await s.execute(delete(Delivery).where(Delivery.due_at < cutoff, Delivery.status != "pending"))
        await s.execute(delete(GameAnswer).where(GameAnswer.created_at < cutoff))
        faved = select(Favorite.listing_id)
        pending = select(Delivery.listing_id)
        await s.execute(delete(Listing).where(and_(
            Listing.first_seen_at < cutoff, not_(Listing.id.in_(faved)), not_(Listing.id.in_(pending)),
        )))
        await s.commit()


def build_scheduler(bot: Bot) -> AsyncIOScheduler:
    sched = AsyncIOScheduler(timezone="UTC")
    now = utcnow()
    for i, (name, parser) in enumerate(get_parsers().items()):
        sched.add_job(
            run_source, "interval", args=[parser, bot], id=f"scrape_{name}",
            minutes=settings.scrape_interval_min, jitter=30, max_instances=1, coalesce=True,
            next_run_time=now + timedelta(seconds=10 + 20 * i),  # stagger sources
        )
    sched.add_job(dispatch, "interval", args=[bot], id="dispatch", seconds=20,
                  max_instances=1, coalesce=True)
    sched.add_job(currency.refresh_rate, "interval", id="rate", hours=6, next_run_time=now)
    sched.add_job(check_expirations, "interval", args=[bot], id="expiry", minutes=10,
                  max_instances=1, coalesce=True)
    sched.add_job(send_nudges, "interval", args=[bot], id="nudge", minutes=10,
                  max_instances=1, coalesce=True)
    sched.add_job(market.refresh_medians, "interval", id="medians", hours=1, next_run_time=now,
                  max_instances=1, coalesce=True)
    sched.add_job(watch.check_saved_available, "interval", args=[bot], id="still_available", hours=3,
                  max_instances=1, coalesce=True)
    # weekly: Flat of the week on Friday, the digest on Sunday (Budapest time)
    sched.add_job(weekly.post_flat_of_week, "cron", args=[bot], id="flat_of_week", day_of_week="fri",
                  hour=18, minute=7, timezone=settings.tz, max_instances=1, coalesce=True)
    sched.add_job(weekly.send_digest, "cron", args=[bot], id="digest", day_of_week="sun",
                  hour=18, minute=13, timezone=settings.tz, max_instances=1, coalesce=True)
    sched.add_job(cleanup, "interval", id="cleanup", hours=24)
    return sched
