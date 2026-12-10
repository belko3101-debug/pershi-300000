"""Opens a DB session per update and loads (or creates) the user."""
from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from aiogram.types import User as TgUser

from app.db.models import User
from app.db.session import Session


class DbUserMiddleware(BaseMiddleware):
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
                data["lang"] = user.lang or ("ru" if (tg_user.language_code or "").startswith(("ru", "uk", "be", "kk")) else "en")
            result = await handler(event, data)
            await session.commit()
            return result
