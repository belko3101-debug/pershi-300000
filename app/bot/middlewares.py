"""Opens a DB session per update and loads (or creates) the user."""
from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from aiogram.types import User as TgUser

from app.db.models import User
from app.db.session import Session
from app.services.access import handle_stranger, has_access


def guess_lang(code: str | None) -> str:
    """Telegram app language -> bot language, used until the user picks one."""
    code = (code or "").lower()
    if code.startswith("uk"):
        return "uk"
    if code.startswith(("ru", "be", "kk")):
        return "ru"
    return "en"


class DbUserMiddleware(BaseMiddleware):
    @staticmethod
    async def _refuse(event, data, session, tg_user) -> None:
        """Private mode, no access: answer messages and button taps, ignore the rest."""
        msg = getattr(event, "message", None)
        cq = getattr(event, "callback_query", None)
        if msg is None and cq is None:
            return
        text = await handle_stranger(data["bot"], session, tg_user, data["lang"], cq is not None)
        try:
            if cq is not None:
                await cq.answer(text, show_alert=True)
            else:
                await data["bot"].send_message(tg_user.id, text)
        except Exception:  # user blocked the bot etc.
            pass

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        async with Session() as session:
            data["session"] = session
            if tg_user is not None and not tg_user.is_bot:
                user = await session.get(User, tg_user.id)
                if user is None:
                    user = User(id=tg_user.id, username=tg_user.username)
                    session.add(user)
                    await session.flush()
                else:
                    user.username = tg_user.username
                    if user.is_blocked:  # they wrote to us again -> unblocked
                        user.is_blocked = False
                data["user"] = user
                data["lang"] = user.lang or guess_lang(tg_user.language_code)
                if not await has_access(session, tg_user.id):
                    await self._refuse(event, data, session, tg_user)
                    await session.commit()
                    return None
            result = await handler(event, data)
            await session.commit()
            return result
