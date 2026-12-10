"""Admin commands (only for ADMIN_ID): /stats, /parsers, /broadcast, /refund."""
from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramForbiddenError, TelegramRetryAfter
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import Delivery, Filter, Listing, ParserStatus, Payment, User
from app.db.session import Session
from app.parsers import get_parsers
from app.utils import utcnow

log = logging.getLogger(__name__)
router = Router(name="admin")
router.message.filter(F.from_user.id == settings.admin_id)
router.callback_query.filter(F.from_user.id == settings.admin_id)


class Broadcast(StatesGroup):
    waiting_message = State()


def _ago(dt) -> str:
    if dt is None:
        return "never"
    mins = int((utcnow() - dt).total_seconds() // 60)
    return f"{mins} min ago" if mins < 120 else f"{mins // 60} h ago"


async def parsers_report(session: AsyncSession) -> str:
    lines = ["<b>Parsers</b>"]
    statuses = {s.source: s for s in (await session.scalars(select(ParserStatus))).all()}
    for name, p in get_parsers().items():
        st = statuses.get(name)
        if st is None:
            lines.append(f"• {p.display_name}: not run yet")
            continue
        icon = "✅" if st.consecutive_failures == 0 else ("⚠️" if st.consecutive_failures < settings.alert_after_failures else "❌")
        lines.append(
            f"{icon} {p.display_name}: last success {_ago(st.last_success_at)}, "
            f"last run {_ago(st.last_run_at)}, found {st.last_count}, new {st.last_new}"
        )
        if st.last_error:
            lines.append(f"   <code>{st.last_error[:200]}</code>")
    return "\n".join(lines)


@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    await message.answer(
        "<b>Admin</b>\n/stats — users, subscriptions, listings, revenue\n/parsers — parser status\n"
        "/broadcast — message to all users\n/refund &lt;user_id&gt; &lt;charge_id&gt; — refund Stars"
    )


@router.message(Command("stats"))
async def cmd_stats(message: Message, session: AsyncSession) -> None:
    now = utcnow()
    day = now - timedelta(days=1)
    month = now - timedelta(days=30)
    q = lambda stmt: session.scalar(stmt)  # noqa: E731
    users = await q(select(func.count()).select_from(User))
    onboarded = await q(select(func.count()).select_from(User).where(User.lang.is_not(None)))
    blocked = await q(select(func.count()).select_from(User).where(User.is_blocked.is_(True)))
    new_users = await q(select(func.count()).select_from(User).where(User.created_at > day))
    premium = await q(select(func.count()).select_from(User).where(User.premium_until > now))
    trial = await q(select(func.count()).select_from(User).where(
        User.trial_until > now, or_(User.premium_until.is_(None), User.premium_until <= now)))
    autorenew = await q(select(func.count()).select_from(User).where(User.star_sub_active.is_(True)))
    with_filters = await q(select(func.count(func.distinct(Filter.user_id))).where(Filter.active.is_(True)))
    listings_day = await q(select(func.count()).select_from(Listing).where(Listing.first_seen_at > day))
    by_source = (await session.execute(
        select(Listing.source, func.count()).where(Listing.first_seen_at > day).group_by(Listing.source)
    )).all()
    sent_day = await q(select(func.count()).select_from(Delivery).where(Delivery.sent_at > day))
    stars_total = await q(select(func.coalesce(func.sum(Payment.stars), 0)).where(Payment.refunded.is_(False)))
    stars_month = await q(select(func.coalesce(func.sum(Payment.stars), 0)).where(
        Payment.refunded.is_(False), Payment.created_at > month))
    stars_day = await q(select(func.coalesce(func.sum(Payment.stars), 0)).where(
        Payment.refunded.is_(False), Payment.created_at > day))
    src = ", ".join(f"{s}: {c}" for s, c in by_source) or "—"
    text = (
        "<b>📊 Stats</b>\n\n"
        f"Users: {users} (onboarded {onboarded}, blocked bot {blocked}, +{new_users} in 24h)\n"
        f"Users with active filters: {with_filters}\n"
        f"Active paid subscriptions: {premium} (auto-renew {autorenew})\n"
        f"On trial: {trial}\n\n"
        f"New listings in 24h: {listings_day} ({src})\n"
        f"Alerts sent in 24h: {sent_day}\n\n"
        f"Revenue: {stars_day} ⭐ / 24h, {stars_month} ⭐ / 30d, {stars_total} ⭐ total\n\n"
        + await parsers_report(session)
    )
    await message.answer(text)


@router.message(Command("parsers"))
async def cmd_parsers(message: Message, session: AsyncSession) -> None:
    await message.answer(await parsers_report(session))


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, state: FSMContext) -> None:
    await state.set_state(Broadcast.waiting_message)
    await message.answer("Send the message to broadcast (text, photo, anything). /cancel to abort.")


@router.message(Command("cancel"))
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Canceled.")


@router.message(Broadcast.waiting_message)
async def on_broadcast_message(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await state.update_data(chat_id=message.chat.id, message_id=message.message_id)
    n = await session.scalar(select(func.count()).select_from(User).where(User.is_blocked.is_(False)))
    await message.answer(
        f"Send this to {n} users?",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text="✅ Send", callback_data="bc:go"),
            InlineKeyboardButton(text="✖️ Cancel", callback_data="bc:no"),
        ]]),
    )


@router.callback_query(F.data.startswith("bc:"))
async def cb_broadcast(cq: CallbackQuery, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    await state.clear()
    if cq.data == "bc:no" or "message_id" not in data:
        await cq.message.edit_text("Canceled.")
        return
    await cq.message.edit_text("Broadcast started…")
    asyncio.create_task(_run_broadcast(bot, data["chat_id"], data["message_id"], cq.from_user.id))


async def _run_broadcast(bot: Bot, from_chat: int, message_id: int, admin_chat: int) -> None:
    async with Session() as s:
        ids = (await s.scalars(select(User.id).where(User.is_blocked.is_(False)))).all()
    ok = failed = 0
    for uid in ids:
        try:
            await bot.copy_message(uid, from_chat, message_id)
            ok += 1
        except TelegramRetryAfter as e:
            await asyncio.sleep(e.retry_after + 1)
            try:
                await bot.copy_message(uid, from_chat, message_id)
                ok += 1
            except Exception:
                failed += 1
        except TelegramForbiddenError:
            failed += 1
            async with Session() as s:
                u = await s.get(User, uid)
                if u:
                    u.is_blocked = True
                    await s.commit()
        except Exception as e:
            failed += 1
            log.info("broadcast to %s failed: %r", uid, e)
        await asyncio.sleep(0.05)
    await bot.send_message(admin_chat, f"Broadcast finished: {ok} delivered, {failed} failed.")


@router.message(Command("refund"))
async def cmd_refund(message: Message, command: CommandObject, bot: Bot, session: AsyncSession) -> None:
    args = (command.args or "").split()
    if len(args) != 2 or not args[0].isdigit():
        await message.answer("Usage: /refund <user_id> <telegram_payment_charge_id>")
        return
    uid, charge = int(args[0]), args[1]
    try:
        await bot.refund_star_payment(user_id=uid, telegram_payment_charge_id=charge)
    except Exception as e:
        await message.answer(f"Refund failed: {e}")
        return
    pay = await session.scalar(select(Payment).where(Payment.charge_id == charge))
    if pay:
        pay.refunded = True
    user = await session.get(User, uid)
    if user:
        user.premium_until = utcnow()
        user.star_sub_active = False
    await session.commit()
    await message.answer("Refunded, premium removed.")
