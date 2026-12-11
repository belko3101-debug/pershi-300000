from pathlib import Path
import json
from datetime import timedelta

import pytest

from app.db.models import Base, Delivery, Filter, Listing
from app.db.session import Session, engine, init_db
from app.parsers.base import ListingData
from app.parsers.alberlet import AlberletParser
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
    base = dict(source="alberlet", external_id=ext, url=f"https://www.alberlet.hu/kiado-alberlet/x_{ext}",
                title=f"Flat {ext}", price_huf=250_000 + int(ext[-2:]) * 1000, district=7, rooms=2,
                area=40.0 + int(ext[-2:]), photo_url="https://img/x.jpg")
    base.update(kw)
    return ListingData(**base)


async def test_matching_listings_shown_on_save(env):
    bot, sess, dp = env
    # 7 matching (district VII) + 3 not matching, already collected by the first run
    await _store_and_queue("alberlet", [item(f"1000{i:02d}") for i in range(7)] +
                           [item(f"2000{i:02d}", district=11) for i in range(3)])
    await dp.feed_update(bot, msg_update(U, "/start"))
    await dp.feed_update(bot, cb_update(U, "lang:hu:onb"))
    await dp.feed_update(bot, cb_update(U, "f:new"))
    async with Session() as s:
        fid = (await s.execute(Filter.__table__.select())).first().id
    await dp.feed_update(bot, cb_update(U, f"f:dt:{fid}:7"))
    n_before = len(sess.by_name("SendPhoto"))
    await dp.feed_update(bot, cb_update(U, f"f:done:{fid}"))

    assert len(sess.by_name("SendPhoto")) - n_before == 5
    texts = [m.text for m in sess.by_name("SendMessage")]
    assert any("Most <b>7</b> hirdetés" in t for t in texts)
    last = sess.by_name("SendMessage")[-1]
    assert "5 / 7 megjelenítve" in last.text
    btn = last.reply_markup.inline_keyboard[0][0]
    assert btn.callback_data == f"f:more:{fid}:5" and "2" in btn.text

    await dp.feed_update(bot, cb_update(U, btn.callback_data))
    assert len(sess.by_name("SendPhoto")) - n_before == 7
    assert "összes jelenlegi" in sess.by_name("SendMessage")[-1].text
    only = sess.by_name("SendMessage")[-1].reply_markup.inline_keyboard
    assert [b.callback_data for row in only for b in row] == [f"f:links:{fid}"]

    # shown listings are recorded and never re-sent by the dispatcher
    async with Session() as s:
        sent = (await s.execute(Delivery.__table__.select().where(Delivery.status == "sent"))).all()
        assert len(sent) == 7
    assert await notifier.dispatch(bot) == 0

    # a brand-new listing still arrives as a normal alert
    await _store_and_queue("alberlet", [item("300001", area=75.0, price_huf=330_000)])
    assert await notifier.dispatch(bot) == 1


async def test_no_current_listings(env):
    bot, sess, dp = env
    await _store_and_queue("alberlet", [item("100001", district=11)])
    await dp.feed_update(bot, msg_update(U, "/start"))
    await dp.feed_update(bot, cb_update(U, "lang:en:onb"))
    await dp.feed_update(bot, cb_update(U, "f:new"))
    async with Session() as s:
        fid = (await s.execute(Filter.__table__.select())).first().id
    await dp.feed_update(bot, cb_update(U, f"f:dt:{fid}:7"))
    await dp.feed_update(bot, cb_update(U, f"f:show:{fid}"))
    sent = sess.by_name("SendMessage")
    assert "No flats match" in sent[-1].text and "http" not in sent[-1].text

    await dp.feed_update(bot, msg_update(U, "/links"))
    links = sess.by_name("SendMessage")[-1]
    assert [b.url for row in links.reply_markup.inline_keyboard for b in row] == [
        "https://www.alberlet.hu/kiado-alberlet?ingatlan-tipus=lakas&megye=budapest"
    ]


FIX = Path(__file__).parent / "fixtures"


class FakeClient:
    """Serves the saved alberlet page for pages 1-3 and an empty page after that."""

    def __init__(self):
        self.urls = []

    async def get_html(self, url):
        self.urls.append(url)
        page = int(url.rsplit("page:", 1)[1]) if "page:" in url else 1
        return (FIX / "alberlet_list.html").read_text() if page <= 3 else "<html></html>"


async def test_alberlet_reads_several_pages_each_run():
    p = AlberletParser(["https://www.alberlet.hu/kiado-alberlet?ingatlan-tipus=lakas&megye=budapest"])
    c = FakeClient()
    items = await p.fetch_listings(c, max_pages=2)
    assert len(c.urls) == 2 and c.urls[1].endswith("/page:2")  # never stops after page 1
    assert len(items) == 3

    c = FakeClient()
    await p.fetch_listings(c, max_pages=40, seed=True)
    assert len(c.urls) == 4  # page 4 is empty -> stop
