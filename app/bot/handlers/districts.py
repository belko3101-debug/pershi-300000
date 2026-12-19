"""/districts: a short guide to popular districts with the current median rent from the bot's data."""
from __future__ import annotations

from html import escape

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.i18n import t
from app.bot.i18n_extra import GUIDE_TEXT
from app.bot.ui import district_label, per_m2, per_month
from app.db.models import Filter, User
from app.parsers.common import ROMAN_BY_NUM
from app.services.market import district_stat

router = Router(name="districts")

# General, neutral descriptions in each language (app/bot/i18n_extra.py). No numbers there:
# the only numbers shown come from the bot's own data.
GUIDE = GUIDE_TEXT["en"]


def guide(lang: str) -> dict[int, dict[str, str]]:
    return GUIDE_TEXT.get(lang) or GUIDE_TEXT["en"]


def districts_kb() -> InlineKeyboardMarkup:
    buttons = [InlineKeyboardButton(text=ROMAN_BY_NUM[d], callback_data=f"dg:{d}") for d in GUIDE]
    return InlineKeyboardMarkup(inline_keyboard=[buttons[:4], buttons[4:]])


def median_line(district: int, lang: str = "en") -> str:
    st = district_stat(district)
    if st is None:
        return t(lang, "dg_no_data")
    return t(lang, "dg_median", rent=per_month(st.median_rent, lang), ppm2=per_m2(st.median_ppm2, lang), n=st.count)


def district_card(district: int, lang: str = "en") -> str:
    g = guide(lang)[district]
    return "\n".join([
        f"📍 <b>{district_label(district, lang)} · {g['name']}</b>",
        "",
        f"{t(lang, 'dg_vibe')}: {g['vibe']}",
        f"{t(lang, 'dg_suits')}: {g['suits']}",
        f"{t(lang, 'dg_pros')}: {g['pros']}",
        f"{t(lang, 'dg_cons')}: {g['cons']}",
        "",
        median_line(district, lang),
    ])


def card_kb(district: int, lang: str = "en") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=t(lang, "dg_btn_alerts"), callback_data=f"dga:{district}")],
        [InlineKeyboardButton(text=t(lang, "dg_btn_all"), callback_data="dg:list")],
    ])


@router.message(Command("districts"))
async def cmd_districts(message: Message, lang: str) -> None:
    await message.answer(t(lang, "dg_intro"), reply_markup=districts_kb())


@router.callback_query(F.data.startswith("dg:"))
async def cb_district(cq: CallbackQuery, lang: str) -> None:
    arg = cq.data.split(":")[1]
    await cq.answer()
    if arg == "list" or not arg.isdigit() or int(arg) not in GUIDE:
        await cq.message.edit_text(t(lang, "dg_intro"), reply_markup=districts_kb())
        return
    await cq.message.edit_text(district_card(int(arg), lang), reply_markup=card_kb(int(arg), lang))


@router.callback_query(F.data.startswith("dga:"))
async def cb_district_alerts(cq: CallbackQuery, user: User, lang: str, session: AsyncSession) -> None:
    """Add the district to the user's filter (the first active one), or create a filter for it."""
    district = int(cq.data.split(":")[1])
    name = district_label(district, lang)
    filters = list((await session.scalars(
        select(Filter).where(Filter.user_id == user.id).order_by(Filter.id)
    )).all())
    f = next((f for f in filters if f.active), None) or (filters[0] if filters else None)
    if f is None:
        f = Filter(user_id=user.id, name=name, districts=[district], rooms=[], currency="EUR", active=True)
        session.add(f)
        text = t(lang, "dg_created", f=escape(name), d=name)
    elif not f.districts:
        text = t(lang, "dg_all_city", f=escape(f.name), d=name)
    elif district in f.districts:
        text = t(lang, "dg_already", f=escape(f.name), d=name)
    else:
        f.districts = sorted({*f.districts, district})  # new list so the JSON column is saved
        f.active = True
        text = t(lang, "dg_added", f=escape(f.name), d=name)
    await session.commit()
    await cq.answer(t(lang, "dg_done"))
    await cq.message.answer(text)
