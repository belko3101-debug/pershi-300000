"""'Come back' reminders, Hungarian language and the removal of Russian."""
from datetime import timedelta

import pytest
from sqlalchemy import text

from app.bot.i18n import LANGS, NUDGES
from app.db.models import Base, User
from app.db.session import Session, engine, init_db
from app.services import nudge
from app.utils import utcnow
from tests.fakebot import cb_update, get_dp, make_bot, msg_update

U = 777


@pytest.fixture
async def env(monkeypatch):
    monkeypatch.setattr(nudge, "is_night", lambda now=None: False)
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.drop_all)
    await init_db()
    bot, sess = make_bot()
    yield bot, sess, get_dp()


async def _set_due(uid: int, **kw) -> None:
    async with Session() as s:
        u = await s.get(User, uid)
        u.next_nudge_at = utcnow() - timedelta(minutes=1)
        for k, v in kw.items():
            setattr(u, k, v)
        await s.commit()


def test_languages():
    assert LANGS == ("uk", "en", "hu")
    assert all(len(NUDGES[lang]) >= 5 for lang in LANGS)


async def test_nudge_after_inactivity(env):
    bot, sess, dp = env
    await dp.feed_update(bot, msg_update(U, "/start", "hu"))
    await dp.feed_update(bot, cb_update(U, "lang:hu:onb"))
    async with Session() as s:
        u = await s.get(User, U)
    wait = u.next_nudge_at - utcnow()
    assert timedelta(hours=2, minutes=59) < wait <= timedelta(hours=4)

    assert await nudge.send_nudges(bot) == 0  # just active: nothing yet

    await _set_due(U)
    assert await nudge.send_nudges(bot) == 1
    msg = sess.by_name("SendMessage")[-1]
    assert msg.text in NUDGES["hu"]
    assert msg.reply_markup.inline_keyboard[0][0].callback_data == "nudge:go"
    assert await nudge.send_nudges(bot) == 0  # next one is 3-4 hours away again

    # the button: no filters yet -> offer to create one
    await dp.feed_update(bot, cb_update(U, "nudge:go"))
    reply = sess.by_name("SendMessage")[-1]
    assert "szűrő" in reply.text and reply.reply_markup.inline_keyboard[0][0].callback_data == "f:new"


async def test_no_nudge_when_paused_or_at_night(env, monkeypatch):
    bot, sess, dp = env
    await dp.feed_update(bot, msg_update(U, "/start", "uk"))
    await dp.feed_update(bot, cb_update(U, "lang:uk:onb"))

    await _set_due(U, paused=True)
    assert await nudge.send_nudges(bot) == 0

    await _set_due(U, paused=False)
    monkeypatch.setattr(nudge, "is_night", lambda now=None: True)
    assert await nudge.send_nudges(bot) == 0
    monkeypatch.setattr(nudge, "is_night", lambda now=None: False)
    assert await nudge.send_nudges(bot) == 1
    assert sess.by_name("SendMessage")[-1].text in NUDGES["uk"]


async def test_old_russian_users_and_old_schema(env):
    # a database from before this change: no next_nudge_at column, a Russian-speaking user
    async with engine.begin() as c:
        await c.execute(text("DROP TABLE users"))
        await c.execute(text("CREATE TABLE users (id BIGINT PRIMARY KEY, username VARCHAR(64), lang VARCHAR(2), "
                             "created_at DATETIME, trial_until DATETIME, premium_until DATETIME, "
                             "star_sub_charge_id VARCHAR(128), star_sub_active BOOLEAN, expiry_notified BOOLEAN, "
                             "expiry_reminded BOOLEAN, night_mode BOOLEAN, paused BOOLEAN, is_blocked BOOLEAN)"))
        await c.execute(text("INSERT INTO users (id, lang, paused, is_blocked) VALUES (1, 'ru', 0, 0)"))
    await init_db()
    async with Session() as s:
        u = await s.get(User, 1)
    assert u.lang == "uk" and u.next_nudge_at is None
