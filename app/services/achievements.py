"""Achievements: small badges for using the bot. Granted once, announced with a short message."""
from __future__ import annotations

import logging

from aiogram import Bot
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Achievement, Favorite, GameStats, User

log = logging.getLogger(__name__)

# code -> (badge, how to get it)
ACHIEVEMENTS: dict[str, tuple[str, str]] = {
    "first_save": ("❤️ First save", "Save your first flat"),
    "saves_10": ("📚 Collector", "Save 10 flats"),
    "deal_hunter": ("🟢 Deal hunter", "Save a flat priced 5% or more below market"),
    "first_template": ("✉️ First contact", "Open a message template for an owner"),
    "first_game": ("🎮 First game", "Play any game"),
    "points_100": ("💯 Hundred club", "Earn 100 game points"),
    "hl_streak_5": ("🔥 On fire", "Get 5 in a row in Higher or lower"),
    "scam_5": ("🕵️ Scam detective", "Spot 5 scam traps"),
    "inviter": ("🤝 Better together", "Invite a friend who starts the bot"),
}


async def grant(session: AsyncSession, bot: Bot | None, user_id: int, code: str) -> bool:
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
            badge, how = ACHIEVEMENTS[code]
            await bot.send_message(user_id, f"🏆 <b>Achievement unlocked: {badge}</b>\n{how}. See all: /achievements")
        return True
    except Exception as e:
        log.info("achievement %s for %s failed: %r", code, user_id, e)
        return False


async def after_save(session: AsyncSession, bot: Bot | None, user_id: int, green: bool) -> None:
    await grant(session, bot, user_id, "first_save")
    if green:
        await grant(session, bot, user_id, "deal_hunter")
    n = await session.scalar(select(func.count()).select_from(Favorite).where(Favorite.user_id == user_id))
    if n and n >= 10:
        await grant(session, bot, user_id, "saves_10")


async def after_game(session: AsyncSession, bot: Bot | None, stats: GameStats) -> None:
    await grant(session, bot, stats.user_id, "first_game")
    if stats.points >= 100:
        await grant(session, bot, stats.user_id, "points_100")
    if stats.hl_best >= 5:
        await grant(session, bot, stats.user_id, "hl_streak_5")
    if stats.scam_solved >= 5:
        await grant(session, bot, stats.user_id, "scam_5")


async def profile_text(session: AsyncSession, user: User) -> str:
    have = set((await session.scalars(select(Achievement.code).where(Achievement.user_id == user.id))).all())
    stats = await session.get(GameStats, user.id)
    friends = await session.scalar(select(func.count()).select_from(User).where(User.referred_by == user.id))
    lines = [f"🏆 <b>My achievements</b> ({len(have)}/{len(ACHIEVEMENTS)})", ""]
    for code, (badge, how) in ACHIEVEMENTS.items():
        lines.append(f"{'✅' if code in have else '🔒'} {badge} — {how}")
    lines += ["", f"🎮 Game points: {stats.points if stats else 0}"
              + (f" · best streak in Higher or lower: {stats.hl_best}" if stats and stats.hl_best else ""),
              f"🤝 Friends invited: {friends or 0} · /invite"]
    return "\n".join(lines)
