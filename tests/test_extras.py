"""Games, achievements, invite, budget, flat of the week, digest, price drops, still available."""
import itertools
import time
from datetime import timedelta

import pytest
from aiogram.types import Update
from sqlalchemy import select

from app.bot.handlers.extras import budget_text, parse_income
from app.db.models import Achievement, Base, Favorite, GameStats, Listing, User, WeeklyPick, WeeklyVote
from app.db.session import Session, engine, init_db
from app.parsers.base import ListingData
from app.services import currency, game, market, watch, weekly
from app.utils import utcnow
from tests.fakebot import get_dp, make_bot, msg_update

U, FRIEND = 6100, 6200
_mid = itertools.count(10_000)


def cb(user_id: int, data: str, message_id: int | None = None) -> Update:
    """A button press on a given message (game answers are counted once per message)."""
    return Update.model_validate({
        "update_id": next(_mid),
        "callback_query": {
            "id": str(next(_mid)), "chat_instance": "x", "data": data,
            "from": {"id": user_id, "is_bot": False, "first_name": "U"},
            "message": {"message_id": message_id or next(_mid), "date": int(time.time()),
                        "chat": {"id": user_id, "type": "private"}, "text": "x"},
        },
    })


@pytest.fixture
async def env():
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.drop_all)
    await init_db()
    market._stats = {}
    bot, sess = make_bot()
    dp = get_dp()
    await dp.feed_update(bot, msg_update(U, "/start", "en"))
    await dp.feed_update(bot, cb(U, "lang:en:onb"))
    yield bot, sess, dp
    market._stats = {}


def flat(n, district=13, price=300_000, area=50.0, days=1, **kw) -> Listing:
    base = dict(source="alberlet", external_id=str(n), url=f"https://www.alberlet.hu/kiado-alberlet/x_{n}",
                title=f"Utca {n}", price_huf=price, district=district, rooms=2, area=area,
                photo_url="https://img/x.jpg", photo_count=3, address=f"Utca {n}", description="ok",
                first_seen_at=utcnow() - timedelta(days=days), price_per_m2=price / area)
    base.update(kw)
    return Listing(**base)


async def add(*ls):
    async with Session() as s:
        s.add_all(ls)
        await s.commit()
        return [l.id for l in ls]


def texts(sess) -> list[str]:
    """Texts and photo captions in the order they were sent."""
    return [getattr(c, "text", None) or getattr(c, "caption", None) or "" for c in sess.calls
            if type(c).__name__ in ("SendMessage", "SendPhoto")]


def last(sess, needle: str) -> str:
    """The newest sent text that contains needle (achievement messages may come after it)."""
    return next(x for x in reversed(texts(sess)) if needle in x)


async def stats(uid=U) -> GameStats:
    async with Session() as s:
        return await s.get(GameStats, uid)


async def badges(uid=U) -> set[str]:
    async with Session() as s:
        return set((await s.scalars(select(Achievement.code).where(Achievement.user_id == uid))).all())


def test_price_options():
    for p in (95_000, 270_000, 1_200_000):
        opts = game.price_options(p)
        assert len(opts) == 4 == len(set(opts)) and p in opts
    assert len(set(game.district_options(13))) == 4


async def test_guess_the_price(env):
    bot, sess, dp = env
    await dp.feed_update(bot, cb(U, "g:price"))
    assert "haven't collected enough flats" in sess.by_name("SendMessage")[-1].text
    (lid,) = await add(flat(1, price=270_000))
    await dp.feed_update(bot, cb(U, "g:price"))
    q = sess.by_name("SendPhoto")[-1]
    assert "Guess the price" in q.caption and "District XIII" in q.caption and "270" not in q.caption
    datas = [b.callback_data for row in q.reply_markup.inline_keyboard for b in row]
    assert f"gp:{lid}:270000" in datas and len(datas) == 4

    await dp.feed_update(bot, cb(U, f"gp:{lid}:270000", message_id=1))
    res = last(sess, "Correct!")
    assert "Correct! +10" in res and "270,000 HUF/month" in res
    await dp.feed_update(bot, cb(U, f"gp:{lid}:270000", message_id=1))  # same question again
    assert (await stats()).points == 10
    await dp.feed_update(bot, cb(U, f"gp:{lid}:200000", message_id=2))
    st = await stats()
    assert (st.points, st.games, st.correct, st.day_points) == (10, 2, 1, 10)
    assert "first_game" in await badges()


async def test_higher_lower_and_district(env):
    bot, sess, dp = env
    a, b = await add(flat(1, price=300_000, area=50), flat(2, price=300_000, area=30, district=7))
    await dp.feed_update(bot, cb(U, "g:hl"))
    q = sess.by_name("SendMessage")[-1]
    assert "per m²" in q.text and "HUF" not in q.text  # prices hidden
    for i in range(5):  # B (10,000 HUF/m²) costs more than A (6,000)
        await dp.feed_update(bot, cb(U, f"gh:{a}:{b}:1"))
    st = await stats()
    assert (st.hl_streak, st.hl_best, st.points) == (5, 5, 25)
    assert "hl_streak_5" in await badges()
    await dp.feed_update(bot, cb(U, f"gh:{b}:{a}:1"))  # wrong: A (now the 30 m² one) costs more
    st = await stats()
    assert (st.hl_streak, st.hl_best) == (0, 5)

    await dp.feed_update(bot, cb(U, f"gd:{b}:7"))
    assert "District VII" in last(sess, "Correct!")


async def test_scam_trap_and_leaderboard(env):
    bot, sess, dp = env
    await dp.feed_update(bot, cb(U, "g:scam"))
    scam = sess.by_name("SendPhoto")[-1]
    assert "made-up training example" in scam.caption and scam.photo.filename.endswith(".png")
    case = game.SCAM_CASES[0]
    for _ in range(5):
        await dp.feed_update(bot, cb(U, f"gs:0:{case.answer}"))
    assert "Never pay before you see the flat" in last(sess, "Red flag")
    assert (await stats()).scam_solved == 5 and "scam_5" in await badges()
    await dp.feed_update(bot, cb(U, f"gs:0:{(case.answer + 1) % 4}"))
    assert "Not quite" in texts(sess)[-1]

    async with Session() as s:
        s.add(GameStats(user_id=99999, points=500, day=game.today(), day_points=500))
        await s.commit()
    await dp.feed_update(bot, msg_update(U, "/game"))
    menu = sess.by_name("SendPhoto")[-1].caption
    assert "🥇 Player #9999 — 500" in menu and "🥈 You — 50" in menu and "rank today: #2" in menu


async def test_invite_and_achievements(env):
    bot, sess, dp = env
    await dp.feed_update(bot, msg_update(U, "/invite"))
    assert f"https://t.me/budaflats_bot?start=ref_{U}" in sess.by_name("SendMessage")[-1].text
    await dp.feed_update(bot, msg_update(FRIEND, f"/start ref_{U}", "en"))
    async with Session() as s:
        assert (await s.get(User, FRIEND)).referred_by == U
    assert "inviter" in await badges()
    await dp.feed_update(bot, msg_update(U, "/achievements"))
    prof = sess.by_name("SendMessage")[-1].text
    assert "✅ 🤝 Better together" in prof and "🔒 💯 Hundred club" in prof and "Friends invited: 1" in prof


async def test_saving_badges(env):
    bot, sess, dp = env
    ids = await add(*[flat(100 + i) for i in range(12)], flat(200, price=240_000))
    await market.refresh_medians()
    await dp.feed_update(bot, cb(U, f"fav:{ids[0]}"))
    assert await badges() == {"first_save"}
    await dp.feed_update(bot, cb(U, f"fav:{ids[-1]}"))  # 20% below market
    assert "deal_hunter" in await badges()
    for lid in ids[1:9]:
        await dp.feed_update(bot, cb(U, f"fav:{lid}"))
    assert "saves_10" in await badges()


def test_parse_income():
    assert parse_income("900000") == 900_000
    assert parse_income("900 000 Ft") == 900_000
    assert parse_income("900.000") == 900_000
    assert parse_income("900k") == 900_000
    assert parse_income("2300 €") == currency.to_huf(2300, "EUR")
    assert parse_income("2300") == currency.to_huf(2300, "EUR")
    assert parse_income("no idea") is None


async def test_budget(env):
    bot, sess, dp = env
    assert "Not enough data yet" in budget_text(900_000)
    await add(*[flat(i, price=300_000) for i in range(12)], *[flat(50 + i, district=5, price=450_000) for i in range(12)])
    await market.refresh_medians()
    await dp.feed_update(bot, msg_update(U, "/budget"))
    await dp.feed_update(bot, msg_update(U, "1000000"))
    out = sess.by_name("SendMessage")[-1].text
    assert "about 333,333 HUF/month" in out
    assert "District XIII — median 300,000 HUF/month" in out and "V (450,000)" in out


async def test_flat_of_the_week_and_digest(env):
    bot, sess, dp = env
    await add(*[flat(i) for i in range(12)])  # median 6,000 HUF/m²
    best, ok, scammy = await add(flat(500, price=240_000), flat(501, price=270_000),
                                 flat(502, price=200_000, photo_url=None))
    await market.refresh_medians()
    assert await weekly.post_flat_of_week(bot) == 1
    poll = sess.by_name("SendMessage")[-1]
    assert "Flat of the week" in poll.text and poll.text.index("x_500") < poll.text.index("x_501")
    assert "x_502" not in poll.text  # no photo -> suspicious -> not a candidate
    week = weekly.week_id()
    await dp.feed_update(bot, cb(U, f"wv:{week}:{ok}"))
    await dp.feed_update(bot, cb(U, f"wv:{week}:{best}"))  # changed my mind
    async with Session() as s:
        votes = (await s.scalars(select(WeeklyVote))).all()
        assert [(v.user_id, v.listing_id) for v in votes] == [(U, best)]
        assert "1 vote" in await weekly.winner_line(s, week)

    await dp.feed_update(bot, msg_update(U, "/week"))
    assert "✅ 1" in str(sess.by_name("SendMessage")[-1].reply_markup)

    assert await weekly.send_digest(bot) == 1
    d = sess.by_name("SendMessage")[-1]
    assert "weekly digest" in d.text and "New flats this week: 15" in d.text and "Best find" in d.text
    await dp.feed_update(bot, cb(U, "digest:off"))
    assert await weekly.send_digest(bot) == 0
    await dp.feed_update(bot, msg_update(U, "/digest"))
    assert await weekly.send_digest(bot) == 1


async def test_price_drop(env):
    bot, sess, dp = env
    (lid,) = await add(flat(7, price=300_000))
    await dp.feed_update(bot, cb(U, f"fav:{lid}"))
    item = ListingData(source="alberlet", external_id="7", url="u", price_huf=280_000)
    assert await watch.check_price_changes("alberlet", [item], bot) == 1
    msg = sess.by_name("SendMessage")[-1].text
    assert "Price drop" in msg and "20,000 HUF" in msg and "300,000 → <b>280,000 HUF/month" in msg
    async with Session() as s:
        assert (await s.get(Listing, lid)).price_per_m2 == 5600
    item.price_huf = 290_000  # price went up: stored, nobody told
    assert await watch.check_price_changes("alberlet", [item], bot) == 0


async def test_still_available(env, monkeypatch):
    bot, sess, dp = env
    gone_id, live_id = await add(flat(8), flat(9))
    async with Session() as s:
        for lid in (gone_id, live_id):
            s.add(Favorite(user_id=U, listing_id=lid, created_at=utcnow() - timedelta(days=3)))
        await s.commit()

    async def fake_status(self, url):
        return (404, url) if url.endswith("x_8") else (200, url)
    monkeypatch.setattr(watch.PoliteClient, "page_status", fake_status)
    assert await watch.check_saved_available(bot) == 1
    assert "seems to be gone" in sess.by_name("SendMessage")[-1].text
    assert await watch.check_saved_available(bot) == 0  # checked recently
    await dp.feed_update(bot, msg_update(U, "/saved"))
    saved = sess.by_name("SendMessage")[-1].text
    assert saved.count("no longer on the site") == 1
    assert watch.looks_gone(200, "https://www.alberlet.hu/kiado-alberlet", "8")
    assert not watch.looks_gone(200, "https://www.alberlet.hu/kiado-alberlet/x_8", "8")


async def test_nudge_has_game_button():
    from app.services.nudge import nudge_kb
    assert nudge_kb("en").inline_keyboard[0][1].callback_data == "g:price"


async def test_poll_ignores_old_week(env):
    bot, sess, dp = env
    (lid,) = await add(flat(1))
    async with Session() as s:
        s.add(WeeklyPick(week="2000-W01", listing_ids=[lid]))
        await s.commit()
    await dp.feed_update(bot, cb(U, f"wv:2000-W01:{lid}"))
    async with Session() as s:
        assert (await s.scalars(select(WeeklyVote))).first() is None
