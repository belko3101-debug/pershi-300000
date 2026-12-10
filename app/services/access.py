"""Private mode: only the admin, ALLOWED_USERS and people the admin approved use the bot.

A stranger who writes to the bot gets "request sent", and the admin gets a
message with Allow / Deny buttons. Approved people are stored in `access`.
"""
from __future__ import annotations

import logging
from html import escape

from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.types import User as TgUser
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.i18n import t
from app.config import settings
from app.db.models import Access, User
from app.db.session import Session
from app.utils import utcnow

log = logging.getLogger(__name__)


def is_private() -> bool:
    return settings.access_mode != "open"


def always_allowed(uid: int) -> bool:
    return uid == settings.admin_id or uid in settings.allowed_users


async def has_access(session: AsyncSession, uid: int) -> bool:
    if not is_private() or always_allowed(uid):
        return True
    rec = await session.get(Access, uid)
    return rec is not None and rec.status == "approved"


async def approved_ids(session: AsyncSession) -> set[int]:
    ids = set((await session.scalars(select(Access.user_id).where(Access.status == "approved"))).all())
    return ids | set(settings.allowed_users) | ({settings.admin_id} if settings.admin_id else set())


def display_name(tg: TgUser) -> str:
    name = " ".join(p for p in (tg.first_name, tg.last_name) if p) or "—"
    return f"{name} (@{tg.username})" if tg.username else name


async def grandfather_existing_users() -> int:
    """First start in private mode: everyone who already used the bot keeps access."""
    if not is_private():
        return 0
    async with Session() as s:
        if await s.scalar(select(func.count()).select_from(Access)):
            return 0
        users = (await s.scalars(select(User).where(User.lang.is_not(None)))).all()
        now = utcnow()
        for u in users:
            s.add(Access(user_id=u.id, status="approved", name=f"@{u.username}" if u.username else "",
                         decided_at=now))
        await s.commit()
    if users:
        log.info("private mode: %d existing users keep access", len(users))
    return len(users)


def decision_kb(uid: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Allow", callback_data=f"acc:ok:{uid}"),
        InlineKeyboardButton(text="❌ Deny", callback_data=f"acc:no:{uid}"),
    ]])


async def admin_lang(session: AsyncSession) -> str:
    admin = await session.get(User, settings.admin_id) if settings.admin_id else None
    return admin.lang if admin and admin.lang else "en"


async def handle_stranger(bot: Bot, session: AsyncSession, tg: TgUser, lang: str, is_callback: bool) -> str:
    """Records a request (first time), tells the admin, returns the text for the stranger."""
    rec = await session.get(Access, tg.id)
    if rec is None:
        rec = Access(user_id=tg.id, status="pending", name=display_name(tg)[:160], lang=lang)
        session.add(rec)
        await session.commit()
        if settings.admin_id:
            alang = await admin_lang(session)
            try:
                await bot.send_message(
                    settings.admin_id,
                    t(alang, "admin_access_request", name=escape(rec.name), id=tg.id),
                    reply_markup=decision_kb(tg.id),
                )
            except Exception as e:
                log.warning("cannot send access request to admin: %r", e)
        return t(lang, "access_requested")
    if rec.status == "denied":
        return t(lang, "access_denied")
    return t(lang, "access_pending")
