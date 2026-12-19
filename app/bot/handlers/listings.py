"""Buttons under alerts (save / message template / hide similar), /saved and /favorites."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from html import escape

from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from aiogram.utils.keyboard import InlineKeyboardBuilder
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.i18n import t
from app.bot.ui import district_label, fmt_int, fmt_thousands, listing_kb, per_month
from app.db.models import Delivery, Favorite, HiddenRule, Listing, User
from app.parsers.common import ROMAN_BY_NUM
from app.services import achievements, market

router = Router(name="listings")
PAGE = 8
SAVED_MAX = 20


@router.callback_query(F.data.startswith(("fav:", "unfav:", "hide:")))
async def cb_listing(cq: CallbackQuery, user: User, lang: str, session: AsyncSession) -> None:
    action, lid = cq.data.split(":")
    listing = await session.get(Listing, int(lid))
    if listing is None:
        await cq.answer(t(lang, "expired_listing"))
        return
    if action == "fav":
        exists = await session.scalar(
            select(Favorite.id).where(Favorite.user_id == user.id, Favorite.listing_id == listing.id)
        )
        if not exists:
            session.add(Favorite(user_id=user.id, listing_id=listing.id))
            await session.flush()
            diff = market.price_diff(listing)
            green = diff is not None and diff[0] <= -market.FAIR_BAND
            await achievements.after_save(session, cq.bot, user.id, green=green, lang=lang)
        await session.commit()
        await cq.answer(t(lang, "k_saved_toast"))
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


# ------------------------------------------------------------------ /saved

def saved_text(rows: list[Listing], gone: set[int] | None = None, lang: str = "en") -> str:
    if not rows:
        return t(lang, "sv_empty")
    lines = [t(lang, "sv_title", n=len(rows)), ""]
    for i, l in enumerate(rows, start=1):
        price = per_month(l.price_huf, lang) if l.price_huf else t(lang, "k_price_request")
        size = f"{fmt_int(l.area)} m²" if l.area else t(lang, "sv_no_size")
        mark = t(lang, "sv_gone") if gone and l.id in gone else ""
        lines.append(f"{i}. {price} · {district_label(l.district, lang)} · {size}{mark}")
        lines.append(f'<a href="{escape(l.url, quote=True)}">{t(lang, "k_btn_open")}</a>')
    return "\n".join(lines)


@router.message(Command("saved"))
async def cmd_saved(message: Message, user: User, lang: str, session: AsyncSession) -> None:
    rows = (await session.execute(
        select(Listing, Favorite.gone).join(Favorite, Favorite.listing_id == Listing.id)
        .where(Favorite.user_id == user.id).order_by(Favorite.created_at.desc(), Favorite.id.desc())
        .limit(SAVED_MAX)
    )).all()
    gone = {l.id for l, g in rows if g}
    await message.answer(saved_text([l for l, _ in rows], gone, lang), disable_web_page_preview=True)


# ------------------------------------------------------------------ message to the owner

def _hu_int(n: int) -> str:
    return f"{n:,}".replace(",", " ")  # 270 000


def owner_message(listing: Listing) -> tuple[str, str]:
    """Ready-to-send texts for the landlord, in English and Hungarian."""
    roman = ROMAN_BY_NUM.get(listing.district) if listing.district else None
    if listing.address:
        en_where, hu_where = f"at {listing.address}", f"({listing.address})"
    elif roman:
        article = "az" if listing.district in (1, 5) else "a"  # első, ötödik start with a vowel
        en_where, hu_where = f"in District {roman}", f"{article} {roman}. kerületben"
    else:
        en_where, hu_where = "on alberlet.hu", "az alberlet.hu-n"
    en_price = f" for {fmt_thousands(listing.price_huf)} HUF/month" if listing.price_huf else ""
    hu_price = f", havi {_hu_int(listing.price_huf)} Ft-ért" if listing.price_huf else ""
    en = (f"Hello! I saw your flat {en_where}{en_price}. Is it still available? "
          "I would love to arrange a viewing. I am a reliable tenant with a stable income. Thank you!")
    if listing.address:
        hu_flat = f"Láttam a hirdetését a lakásról {hu_where}{hu_price}."
    elif roman:
        hu_flat = f"Láttam a hirdetését {hu_where} lévő lakásról{hu_price}."
    else:
        hu_flat = f"Láttam a hirdetését {hu_where}{hu_price}."
    hu = (f"Jó napot kívánok! {hu_flat} Elérhető még? Szívesen megnézném. "
          "Megbízható bérlő vagyok, stabil jövedelemmel. Köszönöm szépen!")
    return en, hu


@router.callback_query(F.data.startswith("tpl:"))
async def cb_template(cq: CallbackQuery, user: User, lang: str, session: AsyncSession) -> None:
    listing = await session.get(Listing, int(cq.data.split(":")[1]))
    if listing is None:
        await cq.answer(t(lang, "expired_listing"), show_alert=True)
        return
    en, hu = owner_message(listing)
    # the texts for the owner stay in English and Hungarian: the landlord reads them
    text = (
        f"{t(lang, 'tpl_title')}\n\n"
        f"{t(lang, 'tpl_en')}\n<pre>{escape(en)}</pre>\n\n{t(lang, 'tpl_hu')}\n<pre>{escape(hu)}</pre>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text=t(lang, "k_btn_open"), url=listing.url)]])
    await cq.answer()
    await cq.message.answer(text, reply_markup=kb)
    await achievements.grant(session, cq.bot, user.id, "first_template", lang)
    await session.commit()
