"""/budget, /achievements, /invite, /week (flat of the week vote), /digest on/off."""
from __future__ import annotations

import re

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.i18n import t
from app.bot.ui import district_label, money, per_month
from app.db.models import User, WeeklyPick, WeeklyVote
from app.parsers.common import ROMAN_BY_NUM
from app.services import achievements, currency, market, weekly

router = Router(name="extras")
RENT_SHARE = 1 / 3  # a common rule of thumb: rent at most about a third of net income


class Budget(StatesGroup):
    waiting_income = State()


# ------------------------------------------------------------------ budget calculator

@router.message(Command("budget"))
async def cmd_budget(message: Message, state: FSMContext, lang: str) -> None:
    await state.set_state(Budget.waiting_income)
    await message.answer(t(lang, "b_ask"))


def parse_income(text: str) -> int | None:
    """Income in HUF; amounts with € / EUR, or below 20,000, are taken as euros. "900k" works too."""
    m = re.search(r"\d[\d\s.,\u00a0]*", text)
    if not m:
        return None
    num = re.sub(r"[\s\u00a0]", "", m.group(0)).rstrip(".,")
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", num):
        num = re.sub(r"[.,]", "", num)  # 900.000 / 900,000 / 900 000
    try:
        value = float(num.replace(",", "."))
    except ValueError:
        return None
    rest = text[m.end():].strip().lower()
    if rest.startswith("k"):
        value *= 1000
    low = text.lower()
    is_eur = "€" in low or "eur" in low or value < 20_000
    huf = currency.to_huf(int(value), "EUR") if is_eur else int(value)
    return huf if huf > 0 else None


def budget_text(income: int, lang: str = "en") -> str:
    budget = income * RENT_SHARE
    stats = sorted(market.district_stats(), key=lambda st: st.median_rent)
    lines = [t(lang, "b_title", b=per_month(budget, lang)), t(lang, "b_rule", i=f"{money(income, lang)} HUF"), ""]
    if not stats:
        return "\n".join(lines + [t(lang, "b_no_data")])
    fits = [st for st in stats if st.median_rent <= budget]
    over = [st for st in stats if st.median_rent > budget]
    if fits:
        lines.append(t(lang, "b_fits"))
        lines += [t(lang, "b_fit_line", d=district_label(st.district, lang), r=per_month(st.median_rent, lang))
                  for st in fits]
    else:
        lines.append(t(lang, "b_none"))
    if over:
        lines += ["", t(lang, "b_over"),
                  ", ".join(f"{ROMAN_BY_NUM[st.district]} ({money(st.median_rent, lang)})" for st in over[:8])]
    lines += ["", t(lang, "b_note", n=market.MIN_LISTINGS)]
    return "\n".join(lines)


@router.message(Budget.waiting_income, Command("cancel"))
async def budget_cancel(message: Message, state: FSMContext, lang: str) -> None:
    await state.clear()
    await message.answer(t(lang, "b_cancelled"))


@router.message(Budget.waiting_income)
async def budget_income(message: Message, state: FSMContext, lang: str) -> None:
    income = parse_income(message.text or "")
    if income is None:
        await message.answer(t(lang, "b_bad"))
        return
    await state.clear()
    await message.answer(budget_text(income, lang))


# ------------------------------------------------------------------ achievements, invite

@router.message(Command("achievements"))
async def cmd_achievements(message: Message, user: User, lang: str, session: AsyncSession) -> None:
    await message.answer(await achievements.profile_text(session, user, lang))


@router.message(Command("invite"))
async def cmd_invite(message: Message, user: User, lang: str, bot: Bot) -> None:
    me = await bot.me()
    link = f"https://t.me/{me.username}?start=ref_{user.id}"
    await message.answer(t(lang, "i_text", link=link), disable_web_page_preview=True)


async def handle_referral(session: AsyncSession, bot: Bot, user: User, payload: str | None) -> None:
    """/start ref_<id> from a new user: remember who invited them and reward the inviter."""
    if not payload or not payload.startswith("ref_") or user.lang is not None or user.referred_by:
        return
    ref = payload[4:]
    if not ref.isdigit() or int(ref) == user.id:
        return
    inviter = await session.get(User, int(ref))
    if inviter is None:
        return
    user.referred_by = inviter.id
    await session.flush()
    try:
        await bot.send_message(inviter.id, t(inviter.lang or "en", "i_joined"))
    except Exception:
        pass
    await achievements.grant(session, bot, inviter.id, "inviter")


# ------------------------------------------------------------------ flat of the week

@router.message(Command("week"))
async def cmd_week(message: Message, user: User, lang: str, session: AsyncSession) -> None:
    msg = await weekly.poll_message(session, weekly.week_id(), user.id, lang)
    if msg is None:
        await message.answer(t(lang, "w_not_yet"))
        return
    await message.answer(msg[0], reply_markup=msg[1], disable_web_page_preview=True)


@router.callback_query(F.data.startswith("wv:"))
async def cb_vote(cq: CallbackQuery, user: User, lang: str, session: AsyncSession) -> None:
    _, week, lid = cq.data.split(":")
    pick = await session.get(WeeklyPick, week)
    if pick is None or int(lid) not in pick.listing_ids or week != weekly.week_id():
        await cq.answer(t(lang, "w_over"), show_alert=True)
        return
    vote = await session.scalar(select(WeeklyVote).where(WeeklyVote.week == week, WeeklyVote.user_id == user.id))
    if vote is None:
        session.add(WeeklyVote(week=week, user_id=user.id, listing_id=int(lid)))
    else:
        vote.listing_id = int(lid)  # changing your mind is fine
    await session.commit()
    await cq.answer(t(lang, "w_counted"))
    msg = await weekly.poll_message(session, week, user.id, lang)
    if msg:
        try:
            await cq.message.edit_text(msg[0], reply_markup=msg[1], disable_web_page_preview=True)
        except Exception:
            pass


# ------------------------------------------------------------------ weekly digest on/off

@router.callback_query(F.data == "digest:off")
async def cb_digest_off(cq: CallbackQuery, user: User, lang: str, session: AsyncSession) -> None:
    user.digest_off = True
    await session.commit()
    await cq.answer(t(lang, "d_off_toast"))
    await cq.message.answer(t(lang, "d_off"))


@router.message(Command("digest"))
async def cmd_digest(message: Message, user: User, lang: str, session: AsyncSession) -> None:
    user.digest_off = not user.digest_off
    await session.commit()
    await message.answer(t(lang, "d_off" if user.digest_off else "d_on"))
