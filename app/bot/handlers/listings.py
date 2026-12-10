"""Buttons under alerts (save / hide similar) and /favorites."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.i18n import t
from app.bot.ui import fmt_int, listing_kb
from app.db.models import Delivery, Favorite, HiddenRule, Listing, User
from app.parsers.common import ROMAN_BY_NUM

router = Router(name="listings")
PAGE = 8


@router.callback_query(F.data.startswith(("fav:", "unfav:", "hide:")))
async def cb_listing(cq: CallbackQuery, user: User, lang: str, session: AsyncSession) -> None:
    action, lid = cq.data.split(":")
    listing = await session.get(Listing, int(lid))
    if listing is None:
        await cq.answer("—")
        return
    if action == "fav":
        exists = await session.scalar(
            select(Favorite.id).where(Favorite.user_id == user.id, Favorite.listing_id == listing.id)
        )
        if not exists:
            session.add(Favorite(user_id=user.id, listing_id=listing.id))
        await session.commit()
        await cq.answer(t(lang, "fav_added"))
        await cq.message.edit_reply_markup(reply_markup=listing_kb(listing, lang, is_fav=True))
    elif action == "unfav":
        await session.execute(
            delete(Favorite).where(Favorite.user_id == user.id, Favorite.listing_id == listing.id)
        )
        await session.commit()
        await cq.answer(t(lang, "fav_removed"))
        await cq.message.edit_reply_markup(reply_markup=listing_kb(listing, lang, is_fav=False))
    else:  # hide similar
        session.add(HiddenRule(
            user_id=user.id, district=listing.district, rooms=listing.rooms, area=listing.area,
            price_huf=listing.price_huf, fingerprint=listing.fingerprint,
        ))
        # also drop already-queued similar ones
        from app.services.matching import matches_hidden
        rule = HiddenRule(district=listing.district, rooms=listing.rooms, area=listing.area,
                          price_huf=listing.price_huf, fingerprint=listing.fingerprint)
        pending = (await session.execute(
            select(Delivery, Listing).join(Listing, Listing.id == Delivery.listing_id)
            .where(Delivery.user_id == user.id, Delivery.status == "pending")
        )).all()
        for d, l in pending:
            if matches_hidden(l, rule):
                d.status = "skipped"
        await session.commit()
        await cq.answer(t(lang, "hidden"), show_alert=True)


async def _favorites_page(session: AsyncSession, user: User, lang: str, page: int):
    total = await session.scalar(select(func.count()).select_from(Favorite).where(Favorite.user_id == user.id))
    if not total:
        return t(lang, "favorites_empty"), None
    rows = (await session.execute(
        select(Favorite, Listing).join(Listing, Listing.id == Favorite.listing_id)
        .where(Favorite.user_id == user.id).order_by(Favorite.created_at.desc())
        .offset(page * PAGE).limit(PAGE)
    )).all()
    lines = [t(lang, "favorites_title", n=total), ""]
    kb = InlineKeyboardBuilder()
    for i, (_, l) in enumerate(rows, start=page * PAGE + 1):
        bits = [f"{fmt_int(l.price_huf)} HUF" if l.price_huf else "?"]
        if l.district:
            bits.append(f"{ROMAN_BY_NUM[l.district]}.")
        if l.rooms is not None:
            bits.append(f"{l.rooms}🚪")
        if l.area:
            bits.append(f"{fmt_int(l.area)} m²")
        lines.append(f'{i}. <a href="{l.url}">{" · ".join(bits)}</a>')
        kb.button(text=f"✖️ {i}", callback_data=f"favrm:{l.id}:{page}")
    kb.adjust(4)
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"favs:{page - 1}"))
    if (page + 1) * PAGE < total:
        nav.append(InlineKeyboardButton(text="➡️", callback_data=f"favs:{page + 1}"))
    if nav:
        kb.row(*nav)
    return "\n".join(lines), kb.as_markup()


@router.message(Command("favorites"))
async def cmd_favorites(message: Message, user: User, lang: str, session: AsyncSession) -> None:
    text, kb = await _favorites_page(session, user, lang, 0)
    await message.answer(text, reply_markup=kb, disable_web_page_preview=True)


@router.callback_query(F.data.startswith(("favs:", "favrm:")))
async def cb_favorites(cq: CallbackQuery, user: User, lang: str, session: AsyncSession) -> None:
    parts = cq.data.split(":")
    if parts[0] == "favrm":
        await session.execute(
            delete(Favorite).where(Favorite.user_id == user.id, Favorite.listing_id == int(parts[1]))
        )
        await session.commit()
        page = int(parts[2])
    else:
        page = int(parts[1])
    text, kb = await _favorites_page(session, user, lang, page)
    if kb is None and page > 0:
        text, kb = await _favorites_page(session, user, lang, page - 1)
    await cq.message.edit_text(text, reply_markup=kb, disable_web_page_preview=True)
    await cq.answer()
