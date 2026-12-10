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
from app.db.models import Access, Delivery, Filter, Listing, ParserStatus, Payment, User
from app.db.session import Session
from app.bot.i18n import t
from app.parsers import get_parsers
from app.services.access import admin_lang, is_private
from app.services.notifier import skip_pending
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
        "/broadcast — message to all users\n/users — who has access\n/allow &lt;user_id&gt; — give access\n"
        "/revoke &lt;user_id&gt; — take access away\n/refund &lt;user_id&gt; &lt;charge_id&gt; — refund Stars"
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


# ------------------------------------------------------------------ access (private mode)

async def _set_access(session: AsyncSession, bot: Bot, uid: int, status: str) -> str:
    """Returns the name stored for the user; tells the user about the decision."""
    rec = await session.get(Access, uid)
    if rec is None:
        rec = Access(user_id=uid, name="")
        session.add(rec)
    changed = rec.status != status
    rec.status, rec.decided_at = status, utcnow()
    await session.commit()
    if status != "approved":
        await skip_pending(uid)
    if changed:
        user = await session.get(User, uid)
        lang = (user.lang if user and user.lang else None) or rec.lang or "uk"
        key = "access_granted" if status == "approved" else (
            "access_revoked" if user and user.lang else "access_denied")
        try:
            await bot.send_message(uid, t(lang, key))
        except Exception as e:
            log.info("access message to %s failed: %r", uid, e)
    return rec.name or str(uid)


@router.callback_query(F.data.startswith("acc:"))
async def cb_access(cq: CallbackQuery, bot: Bot, session: AsyncSession) -> None:
    _, action, uid = cq.data.split(":")
    status = "approved" if action == "ok" else "denied"
    name = await _set_access(session, bot, int(uid), status)
    lang = await admin_lang(session)
    await cq.message.edit_text(t(lang, "admin_access_done_ok" if status == "approved" else "admin_access_done_no",
                                 name=name, id=uid))
    await cq.answer()


def _uid_arg(command: CommandObject) -> int | None:
    arg = (command.args or "").strip().lstrip("@")
    return int(arg) if arg.isdigit() else None


@router.message(Command("allow"))
async def cmd_allow(message: Message, command: CommandObject, bot: Bot, session: AsyncSession) -> None:
    uid = _uid_arg(command)
    lang = await admin_lang(session)
    if uid is None:
        await message.answer(t(lang, "admin_access_usage"))
        return
    name = await _set_access(session, bot, uid, "approved")
    await message.answer(t(lang, "admin_access_done_ok", name=name, id=uid))


@router.message(Command("revoke"))
async def cmd_revoke(message: Message, command: CommandObject, bot: Bot, session: AsyncSession) -> None:
    uid = _uid_arg(command)
    lang = await admin_lang(session)
    if uid is None or uid == settings.admin_id:
        await message.answer(t(lang, "admin_access_usage"))
        return
    name = await _set_access(session, bot, uid, "denied")
    await message.answer(t(lang, "admin_access_done_no", name=name, id=uid))


@router.message(Command("users"))
async def cmd_users(message: Message, session: AsyncSession) -> None:
    lang = await admin_lang(session)
    rows = (await session.scalars(select(Access).order_by(Access.status, Access.created_at))).all()
    title = {"approved": "admin_users_approved", "pending": "admin_users_pending", "denied": "admin_users_denied"}
    lines = [t(lang, "admin_users_title" if is_private() else "admin_users_open")]
    for status in ("approved", "pending", "denied"):
        group = [r for r in rows if r.status == status]
        if group:
            lines.append("")
            lines.append(t(lang, title[status], n=len(group)))
            lines += [f"• {r.name or '—'} — <code>{r.user_id}</code>" for r in group]
    lines += ["", t(lang, "admin_users_help")]
    await message.answer("\n".join(lines))
