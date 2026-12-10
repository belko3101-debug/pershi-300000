"""/filters — create and edit filters with inline buttons."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.i18n import t
from app.bot.ui import (
    area_kb, confirm_delete_kb, currency_kb, districts_kb, filter_edit_kb, filter_text,
    filters_list_kb, price_kb, rooms_kb,
)
from app.config import settings
from app.db.models import Filter, User
from app.services.subscription import is_premium, max_filters

router = Router(name="filters")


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


@router.callback_query(F.data == "f:new")
async def cb_new(cq: CallbackQuery, user: User, lang: str, session: AsyncSession) -> None:
    count = await session.scalar(select(func.count()).select_from(Filter).where(Filter.user_id == user.id))
    limit = max_filters(user)
    if count >= limit:
        await cq.answer()
        await cq.message.answer(t(lang, "filter_limit", n=limit, max=settings.premium_max_filters))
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
