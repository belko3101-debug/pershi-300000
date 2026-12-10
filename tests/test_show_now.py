import json
from datetime import timedelta

import pytest

from app.db.models import Base, Delivery, Filter, Listing
from app.db.session import Session, engine, init_db
from app.parsers.base import ListingData
from app.parsers.jofogas import JofogasParser
from app.services import notifier
from app.services.scraper import _store_and_queue
from app.utils import utcnow
from tests.fakebot import cb_update, get_dp, make_bot, msg_update

U = 888


@pytest.fixture
async def env():
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.drop_all)
    await init_db()
    bot, sess = make_bot()
    yield bot, sess, get_dp()


def item(ext, **kw):
    base = dict(source="jofogas", external_id=ext, url=f"https://ingatlan.jofogas.hu/budapest/x_{ext}.htm",
                title=f"Flat {ext}", price_huf=250_000 + int(ext[-2:]) * 1000, district=7, rooms=2,
                area=40.0 + int(ext[-2:]), photo_url="https://img/x.jpg")
    base.update(kw)
    return ListingData(**base)


async def test_matching_listings_shown_on_save(env):
    bot, sess, dp = env
    # 7 matching (district VII) + 3 not matching, already collected by the first run
    await _store_and_queue("jofogas", [item(f"1000{i:02d}") for i in range(7)] +
                           [item(f"2000{i:02d}", district=11) for i in range(3)])
    await dp.feed_update(bot, msg_update(U, "/start"))
    await dp.feed_update(bot, cb_update(U, "lang:ru:onb"))
    await dp.feed_update(bot, cb_update(U, "f:new"))
    async with Session() as s:
        fid = (await s.execute(Filter.__table__.select())).first().id
    await dp.feed_update(bot, cb_update(U, f"f:dt:{fid}:7"))
    n_before = len(sess.by_name("SendPhoto"))
    await dp.feed_update(bot, cb_update(U, f"f:done:{fid}"))

    assert len(sess.by_name("SendPhoto")) - n_before == 5
    texts = [m.text for m in sess.by_name("SendMessage")]
    assert any("подходит объявлений: <b>7</b>" in t for t in texts)
    last = sess.by_name("SendMessage")[-1]
    assert "Показано 5 из 7" in last.text
    btn = last.reply_markup.inline_keyboard[0][0]
    assert btn.callback_data == f"f:more:{fid}:5" and "2" in btn.text

    await dp.feed_update(bot, cb_update(U, btn.callback_data))
    assert len(sess.by_name("SendPhoto")) - n_before == 7
    assert "все текущие" in sess.by_name("SendMessage")[-1].text
    only = sess.by_name("SendMessage")[-1].reply_markup.inline_keyboard
    assert [b.callback_data for row in only for b in row] == [f"f:links:{fid}"]

    # shown listings are recorded and never re-sent by the dispatcher
    async with Session() as s:
        sent = (await s.execute(Delivery.__table__.select().where(Delivery.status == "sent"))).all()
        assert len(sent) == 7
    assert await notifier.dispatch(bot) == 0

    # a brand-new listing still arrives as a normal alert
    await _store_and_queue("jofogas", [item("300001", area=75.0, price_huf=330_000)])
    assert await notifier.dispatch(bot) == 1


async def test_no_current_listings(env):
    bot, sess, dp = env
    await _store_and_queue("jofogas", [item("100001", district=11)])
    await dp.feed_update(bot, msg_update(U, "/start"))
    await dp.feed_update(bot, cb_update(U, "lang:en:onb"))
    await dp.feed_update(bot, cb_update(U, "f:new"))
    async with Session() as s:
        fid = (await s.execute(Filter.__table__.select())).first().id
    await dp.feed_update(bot, cb_update(U, f"f:dt:{fid}:7"))
    await dp.feed_update(bot, cb_update(U, f"f:show:{fid}"))
    sent = sess.by_name("SendMessage")
    assert "none of the collected flats" in sent[-1].text.lower()
    buttons = [b.url for row in sent[-1].reply_markup.inline_keyboard for b in row]
    assert "https://ingatlan.com/lista/kiado+lakas+vii-ker" in buttons
    assert "ingatlan.com/lista/kiado+lakas+vii-ker" in sent[-1].text
    assert "ingatlan.jofogas.hu/budapest/vii-kerulet/lakas?st=u" in sent[-1].text

    await dp.feed_update(bot, msg_update(U, "/links"))
    assert "vii-kerulet" in sess.by_name("SendMessage")[-1].text


class FakeClient:
    def __init__(self, pages):
        self.pages, self.urls = pages, []

    async def get_html(self, url):
        self.urls.append(url)
        page = int(url.split("o=")[1]) if "o=" in url else 1
        ads = self.pages.get(page, [])
        nd = {"props": {"pageProps": {"adList": {"ads": ads}}}}
        return f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(nd)}</script>'


def ad(i, paid):
    return {"list_id": i, "url": f"/budapest/x_{i}.htm", "subject": "x", "price": {"value": 200000},
            "type": {"value": "u"}, "paid_position": paid, "list_time": {"value": "1796900000"},
            "parameters": [{"key": "size", "values": [{"value": "40", "label": "40 m²"}]}]}


async def test_jofogas_pages_past_promoted_ads():
    p = JofogasParser(["https://ingatlan.jofogas.hu/budapest/lakas?st=u"])
    assert p.page_url(p.list_urls[0], 3) == "https://ingatlan.jofogas.hu/budapest/lakas?st=u&o=3"
    pages = {1: [ad(i, True) for i in range(1, 37)],
             2: [ad(i, True) for i in range(37, 70)] + [ad(70, False), ad(71, False)],
             3: [ad(i, False) for i in range(72, 108)],
             4: [ad(i, False) for i in range(108, 144)]}
    c = FakeClient(pages)
    items = await p.fetch_listings(c, max_pages=4)
    assert len(c.urls) == 2  # stopped at the first page with regular ads
    assert {"70", "71"} <= {i.external_id for i in items}

    c = FakeClient(pages)
    items = await p.fetch_listings(c, max_pages=8, seed=True)
    assert len(c.urls) == 5 and len(items) == 143  # page 5 is empty -> stop
