"""Private mode: only the admin and approved people can use the bot."""
import pytest
from sqlalchemy import select

from app.config import settings
from app.db.models import Access, Base, Delivery, Filter, User
from app.db.session import Session, engine, init_db
from app.parsers.base import ListingData
from app.services.access import grandfather_existing_users
from app.services.scraper import _store_and_queue
from tests.fakebot import cb_update, get_dp, make_bot, msg_update

ADMIN, FRIEND, STRANGER = 1000, 4242, 5151


@pytest.fixture
async def private_env():
    object.__setattr__(settings, "access_mode", "private")
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.drop_all)
    await init_db()
    bot, sess = make_bot()
    yield bot, sess, get_dp()
    object.__setattr__(settings, "access_mode", "open")


def to(sess, uid):
    return [c for c in sess.by_name("SendMessage") if c.chat_id == uid]


async def test_request_approve_revoke(private_env):
    bot, sess, dp = private_env
    await dp.feed_update(bot, msg_update(ADMIN, "/start", "uk"))
    assert "Оберіть мову" in to(sess, ADMIN)[-1].text  # admin always gets in

    # a stranger is stopped and the admin gets a request with buttons
    await dp.feed_update(bot, msg_update(FRIEND, "/start", "uk"))
    assert "приватний бот" in to(sess, FRIEND)[-1].text
    req = to(sess, ADMIN)[-1]
    assert str(FRIEND) in req.text
    assert [b.callback_data for b in req.reply_markup.inline_keyboard[0]] == [f"acc:ok:{FRIEND}", f"acc:no:{FRIEND}"]

    # writing again does not spam the admin
    n_admin = len(to(sess, ADMIN))
    await dp.feed_update(bot, msg_update(FRIEND, "/filters", "uk"))
    assert "Запит уже в адміна" in to(sess, FRIEND)[-1].text and len(to(sess, ADMIN)) == n_admin

    # buttons pressed by someone else do nothing
    await dp.feed_update(bot, cb_update(FRIEND, f"acc:ok:{FRIEND}"))
    async with Session() as s:
        assert (await s.get(Access, FRIEND)).status == "pending"

    # admin allows -> friend is told and can use the bot
    await dp.feed_update(bot, cb_update(ADMIN, f"acc:ok:{FRIEND}"))
    assert "Доступ відкрито" in to(sess, FRIEND)[-1].text
    await dp.feed_update(bot, msg_update(FRIEND, "/start", "uk"))
    assert "Оберіть мову" in to(sess, FRIEND)[-1].text
    await dp.feed_update(bot, cb_update(FRIEND, "lang:uk:onb"))
    await dp.feed_update(bot, cb_update(FRIEND, "f:new"))

    # new flats are queued only for people with access
    async with Session() as s:
        s.add(User(id=STRANGER, lang="uk"))
        await s.flush()
        s.add(Filter(user_id=STRANGER, name="x", districts=[], rooms=[], currency="HUF", active=True))
        await s.commit()
    flat = dict(source="alberlet", price_huf=250_000, district=7, rooms=2, area=50.0)
    await _store_and_queue("alberlet", [ListingData(external_id="1", url="https://www.alberlet.hu/a_1", **flat)])
    await _store_and_queue("alberlet", [ListingData(external_id="2", url="https://www.alberlet.hu/a_2", **flat)])
    async with Session() as s:
        users = set((await s.scalars(select(Delivery.user_id))).all())
    assert FRIEND in users and STRANGER not in users

    # /users lists them, /revoke takes access away
    await dp.feed_update(bot, msg_update(ADMIN, "/users", "uk"))
    assert str(FRIEND) in to(sess, ADMIN)[-1].text
    await dp.feed_update(bot, msg_update(ADMIN, f"/revoke {FRIEND}", "uk"))
    assert "закрито" in to(sess, FRIEND)[-1].text
    await dp.feed_update(bot, msg_update(FRIEND, "/filters", "uk"))
    assert "немає" in to(sess, FRIEND)[-1].text  # "доступу до бота немає"
    await dp.feed_update(bot, msg_update(ADMIN, f"/allow {FRIEND}", "uk"))
    assert "Доступ відкрито" in to(sess, FRIEND)[-1].text


async def test_deny(private_env):
    bot, sess, dp = private_env
    await dp.feed_update(bot, msg_update(STRANGER, "/start", "en"))
    await dp.feed_update(bot, cb_update(ADMIN, f"acc:no:{STRANGER}"))
    assert "don't have access" in to(sess, STRANGER)[-1].text
    await dp.feed_update(bot, msg_update(STRANGER, "/start", "en"))
    assert "don't have access" in to(sess, STRANGER)[-1].text


async def test_existing_users_keep_access(private_env):
    async with Session() as s:
        s.add_all([User(id=FRIEND, lang="uk"), User(id=STRANGER)])  # STRANGER never finished /start
        await s.commit()
    assert await grandfather_existing_users() == 1
    assert await grandfather_existing_users() == 0  # only once
    async with Session() as s:
        assert (await s.get(Access, FRIEND)).status == "approved"
        assert await s.get(Access, STRANGER) is None
