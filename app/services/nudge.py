"""Fun "come back" reminders: one message after 3-4 hours without any action of the user."""
from __future__ import annotations

import asyncio
import logging
import random
from datetime import datetime, timedelta

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import or_, select

from app.bot.i18n import NUDGES, t
from app.config import settings
from app.db.models import User
from app.db.session import Session
from app.services.notifier import is_night
from app.utils import utcnow

log = logging.getLogger(__name__)


def next_nudge_time(now: datetime | None = None) -> datetime:
    lo, hi = sorted((settings.nudge_min_hours, settings.nudge_max_hours))
    return (now or utcnow()) + timedelta(hours=random.uniform(lo, hi))


def nudge_kb(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(lang, "btn_nudge"), callback_data="nudge:go"),
         InlineKeyboardButton(text=t(lang, "btn_quick_game"), callback_data="g:price")],
    ])


async def send_nudges(bot: Bot) -> int:
    """Send a reminder to everyone whose time has come. Returns how many were sent."""
    if not settings.nudge_enabled:
        return 0
    now = utcnow()
    if is_night(now):
        return 0  # nobody wants a fun reminder at 2 a.m.; it goes out in the morning
    sent = 0
    async with Session() as s:
        users = (await s.scalars(select(User).where(
            User.is_blocked.is_(False), User.paused.is_(False), User.lang.is_not(None),
            or_(User.next_nudge_at.is_(None), User.next_nudge_at <= now),
        ))).all()
        for u in users:
            if u.next_nudge_at is None:  # existing user, first run: start counting from now
                u.next_nudge_at = next_nudge_time(now)
                continue
            u.next_nudge_at = next_nudge_time(now)
            texts = NUDGES.get(u.lang) or NUDGES["en"]
            try:
                await bot.send_message(u.id, random.choice(texts), reply_markup=nudge_kb(u.lang))
                sent += 1
            except TelegramForbiddenError:
                u.is_blocked = True
            except Exception as e:
                log.info("nudge to %s failed: %r", u.id, e)
            await asyncio.sleep(0.05)  # stay well under Telegram's broadcast limits
        await s.commit()
    if sent:
        log.info("sent %d come-back reminders", sent)
    return sent
