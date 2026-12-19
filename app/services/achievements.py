"""Achievements: small badges for using the bot. Granted once, announced with a short message."""
from __future__ import annotations

import logging

from aiogram import Bot
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.i18n import t
from app.bot.i18n_extra import ACHIEVEMENT_TEXT
from app.db.models import Achievement, Favorite, GameStats, User

log = logging.getLogger(__name__)

ACHIEVEMENTS = list(ACHIEVEMENT_TEXT["en"])  # codes, in display order


def badge(code: str, lang: str) -> tuple[str, str]:
    return (ACHIEVEMENT_TEXT.get(lang) or ACHIEVEMENT_TEXT["en"])[code]


async def grant(session: AsyncSession, bot: Bot | None, user_id: int, code: str, lang: str | None = None) -> bool:
    """Give an achievement once; tell the user. Never raises: badges must not break anything."""
    try:
        exists = await session.scalar(
            select(Achievement.id).where(Achievement.user_id == user_id, Achievement.code == code)
        )
        if exists:
            return False
        session.add(Achievement(user_id=user_id, code=code))
        await session.flush()
        if bot is not None:
            if lang is None:
                u = await session.get(User, user_id)
                lang = (u.lang if u else None) or "en"
            name, how = badge(code, lang)
            await bot.send_message(user_id, t(lang, "a_unlocked", badge=name, how=how))
        return True
    except Exception as e:
        log.info("achievement %s for %s failed: %r", code, user_id, e)
        return False


async def after_save(session: AsyncSession, bot: Bot | None, user_id: int, green: bool,
                     lang: str | None = None) -> None:
    await grant(session, bot, user_id, "first_save", lang)
    if green:
        await grant(session, bot, user_id, "deal_hunter", lang)
    n = await session.scalar(select(func.count()).select_from(Favorite).where(Favorite.user_id == user_id))
    if n and n >= 10:
        await grant(session, bot, user_id, "saves_10", lang)


async def after_game(session: AsyncSession, bot: Bot | None, stats: GameStats, lang: str | None = None) -> None:
    await grant(session, bot, stats.user_id, "first_game", lang)
    if stats.points >= 100:
        await grant(session, bot, stats.user_id, "points_100", lang)
    if stats.hl_best >= 5:
        await grant(session, bot, stats.user_id, "hl_streak_5", lang)
    if stats.scam_solved >= 5:
        await grant(session, bot, stats.user_id, "scam_5", lang)


async def profile_text(session: AsyncSession, user: User, lang: str = "en") -> str:
    have = set((await session.scalars(select(Achievement.code).where(Achievement.user_id == user.id))).all())
    stats = await session.get(GameStats, user.id)
    friends = await session.scalar(select(func.count()).select_from(User).where(User.referred_by == user.id))
    lines = [t(lang, "a_title", n=len(have), total=len(ACHIEVEMENTS)), ""]
    for code in ACHIEVEMENTS:
        name, how = badge(code, lang)
        lines.append(f"{'✅' if code in have else '🔒'} {name} — {how}")
    points = t(lang, "a_points", p=stats.points if stats else 0)
    if stats and stats.hl_best:
        points += t(lang, "a_best", b=stats.hl_best)
    lines += ["", points, t(lang, "a_friends", n=friends or 0)]
    return "\n".join(lines)
