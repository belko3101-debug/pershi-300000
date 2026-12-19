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

from app.bot.ui import fmt_thousands
from app.db.models import User, WeeklyPick, WeeklyVote
from app.parsers.common import ROMAN_BY_NUM
from app.services import achievements, currency, market, weekly

router = Router(name="extras")
RENT_SHARE = 1 / 3  # a common rule of thumb: rent at most about a third of net income


class Budget(StatesGroup):
    waiting_income = State()


# ------------------------------------------------------------------ budget calculator

@router.message(Command("budget"))
async def cmd_budget(message: Message, state: FSMContext) -> None:
    await state.set_state(Budget.waiting_income)
    await message.answer(
        "💸 <b>Budget calculator</b>\nSend your monthly <b>net income</b>, for example <code>900000</code> "
        "(HUF) or <code>2300 €</code>. I'll show which districts fit your budget, based on the bot's own data.\n"
        "/cancel to stop."
    )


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


def budget_text(income: int) -> str:
    budget = income * RENT_SHARE
    stats = sorted((st for st in market._stats.values() if st.count >= market.MIN_LISTINGS),
                   key=lambda st: st.median_rent)
    lines = [f"💸 <b>Your rent budget: about {fmt_thousands(budget)} HUF/month</b>",
             f"<i>A common rule of thumb: rent at most about a third of your net income "
             f"({fmt_thousands(income)} HUF).</i>", ""]
    if not stats:
        return "\n".join(lines + ["📊 Not enough data yet to compare districts. Try again in a few days."])
    fits = [st for st in stats if st.median_rent <= budget]
    over = [st for st in stats if st.median_rent > budget]
    if fits:
        lines.append("✅ <b>Districts where the median rent fits:</b>")
        lines += [f"District {ROMAN_BY_NUM[st.district]} — median {fmt_thousands(st.median_rent)} HUF/month"
                  for st in fits]
    else:
        lines.append("😕 The median rent is above this budget in every district with enough data. "
                     "Smaller flats or shared flats can still fit: set a max price in /filters.")
    if over:
        lines += ["", "🔺 <b>Above budget (median):</b>",
                  ", ".join(f"{ROMAN_BY_NUM[st.district]} ({fmt_thousands(st.median_rent)})" for st in over[:8])]
    lines += ["", f"<i>Medians of the last 30 days, districts with {market.MIN_LISTINGS}+ listings only.</i>",
              "Set a max price in /filters to get only flats you can afford."]
    return "\n".join(lines)


@router.message(Budget.waiting_income, Command("cancel"))
async def budget_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("OK, cancelled.")


@router.message(Budget.waiting_income)
async def budget_income(message: Message, state: FSMContext) -> None:
    income = parse_income(message.text or "")
    if income is None:
        await message.answer("Please send a number, for example <code>900000</code> or <code>2300 €</code>.")
        return
    await state.clear()
    await message.answer(budget_text(income))


# ------------------------------------------------------------------ achievements, invite

@router.message(Command("achievements"))
async def cmd_achievements(message: Message, user: User, session: AsyncSession) -> None:
    await message.answer(await achievements.profile_text(session, user))


@router.message(Command("invite"))
async def cmd_invite(message: Message, user: User, bot: Bot) -> None:
    me = await bot.me()
    link = f"https://t.me/{me.username}?start=ref_{user.id}"
    await message.answer(
        "🤝 <b>Search together!</b>\nSend this link to a friend or flatmate. When they start the bot, "
        f"you get the «🤝 Better together» achievement.\n\n{link}",
        disable_web_page_preview=True,
    )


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
        await bot.send_message(inviter.id, "🤝 A friend you invited just joined BudaFlats!")
    except Exception:
        pass
    await achievements.grant(session, bot, inviter.id, "inviter")


# ------------------------------------------------------------------ flat of the week

@router.message(Command("week"))
async def cmd_week(message: Message, user: User, session: AsyncSession) -> None:
    msg = await weekly.poll_message(session, weekly.week_id(), user.id)
    if msg is None:
        await message.answer("🏆 The «Flat of the week» vote starts on Friday evening. Check back then!")
        return
    await message.answer(msg[0], reply_markup=msg[1], disable_web_page_preview=True)


@router.callback_query(F.data.startswith("wv:"))
async def cb_vote(cq: CallbackQuery, user: User, session: AsyncSession) -> None:
    _, week, lid = cq.data.split(":")
    pick = await session.get(WeeklyPick, week)
    if pick is None or int(lid) not in pick.listing_ids:
        await cq.answer("This vote is over.", show_alert=True)
        return
    if week != weekly.week_id():
        await cq.answer("This vote is over. The new one: /week", show_alert=True)
        return
    vote = await session.scalar(select(WeeklyVote).where(WeeklyVote.week == week, WeeklyVote.user_id == user.id))
    if vote is None:
        session.add(WeeklyVote(week=week, user_id=user.id, listing_id=int(lid)))
    else:
        vote.listing_id = int(lid)  # changing your mind is fine
    await session.commit()
    await cq.answer("🗳 Vote counted!")
    msg = await weekly.poll_message(session, week, user.id)
    if msg:
        try:
            await cq.message.edit_text(msg[0], reply_markup=msg[1], disable_web_page_preview=True)
        except Exception:
            pass


# ------------------------------------------------------------------ weekly digest on/off

@router.callback_query(F.data == "digest:off")
async def cb_digest_off(cq: CallbackQuery, user: User, session: AsyncSession) -> None:
    user.digest_off = True
    await session.commit()
    await cq.answer("🔕 Weekly digest turned off")
    await cq.message.answer("🔕 The weekly digest is off. Turn it back on any time: /digest")


@router.message(Command("digest"))
async def cmd_digest(message: Message, user: User, session: AsyncSession) -> None:
    user.digest_off = not user.digest_off
    await session.commit()
    if user.digest_off:
        await message.answer("🔕 Weekly digest turned off. Send /digest again to turn it on.")
    else:
        await message.answer("🔔 Weekly digest is on: every Sunday evening you get prices by district, "
                             "the best find of the week and more. Send /digest again to turn it off.")
