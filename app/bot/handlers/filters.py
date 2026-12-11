"""/filters — create and edit filters with inline buttons."""
from __future__ import annotations

import asyncio
import logging
from html import escape

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.i18n import t
from app.bot.ui import (
    area_kb, confirm_delete_kb, currency_kb, districts_kb, filter_edit_kb, filter_text,
    filters_list_kb, links_kb, links_text, price_kb, rooms_kb,
)
from app.config import settings
from app.db.models import Delivery, Filter, User
from app.services.catalog import matching_listings
from app.services.notifier import send_listing
from app.services.subscription import is_premium, max_filters
from app.utils import utcnow

log = logging.getLogger(__name__)
router = Router(name="filters")
SHOW_PAGE = 5


class RenameFilter(StatesGroup):
    waiting_name = State()


async def _user_filters(session: AsyncSession, user_id: int) -> list[Filter]:
    return list((await session.scalars(
        select(Filter).where(Filter.user_id == user_id).order_by(Filter.id)
    )).all())


def _list_text(filters: list[Filter], user: User, lang: str) -> str:
    text = t(lang, "filters_title")
    if not filters:
        return text + "\n\n" + t(lang, "filters_empty")
    active = [f for f in filters if f.active]
    if not is_premium(user) and len(active) > settings.free_max_filters:
        text += "\n\n" + t(lang, "filters_free_note", name=active[0].name)
    return text


@router.message(Command("filters"))
async def cmd_filters(message: Message, user: User, lang: str, session: AsyncSession) -> None:
    filters = await _user_filters(session, user.id)
    await message.answer(_list_text(filters, user, lang), reply_markup=filters_list_kb(filters, lang))


async def _show_editor(cq: CallbackQuery, f: Filter, lang: str) -> None:
    await cq.message.edit_text(filter_text(f, lang), reply_markup=filter_edit_kb(f, lang))


@router.message(Command("links"))
async def cmd_links(message: Message, user: User, lang: str, session: AsyncSession) -> None:
    filters = [f for f in await _user_filters(session, user.id) if f.active]
    if not filters:
        await message.answer(t(lang, "links_no_filters"))
        return
    for f in filters:
        await message.answer(links_text(f, lang), reply_markup=links_kb(f, lang), disable_web_page_preview=True)


@router.callback_query(F.data == "nudge:go")
async def cb_nudge(cq: CallbackQuery, user: User, lang: str, session: AsyncSession) -> None:
    """The button under a "come back" reminder: search links per filter, or create the first filter."""
    await cq.answer()
    filters = [f for f in await _user_filters(session, user.id) if f.active]
    if not filters:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "btn_create_filter"), callback_data="f:new")],
        ])
        await cq.message.answer(t(lang, "nudge_no_filters"), reply_markup=kb)
        return
    for f in filters:
        await cq.message.answer(links_text(f, lang), reply_markup=links_kb(f, lang), disable_web_page_preview=True)


@router.callback_query(F.data == "f:new")
async def cb_new(cq: CallbackQuery, user: User, lang: str, session: AsyncSession) -> None:
    count = await session.scalar(select(func.count()).select_from(Filter).where(Filter.user_id == user.id))
    limit = max_filters(user)
    if count >= limit:
        await cq.answer()
        key = "filter_limit" if settings.payments_enabled and not is_premium(user) else "filter_limit_free"
        await cq.message.answer(t(lang, key, n=limit, max=settings.premium_max_filters))
        return
    f = Filter(
        user_id=user.id, name=t(lang, "filter_default_name", n=count + 1), districts=[], rooms=[],
        currency="EUR", active=True,
    )
    session.add(f)
    await session.commit()
    await cq.answer()
    await _show_editor(cq, f, lang)


@router.callback_query(F.data == "f:list")
async def cb_list(cq: CallbackQuery, user: User, lang: str, session: AsyncSession) -> None:
    filters = await _user_filters(session, user.id)
    await cq.message.edit_text(_list_text(filters, user, lang), reply_markup=filters_list_kb(filters, lang))
    await cq.answer()


@router.callback_query(F.data.startswith("f:"))
async def cb_filter(
    cq: CallbackQuery, user: User, lang: str, session: AsyncSession, state: FSMContext
) -> None:
    parts = cq.data.split(":")
    action, fid = parts[1], int(parts[2])
    arg = parts[3] if len(parts) > 3 else None
    f = await session.get(Filter, fid)
    if f is None or f.user_id != user.id:
        await cq.answer("—")
        return

    msg = cq.message
    if action == "open":
        await _show_editor(cq, f, lang)
    elif action == "done":
        await session.commit()
        await cq.answer(t(lang, "filter_saved"), show_alert=False)
        filters = await _user_filters(session, user.id)
        await msg.edit_text(
            filter_text(f, lang) + "\n\n" + t(lang, "filter_saved"),
            reply_markup=filters_list_kb(filters, lang),
        )
        await show_matching(cq.bot, session, user, f, lang, offset=0)
        return
    elif action == "links":
        await cq.answer()
        await cq.bot.send_message(
            user.id, links_text(f, lang), reply_markup=links_kb(f, lang), disable_web_page_preview=True
        )
        return
    elif action in ("show", "more"):
        await cq.answer()
        await show_matching(cq.bot, session, user, f, lang, offset=int(arg or 0))
        return
    # --- districts
    elif action == "d":
        await msg.edit_text(t(lang, "pick_districts"), reply_markup=districts_kb(f, lang))
    elif action == "dt":
        d = int(arg)
        cur = set(f.districts or [])
        cur ^= {d}
        f.districts = sorted(cur)  # reassign so SQLAlchemy sees the JSON change
        await msg.edit_reply_markup(reply_markup=districts_kb(f, lang))
    elif action == "dclr":
        f.districts = []
        await msg.edit_reply_markup(reply_markup=districts_kb(f, lang))
    # --- rooms
    elif action == "r":
        await msg.edit_text(t(lang, "pick_rooms"), reply_markup=rooms_kb(f, lang))
    elif action == "rt":
        cur = set(f.rooms or [])
        cur ^= {int(arg)}
        f.rooms = sorted(cur)
        await msg.edit_reply_markup(reply_markup=rooms_kb(f, lang))
    # --- price: currency -> min -> max
    elif action == "p":
        await msg.edit_text(t(lang, "pick_currency"), reply_markup=currency_kb(f, lang))
    elif action == "pc":
        if arg != f.currency:
            f.currency = arg
            f.price_min = f.price_max = None
        await msg.edit_text(t(lang, "pick_price_min", cur=f.currency), reply_markup=price_kb(f, lang, "min"))
    elif action == "pmin":
        f.price_min = None if arg == "x" else int(arg)
        if f.price_max is not None and f.price_min is not None and f.price_max <= f.price_min:
            f.price_max = None
        await msg.edit_text(t(lang, "pick_price_max", cur=f.currency), reply_markup=price_kb(f, lang, "max"))
    elif action == "pmax":
        f.price_max = None if arg == "x" else int(arg)
        await _show_editor(cq, f, lang)
    # --- area: min -> max
    elif action == "a":
        await msg.edit_text(t(lang, "pick_area_min"), reply_markup=area_kb(f, lang, "min"))
    elif action == "amin":
        f.area_min = None if arg == "x" else int(arg)
        if f.area_max is not None and f.area_min is not None and f.area_max <= f.area_min:
            f.area_max = None
        await msg.edit_text(t(lang, "pick_area_max"), reply_markup=area_kb(f, lang, "max"))
    elif action == "amax":
        f.area_max = None if arg == "x" else int(arg)
        await _show_editor(cq, f, lang)
    # --- flags
    elif action == "fu":
        f.furnished = {None: True, True: False, False: None}[f.furnished]
        await _show_editor(cq, f, lang)
    elif action == "pe":
        f.pets = None if f.pets else True
        await _show_editor(cq, f, lang)
    elif action == "on":
        f.active = not f.active
        await _show_editor(cq, f, lang)
    # --- rename / delete
    elif action == "ren":
        await state.set_state(RenameFilter.waiting_name)
        await state.update_data(filter_id=f.id)
        await msg.answer(t(lang, "ask_rename"))
    elif action == "del":
        await msg.edit_reply_markup(reply_markup=confirm_delete_kb(f, lang))
    elif action == "delok":
        await session.delete(f)
        await session.commit()
        filters = await _user_filters(session, user.id)
        await msg.edit_text(
            t(lang, "deleted") + "\n\n" + _list_text(filters, user, lang),
            reply_markup=filters_list_kb(filters, lang),
        )
    await session.commit()
    await cq.answer()


async def show_matching(bot, session: AsyncSession, user: User, f: Filter, lang: str, offset: int) -> None:
    """Send listings already collected that match the filter, PAGE at a time."""
    items = await matching_listings(session, f)
    total = len(items)
    if total == 0:
        await bot.send_message(user.id, t(lang, "no_current", name=escape(f.name)))
        return
    chunk = items[offset: offset + SHOW_PAGE]
    if offset == 0:
        await bot.send_message(
            user.id, t(lang, "showing_now", total=total, name=escape(f.name), n=len(chunk))
        )
    now = utcnow()
    existing = {
        d.listing_id: d for d in (await session.scalars(
            select(Delivery).where(
                Delivery.user_id == user.id, Delivery.listing_id.in_([l.id for l in chunk])
            )
        )).all()
    }
    for l in chunk:
        try:
            await send_listing(bot, user, l, f.name)
        except Exception as e:  # one bad card must not stop the rest
            log.info("show_matching: card %s failed: %r", l.id, e)
            continue
        d = existing.get(l.id)
        if d is None:
            session.add(Delivery(user_id=user.id, listing_id=l.id, filter_id=f.id,
                                 status="sent", due_at=now, sent_at=now))
        else:
            d.status, d.sent_at = "sent", now
        await asyncio.sleep(0.3)
    await session.commit()

    shown = offset + len(chunk)
    footer = t(lang, "showing_more", shown=shown, total=total) + "\n"
    footer += t(lang, "showing_next_info") if shown < total else t(lang, "showing_all_done")
    if not is_premium(user):
        footer += "\n" + t(lang, "free_delay_note")
    rows = []
    if shown < total:
        rows.append([InlineKeyboardButton(
            text=t(lang, "btn_more", n=min(SHOW_PAGE, total - shown)),
            callback_data=f"f:more:{f.id}:{shown}",
        )])
    rows.append([InlineKeyboardButton(text=t(lang, "btn_links"), callback_data=f"f:links:{f.id}")])
    kb = InlineKeyboardMarkup(inline_keyboard=rows)
    await bot.send_message(user.id, footer, reply_markup=kb)


@router.message(RenameFilter.waiting_name, F.text)
async def on_rename(message: Message, user: User, lang: str, session: AsyncSession, state: FSMContext) -> None:
    data = await state.get_data()
    await state.clear()
    f = await session.get(Filter, data.get("filter_id", 0))
    if f is None or f.user_id != user.id:
        return
    f.name = message.text.strip()[:60] or f.name
    await session.commit()
    await message.answer(t(lang, "renamed"))
    await message.answer(filter_text(f, lang), reply_markup=filter_edit_kb(f, lang))
