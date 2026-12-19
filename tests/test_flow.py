import os
from datetime import timedelta

import pytest

from app.db.models import Base, Delivery, Favorite, Filter, HiddenRule, Listing, User
from app.db.session import Session, engine, init_db
from app.parsers.base import ListingData
from app.services import notifier
from app.services.scraper import _store_and_queue
from app.utils import utcnow
from tests.fakebot import cb_update, get_dp, make_bot, msg_update

U = 555


@pytest.fixture
async def env():
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.drop_all)
    await init_db()
    bot, sess = make_bot()
    dp = get_dp()
    yield bot, sess, dp


def item(ext, **kw):
    base = dict(source="alberlet", external_id=ext, url=f"https://www.alberlet.hu/kiado-alberlet/x_{ext}", title=f"Flat {ext}",
                price_huf=300_000, district=13, rooms=2, area=55.0, photo_url="https://img/x.jpg")
    base.update(kw)
    return ListingData(**base)


async def test_full_flow(env):
    bot, sess, dp = env
    # /start -> language picker
    await dp.feed_update(bot, msg_update(U, "/start", "hu"))
    assert "Choose your language" in sess.by_name("SendMessage")[-1].text
    # pick Russian -> trial + welcome
    await dp.feed_update(bot, cb_update(U, "lang:hu:onb"))
    async with Session() as s:
        u = await s.get(User, U)
        assert u.lang == "hu" and u.trial_until > utcnow() + timedelta(days=2)
    assert "Üdv a BudaFlatsben" in sess.by_name("EditMessageText")[-1].text

    # create filter with buttons: district XIII, rooms 2, price EUR 500..900, area 40+
    await dp.feed_update(bot, cb_update(U, "f:new"))
    async with Session() as s:
        fid = (await s.scalars(Filter.__table__.select())).first()
    fid = fid if isinstance(fid, int) else fid
    async with Session() as s:
        f = (await s.execute(Filter.__table__.select())).first()
        fid = f.id
    for data in [f"f:d:{fid}", f"f:dt:{fid}:13", f"f:dt:{fid}:5", f"f:dt:{fid}:5", f"f:r:{fid}",
                 f"f:rt:{fid}:2", f"f:p:{fid}", f"f:pc:{fid}:EUR", f"f:pmin:{fid}:500",
                 f"f:pmax:{fid}:1000", f"f:a:{fid}", f"f:amin:{fid}:40", f"f:amax:{fid}:x",
                 f"f:fu:{fid}", f"f:fu:{fid}", f"f:fu:{fid}", f"f:done:{fid}"]:
        await dp.feed_update(bot, cb_update(U, data))
    async with Session() as s:
        f = await s.get(Filter, fid)
        assert f.districts == [13] and f.rooms == [2]
        assert (f.currency, f.price_min, f.price_max) == ("EUR", 500, 1000)
        assert (f.area_min, f.area_max, f.furnished) == (40, None, None)

    # seeding run -> no deliveries
    await _store_and_queue("alberlet", [item("1000001")])
    # new listings: one match, one wrong district, one too expensive
    await _store_and_queue("alberlet", [item("1000002"), item("1000003", district=5),
                                        item("1000004", price_huf=900_000)])
    async with Session() as s:
        ds = (await s.execute(Delivery.__table__.select())).all()
    assert len(ds) == 1

    sent = await notifier.dispatch(bot)
    assert sent == 1
    photo = sess.by_name("SendPhoto")[-1]
    # the user chose Hungarian, so the card is in Hungarian
    assert "💰 300 000 Ft/hó · 55 m²" in photo.caption and "2 szobás lakás · XIII. kerület" in photo.caption
    assert photo.reply_markup.inline_keyboard[0][0].url == "https://www.alberlet.hu/kiado-alberlet/x_1000002"

    async with Session() as s:
        lid = (await s.execute(Listing.__table__.select().where(Listing.external_id == "1000002"))).first().id
    await dp.feed_update(bot, cb_update(U, f"fav:{lid}"))
    await dp.feed_update(bot, cb_update(U, f"hide:{lid}"))
    async with Session() as s:
        assert (await s.execute(Favorite.__table__.select())).first() is not None
        assert (await s.execute(HiddenRule.__table__.select())).first() is not None

    # a similar listing (same district/rooms, close price & area) is now hidden
    await _store_and_queue("alberlet", [item("1000005", price_huf=310_000, area=57)])
    assert await notifier.dispatch(bot) == 0

    await dp.feed_update(bot, msg_update(U, "/favorites"))
    assert "Mentett hirdetések" in sess.by_name("SendMessage")[-1].text

    # free user limit: expire trial, second filter refused
    async with Session() as s:
        u = await s.get(User, U)
        u.trial_until = utcnow() - timedelta(minutes=1)
        await s.commit()
    await dp.feed_update(bot, cb_update(U, "f:new"))
    assert "🔒" in sess.by_name("SendMessage")[-1].text

    # free user gets a 2h delay
    await _store_and_queue("alberlet", [item("1000006", district=13, price_huf=250_000, area=80)])
    assert await notifier.dispatch(bot) == 0
    async with Session() as s:
        d = (await s.execute(Delivery.__table__.select().where(Delivery.status == "pending"))).first()
        assert d.due_at > utcnow() + timedelta(minutes=110)

    # settings: night mode & pause
    await dp.feed_update(bot, msg_update(U, "/settings"))
    await dp.feed_update(bot, cb_update(U, "s:pause"))
    async with Session() as s:
        assert (await s.get(User, U)).paused is True
        d = (await s.execute(Delivery.__table__.select().where(Delivery.listing_id != lid))).all()
        assert all(x.status != "pending" for x in d)

    # admin
    await dp.feed_update(bot, msg_update(1000, "/stats"))
    assert "Stats" in sess.by_name("SendMessage")[-1].text
    # non-admin cannot
    n = len(sess.calls)
    await dp.feed_update(bot, msg_update(U, "/stats"))
    assert "Stats" not in (sess.by_name("SendMessage")[-1].text or "")
