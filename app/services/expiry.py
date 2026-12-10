"""Turns premium off when it ends and tells the user (trial end, premium end, reminder)."""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from aiogram import Bot
from sqlalchemy import and_, or_, select

from app.bot.i18n import t
from app.bot.ui import fmt_dt
from app.config import settings
from app.db.models import User
from app.db.session import Session
from app.utils import utcnow

log = logging.getLogger(__name__)
RENEW_GRACE = timedelta(hours=3)  # Telegram charges renewals around the expiration moment


async def _send(bot: Bot, uid: int, text: str) -> None:
    try:
        await bot.send_message(uid, text)
    except Exception as e:
        log.info("expiry message to %s failed: %r", uid, e)
    await asyncio.sleep(0.05)


async def check_expirations(bot: Bot) -> None:
    if not settings.payments_enabled:
        return  # everything is free: no trial or premium endings to announce
    now = utcnow()
    async with Session() as s:
        users = (await s.scalars(select(User).where(
            User.is_blocked.is_(False),
            or_(
                and_(User.premium_until.is_not(None), User.expiry_notified.is_(False)),
                and_(User.premium_until.is_(None), User.trial_until.is_not(None),
                     User.trial_until <= now, User.expiry_notified.is_(False)),
            ),
        ))).all()
        for u in users:
            lang = u.lang or "en"
            if u.premium_until is None:
                u.expiry_notified = True
                await _send(bot, u.id, t(lang, "trial_ended"))
                continue
            grace = RENEW_GRACE if u.star_sub_active else timedelta(0)
            if u.premium_until + grace <= now:
                u.expiry_notified = True
                u.star_sub_active = False  # renewal did not arrive -> subscription is over
                await _send(bot, u.id, t(lang, "expired"))
            elif (not u.star_sub_active and not u.expiry_reminded
                  and u.premium_until - now <= timedelta(hours=24)):
                u.expiry_reminded = True
                await _send(bot, u.id, t(lang, "expires_soon", until=fmt_dt(u.premium_until, lang)))
        await s.commit()
