"""Sends queued deliveries whose due time has come (runs every few seconds)."""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta

from aiogram import Bot
from aiogram.exceptions import (
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)
from sqlalchemy import select, update

from app.bot.ui import legacy_listing_caption, legacy_listing_kb, listing_caption, listing_kb
from app.config import settings
from app.db.models import Delivery, Filter, Listing, User
from app.db.session import Session
from app.utils import from_local, to_local, utcnow

log = logging.getLogger(__name__)

BATCH = 100
MAX_AGE = timedelta(hours=24)
_lock = asyncio.Lock()


def is_night(now_utc: datetime | None = None) -> bool:
    h = to_local(now_utc or utcnow(), settings.tz).hour
    return h >= settings.night_start_hour or h < settings.night_end_hour


def night_end_utc(now_utc: datetime | None = None) -> datetime:
    local = to_local(now_utc or utcnow(), settings.tz).replace(tzinfo=None)
    end = local.replace(hour=settings.night_end_hour, minute=0, second=0, microsecond=0)
    if local.hour >= settings.night_end_hour:
        end += timedelta(days=1)
    return from_local(end, settings.tz)


async def _send_card(bot: Bot, user: User, listing: Listing, caption: str, kb) -> None:
    if listing.photo_url:
        try:
            await bot.send_photo(user.id, listing.photo_url, caption=caption, reply_markup=kb)
            return
        except TelegramBadRequest as e:  # bad/unreachable photo -> text only
            log.info("photo failed for listing %s: %s", listing.id, e)
    await bot.send_message(user.id, caption, reply_markup=kb, disable_web_page_preview=False)


async def send_listing(bot: Bot, user: User, listing: Listing, filter_name: str | None) -> None:
    lang = user.lang or "en"
    try:
        caption = listing_caption(listing, lang, filter_name)
        kb = listing_kb(listing, lang)
        await _send_card(bot, user, listing, caption, kb)
    except TelegramBadRequest as e:
        # Telegram refused the new format (too long, bad markup...): send the old card instead
        log.warning("new alert format refused for listing %s: %s; sending the old one", listing.id, e)
        await _send_card(bot, user, listing, legacy_listing_caption(listing, lang, filter_name),
                         legacy_listing_kb(listing, lang))


async def dispatch(bot: Bot) -> int:
    if _lock.locked():
        return 0
    async with _lock:
        return await _dispatch(bot)


async def _dispatch(bot: Bot) -> int:
    now = utcnow()
    night = is_night(now)
    sent = 0
    async with Session() as s:
        rows = (await s.execute(
            select(Delivery, User, Listing)
            .join(User, User.id == Delivery.user_id)
            .join(Listing, Listing.id == Delivery.listing_id)
            .where(Delivery.status == "pending", Delivery.due_at <= now)
            .order_by(Delivery.due_at)
            .limit(BATCH)
        )).all()
        if not rows:
            return 0
        filter_ids = {d.filter_id for d, _, _ in rows if d.filter_id}
        fnames = {}
        if filter_ids:
            fnames = dict((await s.execute(
                select(Filter.id, Filter.name).where(Filter.id.in_(filter_ids))
            )).all())

        blocked_users: set[int] = set()
        for d, user, listing in rows:
            if user.id in blocked_users or user.is_blocked or user.paused:
                d.status = "skipped"
                continue
            if now - d.due_at > MAX_AGE:
                d.status = "skipped"
                continue
            if user.night_mode and night:
                d.due_at = night_end_utc(now)  # wait until 08:00 Budapest
                continue
            try:
                await send_listing(bot, user, listing, fnames.get(d.filter_id))
            except TelegramRetryAfter as e:
                log.warning("flood control, sleeping %ss", e.retry_after)
                await s.commit()
                await asyncio.sleep(e.retry_after + 1)
                return sent
            except TelegramForbiddenError:
                user.is_blocked = True
                blocked_users.add(user.id)
                d.status = "skipped"
                continue
            except TelegramBadRequest as e:
                log.warning("send failed user=%s listing=%s: %s", user.id, listing.id, e)
                d.status = "skipped"
                continue
            d.status = "sent"
            d.sent_at = utcnow()
            sent += 1
            await asyncio.sleep(0.05)  # stay well under Telegram's ~30 msg/s limit
        await s.commit()
    if sent:
        log.info("dispatched %d notifications", sent)
    return sent


async def skip_pending(user_id: int) -> None:
    """Used when a user pauses notifications: drop the backlog."""
    async with Session() as s:
        await s.execute(
            update(Delivery)
            .where(Delivery.user_id == user_id, Delivery.status == "pending")
            .values(status="skipped")
        )
        await s.commit()
