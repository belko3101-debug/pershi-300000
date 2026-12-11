"""Payments switched off (the default): everything is free, Ukrainian works end to end."""
import pytest

from app.bot.i18n import LANGS, TEXTS
from app.bot.middlewares import guess_lang
from app.config import settings
from app.db.models import Base, User
from app.db.session import Session, engine, init_db
from app.services.subscription import delivery_delay, is_premium, max_filters
from tests.fakebot import cb_update, get_dp, make_bot, msg_update

U = 999


@pytest.fixture
async def free_env():
    object.__setattr__(settings, "payments_enabled", False)
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.drop_all)
    await init_db()
    bot, sess = make_bot()
    yield bot, sess, get_dp()
    object.__setattr__(settings, "payments_enabled", True)


def test_every_text_has_all_languages():
    missing = [(k, l) for k, v in TEXTS.items() for l in LANGS if not v.get(l)]
    assert missing == []


def test_guess_lang():
    assert guess_lang("uk") == "uk" and guess_lang("hu") == "hu" and guess_lang("ru") == "en" and guess_lang("de") == "en"


async def test_free_mode_ukrainian(free_env):
    bot, sess, dp = free_env
    await dp.feed_update(bot, msg_update(U, "/start", "uk"))
    picker = sess.by_name("SendMessage")[-1]
    assert "Оберіть мову" in picker.text
    assert picker.reply_markup.inline_keyboard[0][0].callback_data == "lang:uk:onb"

    await dp.feed_update(bot, cb_update(U, "lang:uk:onb"))
    welcome = sess.by_name("EditMessageText")[-1].text
    assert "Вітаю" in welcome and "безкоштовно" in welcome and "пробн" not in welcome

    async with Session() as s:
        u = await s.get(User, U)
    assert u.lang == "uk" and is_premium(u) and delivery_delay(u).total_seconds() == 0
    assert max_filters(u) == settings.premium_max_filters

    await dp.feed_update(bot, msg_update(U, "/subscription", "uk"))
    assert "безкоштовний" in sess.by_name("SendMessage")[-1].text
    await dp.feed_update(bot, cb_update(U, "sub:week"))
    assert not sess.by_name("SendInvoice")

    await dp.feed_update(bot, msg_update(U, "/help", "uk"))
    help_text = sess.by_name("SendMessage")[-1].text
    assert "/links" in help_text and "/subscription" not in help_text

    await dp.feed_update(bot, msg_update(U, "/settings", "uk"))
    assert "Українська" in sess.by_name("SendMessage")[-1].text
