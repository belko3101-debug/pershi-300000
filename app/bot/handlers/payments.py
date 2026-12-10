"""/subscription and Telegram Stars payments.

* week  — one-time payment (sendInvoice), +7 days
* month — Stars subscription (createInvoiceLink with subscription_period=30 days),
          Telegram charges the user automatically every 30 days; every renewal arrives
          as a successful_payment with is_recurring=True.
"""
from __future__ import annotations

import logging
from datetime import UTC, datetime

from aiogram import Bot, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    LabeledPrice,
    Message,
    PreCheckoutQuery,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.i18n import t
from app.bot.ui import fmt_dt
from app.config import settings
from app.db.models import Payment, User
from app.services.subscription import (
    MONTH_SECONDS, PLANS, extend_premium, has_paid_premium, in_trial,
)

log = logging.getLogger(__name__)
router = Router(name="payments")


class PaySupport(StatesGroup):
    waiting = State()


def subscription_text(user: User, lang: str) -> str:
    if has_paid_premium(user):
        text = t(lang, "sub_premium", until=fmt_dt(user.premium_until, lang))
        text += "\n" + t(lang, "sub_autorenew_on" if user.star_sub_active else "sub_autorenew_off")
    elif in_trial(user):
        text = t(lang, "sub_trial", until=fmt_dt(user.trial_until, lang))
    else:
        text = t(lang, "sub_free")
    if not user.star_sub_active:
        text += t(lang, "sub_offer", max=settings.premium_max_filters,
                  w=settings.price_week_stars, m=settings.price_month_stars)
    return text


def subscription_kb(user: User, lang: str) -> InlineKeyboardMarkup:
    rows = []
    if user.star_sub_active:
        rows.append([InlineKeyboardButton(text=t(lang, "btn_cancel_renew"), callback_data="sub:cancel")])
    else:
        rows.append([InlineKeyboardButton(text=t(lang, "btn_buy_week", n=settings.price_week_stars),
                                          callback_data="sub:week")])
        if user.star_sub_charge_id and has_paid_premium(user):
            rows.append([InlineKeyboardButton(text=t(lang, "btn_resume_renew"), callback_data="sub:resume")])
        else:
            rows.append([InlineKeyboardButton(text=t(lang, "btn_buy_month", n=settings.price_month_stars),
                                              callback_data="sub:month")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


@router.message(Command("subscription"))
async def cmd_subscription(message: Message, user: User, lang: str) -> None:
    if not settings.payments_enabled:
        await message.answer(t(lang, "sub_disabled", max=settings.premium_max_filters))
        return
    await message.answer(subscription_text(user, lang), reply_markup=subscription_kb(user, lang))


@router.callback_query(F.data.startswith("sub:"))
async def cb_sub(cq: CallbackQuery, user: User, lang: str, bot: Bot, session: AsyncSession) -> None:
    action = cq.data.split(":")[1]
    if not settings.payments_enabled and action in ("week", "month"):
        await cq.answer(t(lang, "sub_disabled_short"), show_alert=True)
        return
    desc = t(lang, "invoice_desc", max=settings.premium_max_filters)
    if action == "week":
        await bot.send_invoice(
            chat_id=user.id, title=t(lang, "invoice_week_title"), description=desc,
            payload="week", currency="XTR",
            prices=[LabeledPrice(label="Premium 7d", amount=settings.price_week_stars)],
        )
    elif action == "month":
        link = await bot.create_invoice_link(
            title=t(lang, "invoice_month_title"), description=desc, payload="month",
            currency="XTR", prices=[LabeledPrice(label="Premium 30d", amount=settings.price_month_stars)],
            subscription_period=MONTH_SECONDS,
        )
        await cq.message.answer(
            t(lang, "month_link"),
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text=t(lang, "btn_pay", n=settings.price_month_stars), url=link)
            ]]),
        )
    elif action in ("cancel", "resume"):
        canceling = action == "cancel"
        try:
            await bot.edit_user_star_subscription(
                user_id=user.id, telegram_payment_charge_id=user.star_sub_charge_id or "",
                is_canceled=canceling,
            )
        except Exception as e:
            log.warning("edit_user_star_subscription failed for %s: %r", user.id, e)
            await cq.answer(t(lang, "renew_error"), show_alert=True)
            return
        user.star_sub_active = not canceling
        await session.commit()
        await cq.message.answer(
            t(lang, "renew_canceled", until=fmt_dt(user.premium_until, lang)) if canceling
            else t(lang, "renew_resumed")
        )
        await cq.message.edit_text(subscription_text(user, lang), reply_markup=subscription_kb(user, lang))
    await cq.answer()


@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery) -> None:
    # With payments off, new purchases are refused; renewals of existing Stars
    # subscriptions are charged by Telegram without a pre-checkout query.
    ok = settings.payments_enabled and query.invoice_payload in PLANS and query.currency == "XTR"
    await query.answer(ok=ok, error_message=None if ok else "Unknown plan")


@router.message(F.successful_payment)
async def on_paid(message: Message, user: User, lang: str, session: AsyncSession) -> None:
    sp = message.successful_payment
    plan = sp.invoice_payload if sp.invoice_payload in PLANS else "week"
    exists = await session.scalar(select(Payment.id).where(Payment.charge_id == sp.telegram_payment_charge_id))
    if exists:  # duplicate update
        return
    until = None
    if sp.subscription_expiration_date:
        until = datetime.fromtimestamp(sp.subscription_expiration_date, UTC).replace(tzinfo=None)
    new_until = extend_premium(user, PLANS[plan]["days"], until=until)
    if sp.subscription_expiration_date or sp.is_recurring:
        user.star_sub_active = True
        if sp.is_first_recurring or not user.star_sub_charge_id:
            user.star_sub_charge_id = sp.telegram_payment_charge_id
    session.add(Payment(
        user_id=user.id, plan=plan, stars=sp.total_amount, charge_id=sp.telegram_payment_charge_id,
        is_recurring=bool(sp.is_recurring), premium_until=new_until,
    ))
    await session.commit()
    renewal = bool(sp.is_recurring) and not sp.is_first_recurring
    await message.answer(t(lang, "renewed" if renewal else "paid", until=fmt_dt(new_until, lang)))
    if settings.admin_id:
        try:
            await message.bot.send_message(
                settings.admin_id,
                f"💰 {sp.total_amount} ⭐ from {user.id} (@{user.username or '-'}), plan {plan}"
                f"{' (renewal)' if renewal else ''}\ncharge: <code>{sp.telegram_payment_charge_id}</code>",
            )
        except Exception:
            pass


@router.message(Command("paysupport"))
async def cmd_paysupport(message: Message, lang: str, state: FSMContext) -> None:
    await state.set_state(PaySupport.waiting)
    await message.answer(t(lang, "paysupport"))


@router.message(PaySupport.waiting)
async def on_paysupport(message: Message, user: User, lang: str, state: FSMContext, bot: Bot) -> None:
    await state.clear()
    if settings.admin_id:
        await bot.send_message(
            settings.admin_id,
            f"🆘 Payment support from <code>{user.id}</code> (@{user.username or '-'}):",
        )
        await bot.forward_message(settings.admin_id, message.chat.id, message.message_id)
    await message.answer(t(lang, "paysupport_sent"))
