"""/start (language choice + onboarding), /help, /settings."""
from __future__ import annotations

from datetime import timedelta

from aiogram import F, Router
from aiogram import Bot
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.i18n import LANGS, t
from app.bot.ui import lang_kb, settings_kb, settings_text
from app.config import settings
from app.db.models import User
from app.services.notifier import skip_pending
from app.utils import utcnow

router = Router(name="common")


@router.message(CommandStart())
async def cmd_start(message: Message, user: User, lang: str, session: AsyncSession, bot: Bot,
                    command: CommandObject) -> None:
    try:  # invite links: /start ref_<id>
        from app.bot.handlers.extras import handle_referral
        await handle_referral(session, bot, user, command.args)
    except Exception:
        pass
    if user.lang is None:
        await message.answer(t(lang, "choose_lang"), reply_markup=lang_kb(onboarding=True))
        return
    await message.answer(t(user.lang, "welcome_back"))


@router.callback_query(F.data.startswith("lang:"))
async def cb_lang(cq: CallbackQuery, user: User, session: AsyncSession) -> None:
    parts = cq.data.split(":")
    new_lang = parts[1] if parts[1] in LANGS else "en"
    onboarding = len(parts) > 2 and parts[2] == "onb"
    first_time = user.lang is None
    user.lang = new_lang
    if first_time and user.trial_until is None:
        user.trial_until = utcnow() + timedelta(days=settings.trial_days)
    await session.commit()
    await cq.answer(t(new_lang, "lang_set"))
    if onboarding and first_time:
        kb = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text=t(new_lang, "btn_create_filter"), callback_data="f:new")
        ]])
        extra = (t(new_lang, "welcome_trial", days=settings.trial_days) if settings.payments_enabled
                 else t(new_lang, "welcome_free"))
        await cq.message.edit_text(t(new_lang, "welcome", extra=extra), reply_markup=kb)
    elif onboarding:
        await cq.message.edit_text(t(new_lang, "welcome_back"))
    else:
        await cq.message.edit_text(settings_text(user, new_lang), reply_markup=settings_kb(user, new_lang))


@router.message(Command("help"))
async def cmd_help(message: Message, lang: str) -> None:
    plans = t(lang, "help_plans", max_filters=settings.premium_max_filters) if settings.payments_enabled else ""
    await message.answer(t(lang, "help", interval=settings.scrape_interval_min, plans=plans))


@router.message(Command("settings"))
async def cmd_settings(message: Message, user: User, lang: str) -> None:
    await message.answer(settings_text(user, lang), reply_markup=settings_kb(user, lang))


@router.callback_query(F.data.startswith("s:"))
async def cb_settings(cq: CallbackQuery, user: User, lang: str, session: AsyncSession) -> None:
    action = cq.data.split(":", 1)[1]
    if action == "lang":
        await cq.message.edit_text(t(lang, "choose_lang"), reply_markup=lang_kb(onboarding=False))
        await cq.answer()
        return
    if action == "night":
        user.night_mode = not user.night_mode
    elif action == "pause":
        user.paused = not user.paused
        await session.commit()
        if user.paused:
            await skip_pending(user.id)
    await session.commit()
    await cq.message.edit_text(settings_text(user, lang), reply_markup=settings_kb(user, lang))
    await cq.answer()


# Registered last: anything not handled above
fallback_router = Router(name="fallback")


@fallback_router.message()
async def fallback(message: Message, user: User, lang: str) -> None:
    if user.lang is None:
        await message.answer(t(lang, "choose_lang"), reply_markup=lang_kb(onboarding=True))
    else:
        await message.answer(t(lang, "unknown"))
