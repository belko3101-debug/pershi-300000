"""A fake Telegram Bot API session: records calls, returns plausible objects."""
from __future__ import annotations

import itertools
import time

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.base import BaseSession
from aiogram.enums import ParseMode
from aiogram.methods import TelegramMethod
from aiogram.types import Chat, Message, Update, User as TgUser

_ids = itertools.count(100)


class FakeSession(BaseSession):
    def __init__(self):
        super().__init__()
        self.calls: list[TelegramMethod] = []

    async def make_request(self, bot, method, timeout=None):
        self.calls.append(method)
        rt = method.__returning__
        name = type(method).__name__
        if name in {"SendMessage", "SendPhoto", "EditMessageText", "EditMessageReplyMarkup",
                    "CopyMessage", "SendInvoice"}:
            chat_id = getattr(method, "chat_id", None) or 1
            if name == "CopyMessage":
                from aiogram.types import MessageId
                return MessageId(message_id=next(_ids))
            return Message(message_id=next(_ids), date=int(time.time()),
                           chat=Chat(id=int(chat_id), type="private"),
                           text=getattr(method, "text", None) or getattr(method, "caption", None))
        if name == "CreateInvoiceLink":
            return "https://t.me/$fakeinvoice"
        if name == "GetMe":
            return TgUser(id=42, is_bot=True, first_name="Bot", username="budaflats_bot")
        return True

    async def stream_content(self, *a, **k):  # pragma: no cover
        yield b""

    async def close(self):
        pass

    def by_name(self, name):
        return [c for c in self.calls if type(c).__name__ == name]


def make_bot() -> tuple[Bot, FakeSession]:
    s = FakeSession()
    return Bot("123456:TEST", session=s, default=DefaultBotProperties(parse_mode=ParseMode.HTML)), s


_uid = itertools.count(1)


def msg_update(user_id: int, text: str, lang_code="en") -> Update:
    return Update.model_validate({
        "update_id": next(_uid),
        "message": {
            "message_id": next(_ids), "date": int(time.time()),
            "chat": {"id": user_id, "type": "private"},
            "from": {"id": user_id, "is_bot": False, "first_name": "U", "language_code": lang_code},
            "text": text,
            **({"entities": [{"type": "bot_command", "offset": 0, "length": len(text.split()[0])}]}
               if text.startswith("/") else {}),
        },
    })


def cb_update(user_id: int, data: str) -> Update:
    return Update.model_validate({
        "update_id": next(_uid),
        "callback_query": {
            "id": str(next(_ids)), "chat_instance": "x", "data": data,
            "from": {"id": user_id, "is_bot": False, "first_name": "U"},
            "message": {"message_id": 5, "date": int(time.time()),
                        "chat": {"id": user_id, "type": "private"}, "text": "x"},
        },
    })


_dp = None


def get_dp():
    """Routers are module-level and can be attached only once, so share one dispatcher."""
    global _dp
    if _dp is None:
        from app.main import build_dispatcher
        _dp = build_dispatcher()
    return _dp
