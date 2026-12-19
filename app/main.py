"""Entry point: python -m app.main"""
from __future__ import annotations

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramConflictError, TelegramUnauthorizedError
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand, BotCommandScopeChat

from app.bot.handlers import admin, common, districts, extras, filters, game, listings, payments
from app.bot.middlewares import DbUserMiddleware
from app.config import settings
from app.db.session import init_db
from app.scheduler import build_scheduler

log = logging.getLogger("budaflats")

# (command, description) per language; paid-only commands are shown only with PAYMENTS_ENABLED
COMMANDS = {
    "uk": [
        ("links", "🔗 Посилання на квартири"), ("filters", "🔎 Фільтри"), ("saved", "❤️ Збережене"),
        ("districts", "📍 Путівник районами"), ("game", "🎮 Ігри про квартири"), ("week", "🏆 Квартира тижня"),
        ("budget", "💸 Калькулятор бюджету"), ("achievements", "🏅 Мої досягнення"), ("invite", "🤝 Запросити друга"),
        ("digest", "📰 Тижневий дайджест: увімк./вимк."),
        ("settings", "⚙️ Мова, нічний режим, пауза"), ("help", "❓ Допомога"), ("start", "🔄 Почати заново"),
    ],
    "en": [
        ("links", "🔗 Links to matching flats"), ("filters", "🔎 Filters"), ("saved", "My saved ❤️"),
        ("districts", "📍 Districts guide"), ("game", "🎮 Flat games"), ("week", "🏆 Flat of the week"),
        ("budget", "💸 Budget calculator"), ("achievements", "🏅 My achievements"), ("invite", "🤝 Invite a friend"),
        ("digest", "📰 Weekly digest on/off"),
        ("settings", "⚙️ Language, night mode, pause"), ("help", "❓ Help"), ("start", "🔄 Restart"),
    ],
    "hu": [
        ("links", "🔗 Linkek a lakásokhoz"), ("filters", "🔎 Szűrők"), ("saved", "❤️ Mentett lakások"),
        ("districts", "📍 Kerületkalauz"), ("game", "🎮 Lakásjátékok"), ("week", "🏆 A hét lakása"),
        ("budget", "💸 Költségvetés-kalkulátor"), ("achievements", "🏅 Jelvényeim"), ("invite", "🤝 Barát meghívása"),
        ("digest", "📰 Heti összefoglaló be/ki"),
        ("settings", "⚙️ Nyelv, éjszakai mód, szünet"), ("help", "❓ Súgó"), ("start", "🔄 Újrakezdés"),
    ],
}
PAID_COMMANDS = {
    "uk": [("subscription", "💎 Підписка"), ("paysupport", "💬 Питання щодо оплати")],
    "en": [("subscription", "💎 Plan and payment"), ("paysupport", "💬 Payment support")],
    "hu": [("subscription", "💎 Előfizetés"), ("paysupport", "💬 Kérdések a fizetésről")],
}


def commands_for(lang: str) -> list[tuple[str, str]]:
    cmds = list(COMMANDS[lang])
    if settings.payments_enabled:
        cmds[-2:-2] = PAID_COMMANDS[lang]
    return cmds


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher(storage=MemoryStorage())
    dp.update.outer_middleware(DbUserMiddleware())
    dp.include_routers(admin.router, common.router, filters.router, listings.router, districts.router,
                       game.router, extras.router, payments.router)
    dp.include_router(common.fallback_router)
    return dp


async def set_commands(bot: Bot) -> None:
    try:  # Russian was removed: drop the old Russian command menu if it is still set
        await bot.delete_my_commands(language_code="ru")
    except Exception as e:
        log.warning("could not remove the old ru command menu: %r", e)
    for lang in COMMANDS:
        await bot.set_my_commands(
            [BotCommand(command=c, description=d) for c, d in commands_for(lang)],
            language_code=None if lang == "en" else lang,
        )
    if settings.admin_id:
        admin_cmds = [BotCommand(command=c, description=d) for c, d in commands_for("en")] + [
            BotCommand(command="stats", description="Admin: stats"),
            BotCommand(command="parsers", description="Admin: parser status"),
            BotCommand(command="broadcast", description="Admin: broadcast"),
        ]
        try:
            await bot.set_my_commands(admin_cmds, scope=BotCommandScopeChat(chat_id=settings.admin_id))
        except Exception as e:  # admin has not started the bot yet
            log.warning("admin commands not set: %r", e)


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO, stream=sys.stdout,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    if not settings.bot_token:
        import os
        names = sorted(k for k in os.environ if not k.startswith(("RAILWAY_", "NIXPACKS_")))
        print("BOT_TOKEN is not set (see .env.example)", flush=True)
        print("Variables this service can see (names only): " + ", ".join(names), flush=True)
        await asyncio.sleep(60)  # avoid a fast restart loop
        raise SystemExit(1)
    left, sep, right = settings.bot_token.partition(":")
    if not (sep and left.isdigit() and right and not any(c.isspace() for c in settings.bot_token)):
        # Describe the value's shape without revealing it
        tok = settings.bot_token
        print(
            "BOT_TOKEN is not a valid token from @BotFather. Expected 123456789:ABC... "
            f"Got: length={len(tok)}, has_colon={bool(sep)}, digits_before_colon={left.isdigit()} "
            f"({len(left)} chars), has_spaces={any(c.isspace() for c in tok)}, "
            f"starts_with_at={tok.startswith('@')}, ends_with_bot={tok.lower().endswith('bot')}, "
            f"non_latin_chars={any(ord(c) > 127 for c in tok)}",
            flush=True,
        )
        print("Fix: @BotFather -> /mybots -> your bot -> API Token, copy it into BOT_TOKEN.", flush=True)
        await asyncio.sleep(60)
        raise SystemExit(1)
    if not settings.admin_id:
        log.warning("ADMIN_ID is not set: admin commands and parser alerts are disabled")

    await init_db()
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    sched = None
    try:
        me = await bot.get_me()
        log.info("Connected to Telegram as @%s", me.username)
        dp = build_dispatcher()
        await set_commands(bot)
        try:  # price labels need the medians from the first alert on
            from app.services.market import refresh_medians
            await refresh_medians()
        except Exception:
            log.exception("first median calculation failed; the hourly job will retry")
        sched = build_scheduler(bot)
        sched.start()
        log.info("BudaFlats Alert started; sources: %s", ", ".join(settings.enabled_sources))
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    except TelegramUnauthorizedError:
        print(
            "STARTUP ERROR: Telegram rejected BOT_TOKEN (Unauthorized). The token is wrong or was "
            "revoked. Get the current one: @BotFather -> /mybots -> your bot -> API Token.",
            flush=True,
        )
        await asyncio.sleep(60)
        raise SystemExit(1)
    except TelegramConflictError:
        print(
            "STARTUP ERROR: another copy of this bot is already running with the same token "
            "(second Railway service/replica or a copy on your computer). Keep only one.",
            flush=True,
        )
        await asyncio.sleep(60)
        raise SystemExit(1)
    except Exception as e:
        print(f"STARTUP ERROR: {type(e).__name__}: {e}", flush=True)
        log.exception("startup failed")
        await asyncio.sleep(60)
        raise SystemExit(1)
    finally:
        if sched is not None and sched.running:
            sched.shutdown(wait=False)
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())
