"""Weekly jobs: "Flat of the week" vote (Friday) and the weekly digest (Sunday)."""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta
from html import escape
from statistics import median

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.i18n import t
from app.bot.ui import district_label, per_m2, per_month
from app.config import settings
from app.db.models import Delivery, Listing, User, WeeklyPick, WeeklyVote
from app.db.session import Session
from app.services.market import MIN_LISTINGS, district_stat, price_per_m2, scam_reasons
from app.utils import to_local, utcnow

log = logging.getLogger(__name__)
PICKS = 5


def week_id(dt=None) -> str:
    y, w, _ = to_local(dt or utcnow(), settings.tz).isocalendar()
    return f"{y}-W{w:02d}"


def below_market(l: Listing) -> float | None:
    """How far below the district median per m² (0.12 = 12% below); None without data."""
    st = district_stat(l.district)
    ppm2 = price_per_m2(l.price_huf, l.area)
    if not st or not ppm2:
        return None
    return (st.median_ppm2 - ppm2) / st.median_ppm2


async def best_finds(session: AsyncSession, days: int = 7, n: int = PICKS) -> list[tuple[Listing, float]]:
    """The listings of the last days most below their district median (5%+), photos, no scam signs."""
    rows = (await session.scalars(select(Listing).where(
        Listing.first_seen_at > utcnow() - timedelta(days=days), Listing.price_huf > 0, Listing.area > 0,
        Listing.district.is_not(None), Listing.photo_url.is_not(None),
    ))).all()
    out, seen = [], set()
    for l in rows:
        d = below_market(l)
        if d is None or d < 0.05 or scam_reasons(l):
            continue
        if l.fingerprint and l.fingerprint in seen:
            continue
        if l.fingerprint:
            seen.add(l.fingerprint)
        out.append((l, d))
    out.sort(key=lambda x: -x[1])
    return out[:n]


def _line(i: int, l: Listing, below: float | None, lang: str = "en") -> str:
    bits = [per_month(l.price_huf, lang), district_label(l.district, lang), f"{round(l.area)} m²"]
    tail = f" · {t(lang, 'w_below', pct=round(below * 100))}" if below and below >= 0.05 else ""
    return f'{i}. <a href="{escape(l.url, quote=True)}">{" · ".join(bits)}</a>{tail}'


async def results(session: AsyncSession, week: str) -> tuple[Listing, int] | None:
    """The winner of a week's vote and its votes."""
    row = (await session.execute(
        select(WeeklyVote.listing_id, func.count()).where(WeeklyVote.week == week)
        .group_by(WeeklyVote.listing_id).order_by(func.count().desc(), WeeklyVote.listing_id).limit(1)
    )).first()
    if not row:
        return None
    l = await session.get(Listing, row[0])
    return (l, row[1]) if l else None


async def winner_line(session: AsyncSession, week: str, lang: str = "en") -> str | None:
    r = await results(session, week)
    if not r:
        return None
    l, votes = r
    return t(lang, "w_winner", n=votes, line=_line(1, l, below_market(l), lang)[3:])


async def poll_message(session: AsyncSession, week: str, me: int | None = None,
                       lang: str = "en") -> tuple[str, InlineKeyboardMarkup] | None:
    pick = await session.get(WeeklyPick, week)
    if not pick or not pick.listing_ids:
        return None
    listings = [await session.get(Listing, lid) for lid in pick.listing_ids]
    counts = dict((await session.execute(
        select(WeeklyVote.listing_id, func.count()).where(WeeklyVote.week == week).group_by(WeeklyVote.listing_id)
    )).all())
    mine = await session.scalar(select(WeeklyVote.listing_id).where(
        WeeklyVote.week == week, WeeklyVote.user_id == me)) if me else None
    lines = [t(lang, "w_title"), t(lang, "w_sub"), ""]
    buttons = []
    for i, l in enumerate(listings, start=1):
        if l is None:
            continue
        votes = counts.get(l.id, 0)
        lines.append(_line(i, l, below_market(l), lang) + f" · 🗳 {votes}")
        buttons.append(InlineKeyboardButton(text=f"{'✅' if mine == l.id else '🗳'} {i}",
                                            callback_data=f"wv:{week}:{l.id}"))
    lines += ["", t(lang, "w_footer")]
    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=[buttons])


async def _audience(session: AsyncSession) -> list[User]:
    return list((await session.scalars(select(User).where(
        User.is_blocked.is_(False), User.paused.is_(False), User.lang.is_not(None),
    ))).all())


async def _broadcast(bot: Bot, users: list[User], build) -> int:
    sent = 0
    for u in users:
        try:
            msg = await build(u)
            if msg:
                text, kb = msg
                await bot.send_message(u.id, text, reply_markup=kb, disable_web_page_preview=True)
                sent += 1
        except TelegramForbiddenError:
            u.is_blocked = True
        except Exception as e:
            log.info("weekly message to %s failed: %r", u.id, e)
        await asyncio.sleep(0.05)
    return sent


async def post_flat_of_week(bot: Bot) -> int:
    week = week_id()
    last_week = week_id(utcnow() - timedelta(days=7))
    async with Session() as s:
        if await s.get(WeeklyPick, week) is None:
            finds = await best_finds(s)
            if not finds:
                log.info("flat of the week: no candidates")
                return 0
            s.add(WeeklyPick(week=week, listing_ids=[l.id for l, _ in finds]))
            await s.flush()
        async def build(u: User):
            lang = u.lang or "en"
            msg = await poll_message(s, week, u.id, lang)
            winner = await winner_line(s, last_week, lang)
            if msg and winner:
                return winner + "\n\n" + msg[0], msg[1]
            return msg
        sent = await _broadcast(bot, await _audience(s), build)
        await s.commit()
    log.info("flat of the week sent to %d users", sent)
    return sent


async def median_changes(session: AsyncSession, lang: str = "en") -> list[str]:
    """Districts where the median HUF/m² moved most: last 7 days vs the 7 days before."""
    now = utcnow()
    rows = (await session.execute(select(Listing.district, Listing.price_huf, Listing.area, Listing.first_seen_at)
                                  .where(Listing.first_seen_at > now - timedelta(days=14),
                                         Listing.district.is_not(None), Listing.price_huf > 0, Listing.area > 0))).all()
    cur: dict[int, list[float]] = {}
    prev: dict[int, list[float]] = {}
    for d, p, a, seen in rows:
        (cur if seen > now - timedelta(days=7) else prev).setdefault(d, []).append(p / a)
    changes = []
    for d in cur:
        if len(cur[d]) >= MIN_LISTINGS and len(prev.get(d, [])) >= MIN_LISTINGS:
            m_now, m_before = median(cur[d]), median(prev[d])
            changes.append((abs(m_now / m_before - 1), d, m_now, m_now / m_before - 1))
    changes.sort(reverse=True)
    out = []
    for _, d, m_now, ch in changes[:5]:
        arrow = "▲" if ch > 0.005 else "▼" if ch < -0.005 else "▶"
        out.append(f"{district_label(d, lang)}: {per_m2(m_now, lang)} ({arrow} {abs(round(ch * 100))}%)")
    return out


async def digest_text(session: AsyncSession, user: User) -> str:
    lang = user.lang or "en"
    week_ago = utcnow() - timedelta(days=7)
    total = await session.scalar(select(func.count()).select_from(Listing).where(Listing.first_seen_at > week_ago))
    mine = await session.scalar(select(func.count()).select_from(Delivery).where(
        Delivery.user_id == user.id, Delivery.status == "sent", Delivery.sent_at > week_ago))
    lines = [t(lang, "d_title"), "", t(lang, "d_new", n=total or 0), t(lang, "d_mine", n=mine or 0)]
    changes = await median_changes(session, lang)
    lines += ["", t(lang, "d_changes")]
    lines += changes or [t(lang, "d_no_changes")]
    finds = await best_finds(session, n=1)
    if finds:
        l, d = finds[0]
        lines += ["", t(lang, "d_best"), _line(1, l, d, lang)[3:]]
    winner = await winner_line(session, week_id(utcnow() - timedelta(days=7)), lang)
    if winner:
        lines += ["", winner]
    if await session.get(WeeklyPick, week_id()):
        lines += ["", t(lang, "d_vote")]
    lines += ["", t(lang, "d_game")]
    return "\n".join(lines)


def digest_kb(lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=t(lang, "d_btn_off"), callback_data="digest:off"),
    ]])


async def send_digest(bot: Bot) -> int:
    async with Session() as s:
        users = [u for u in await _audience(s) if not u.digest_off]

        async def build(u: User):
            return await digest_text(s, u), digest_kb(u.lang or "en")
        sent = await _broadcast(bot, users, build)
        await s.commit()
    log.info("weekly digest sent to %d users", sent)
    return sent
