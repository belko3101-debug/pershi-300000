"""Price score, scam warning, ❤️ Save + /saved, message template, districts guide."""
from datetime import timedelta
from pathlib import Path

import pytest
from aiogram.exceptions import TelegramBadRequest
from sqlalchemy import select, text

from app.bot import ui
from app.db.models import Base, Favorite, Filter, Listing, User
from app.db.session import Session, engine, init_db
from app.parsers.alberlet import AlberletParser
from app.services import market, notifier
from app.utils import utcnow
from tests.fakebot import cb_update, get_dp, make_bot, msg_update

U = 4242
FIX = Path(__file__).parent / "fixtures"
URL = "https://www.alberlet.hu/kiado-alberlet?ingatlan-tipus=lakas&megye=budapest"


@pytest.fixture
async def env():
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.drop_all)
    await init_db()
    market._stats = {}
    bot, sess = make_bot()
    yield bot, sess, get_dp()
    market._stats = {}


def flat(n, district=13, price=270_000, area=38.0, **kw) -> Listing:
    base = dict(source="alberlet", external_id=str(n), url=f"https://www.alberlet.hu/kiado-alberlet/x_{n}",
                title=f"Utca {n}, XIII. kerület", price_huf=price, district=district, rooms=2, area=area,
                photo_url="https://img/x.jpg", photo_count=5, address=f"Utca {n}, XIII. kerület",
                description="Szép lakás.", first_seen_at=utcnow() - timedelta(days=1),
                price_per_m2=market.price_per_m2(price, area))
    base.update(kw)
    return Listing(**base)


async def _market(n=12, district=13):
    """n listings at 300,000 HUF / 50 m² = 6,000 HUF/m² in the district."""
    async with Session() as s:
        s.add_all([flat(1000 + i, district=district, price=300_000, area=50.0) for i in range(n)])
        await s.commit()
    await market.refresh_medians()


async def test_price_score(env):
    await _market(12)
    st = market.district_stat(13)
    assert (st.count, st.median_ppm2, st.median_rent) == (12, 6000, 300_000)
    assert market.price_score_line(flat(1, price=264_000, area=50)) == "🟢 12% below market for District XIII"
    assert market.price_score_line(flat(2, price=306_000, area=50)) == "🟡 Fair price for District XIII"
    assert market.price_score_line(flat(3, price=354_000, area=50)) == "🔴 18% above market for District XIII"
    assert market.price_score_line(flat(4, price=None)) is None
    # no data for XI: compared with all of Budapest instead
    assert market.price_score_line(flat(5, district=11)) == "🔴 18% above market for all of Budapest"
    assert market.price_score_line(flat(5, district=11), "uk") == "🔴 Дорого: на 18% дорожче за ринок (весь Будапешт)"
    assert market.price_score_line(flat(1, price=264_000, area=50), "hu") == "🟢 Jó ár: 12%-kal a piaci ár alatt (XIII. kerület)"


async def test_no_score_below_ten_listings(env):
    await _market(9)
    assert market.district_stat(13) is None
    assert market.price_score_line(flat(1, price=100_000, area=50)) is None


async def test_old_listings_do_not_count(env):
    async with Session() as s:
        s.add_all([flat(2000 + i, first_seen_at=utcnow() - timedelta(days=31)) for i in range(12)])
        await s.commit()
    await market.refresh_medians()
    assert market.district_stat(13) is None


async def test_scam_checks(env):
    assert market.scam_reasons(flat(1)) == []
    assert market.scam_reasons(flat(2, photo_url=None, photo_count=0)) == ["no photos"]
    assert market.scam_reasons(flat(3, address=None, district=None)) == ["no address and no district"]
    for phrase in ("The OWNER ABROAD, keys by post", "Pay via Western Union", "csak WhatsAppon írj",
                   "Külföldön vagyok, a kauciót előre kérem", "Владелец за границей", "оплата до просмотра"):
        assert market.scam_reasons(flat(4, description=phrase)) == ["suspicious phrase in the description"]
    await _market(12)
    assert "price far below the district median" in market.scam_reasons(flat(5, price=180_000, area=50))
    assert market.scam_reasons(flat(6, price=190_000, area=50)) == []  # 36.7% below: only a 🟢 score


async def test_alert_format(env):
    await _market(12)
    cap = ui.listing_caption(flat(7, price=264_000, area=50, description="send deposit first"), "en", "My filter")
    lines = cap.split("\n")
    assert lines[:5] == [
        "🏠 <b>2-room flat · District XIII</b>",
        "💰 264,000 HUF/month · 50 m²",
        "🟢 12% below market for District XIII",
        "⚠️ Be careful: this listing looks suspicious",
        "Never pay before you see the flat.",
    ]
    kb = ui.listing_kb(flat(7, id=99), "en").inline_keyboard
    assert [b.text for b in kb[0]] == ["Open listing", "❤️ Save", "✉️ Message template"]
    assert kb[0][0].url.endswith("x_7") and kb[0][2].callback_data == "tpl:99"
    assert ui.listing_kb(flat(7, id=99), "en", is_fav=True).inline_keyboard[0][1].text == "✅ Saved"


async def test_old_format_when_new_one_fails(env, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("bug")
    monkeypatch.setattr(market, "price_score_line", boom)
    cap = ui.listing_caption(flat(8), "en")
    assert "270 000 Ft" in cap  # the old card

    # Telegram refuses the new card -> the old one is sent
    monkeypatch.undo()
    bot, sess, _ = env
    calls = []
    real = notifier._send_card

    async def picky(bot_, user, listing, caption, kb):
        calls.append(caption)
        if len(calls) == 1:
            raise TelegramBadRequest(method=None, message="caption is too long")
        await real(bot_, user, listing, caption, kb)
    monkeypatch.setattr(notifier, "_send_card", picky)
    await notifier.send_listing(bot, User(id=U, lang="en"), flat(9, id=5), None)
    assert "270 000 Ft" in sess.by_name("SendPhoto")[-1].caption


async def _user_with_listings(dp, bot, n):
    await dp.feed_update(bot, msg_update(U, "/start", "en"))
    await dp.feed_update(bot, cb_update(U, "lang:en:onb"))
    async with Session() as s:
        ls = [flat(3000 + i, price=200_000 + i * 1000) for i in range(n)]
        s.add_all(ls)
        await s.commit()
        return [l.id for l in ls]


async def test_save_toggle_and_saved(env):
    bot, sess, dp = env
    ids = await _user_with_listings(dp, bot, 22)
    await dp.feed_update(bot, cb_update(U, f"fav:{ids[0]}"))
    kb = sess.by_name("EditMessageReplyMarkup")[-1].reply_markup.inline_keyboard
    assert kb[0][1].text == "✅ Saved" and kb[0][1].callback_data == f"unfav:{ids[0]}"
    await dp.feed_update(bot, cb_update(U, f"unfav:{ids[0]}"))
    assert sess.by_name("EditMessageReplyMarkup")[-1].reply_markup.inline_keyboard[0][1].text == "❤️ Save"

    await dp.feed_update(bot, msg_update(U, "/saved"))
    assert "Nothing saved yet" in sess.by_name("SendMessage")[-1].text
    for lid in ids:
        await dp.feed_update(bot, cb_update(U, f"fav:{lid}"))
    await dp.feed_update(bot, msg_update(U, "/saved"))
    out = sess.by_name("SendMessage")[-1].text
    assert out.count("Open listing") == 20  # max 20
    first = out.split("\n")[2]
    assert first == "1. 221,000 HUF/month · District XIII · 38 m²"  # newest saved first
    async with Session() as s:
        assert len((await s.scalars(select(Favorite).where(Favorite.user_id == U))).all()) == 22


async def test_message_template(env):
    bot, sess, dp = env
    await dp.feed_update(bot, msg_update(U, "/start", "en"))
    async with Session() as s:
        a = flat(1, address=None)
        b = flat(2, address="Bánát utca, XI. kerület", district=11, price=280_000)
        s.add_all([a, b])
        await s.commit()
    await dp.feed_update(bot, cb_update(U, f"tpl:{a.id}"))
    assert "First contact" in sess.by_name("SendMessage")[-1].text  # achievement on the first template
    m = [c for c in sess.by_name("SendMessage") if "Message to the owner" in c.text][-1]
    assert "<pre>Hello! I saw your flat in District XIII for 270,000 HUF/month. Is it still available?" in m.text
    assert "a XIII. kerületben lévő lakásról, havi 270 000 Ft-ért." in m.text
    assert m.reply_markup.inline_keyboard[0][0].text == "Open listing"
    assert m.reply_markup.inline_keyboard[0][0].url == a.url
    await dp.feed_update(bot, cb_update(U, f"tpl:{b.id}"))
    m = sess.by_name("SendMessage")[-1]
    assert "Message to the owner" in m.text  # no second achievement message
    assert "I saw your flat at Bánát utca, XI. kerület for 280,000 HUF/month." in m.text
    assert "a lakásról (Bánát utca, XI. kerület), havi 280 000 Ft-ért." in m.text


async def test_districts_guide(env):
    bot, sess, dp = env
    await dp.feed_update(bot, msg_update(U, "/start", "en"))
    await dp.feed_update(bot, msg_update(U, "/districts"))
    kb = sess.by_name("SendMessage")[-1].reply_markup.inline_keyboard
    assert [b.text for row in kb for b in row] == ["V", "VI", "VII", "VIII", "IX", "XI", "XIII", "XIV"]

    await dp.feed_update(bot, cb_update(U, "dg:13"))
    card = sess.by_name("EditMessageText")[-1]
    assert "Not enough data yet" in card.text and "Vibe:" in card.text and "Cons:" in card.text
    await _market(12)
    await dp.feed_update(bot, cb_update(U, "dg:13"))
    card = sess.by_name("EditMessageText")[-1]
    assert "Current median rent: 300,000 HUF/month (6,000 HUF/m², based on 12 listings" in card.text
    assert card.reply_markup.inline_keyboard[0][0].callback_data == "dga:13"

    # no filter yet -> one is created for the district
    await dp.feed_update(bot, cb_update(U, "dga:13"))
    async with Session() as s:
        fs = (await s.scalars(select(Filter).where(Filter.user_id == U))).all()
        assert [f.districts for f in fs] == [[13]]
    # then the district is added to that filter
    await dp.feed_update(bot, cb_update(U, "dga:5"))
    await dp.feed_update(bot, cb_update(U, "dga:5"))
    assert "already in your filter" in sess.by_name("SendMessage")[-1].text
    async with Session() as s:
        fs = (await s.scalars(select(Filter).where(Filter.user_id == U))).all()
        assert [f.districts for f in fs] == [[5, 13]]
        fs[0].districts = []
        await s.commit()
    await dp.feed_update(bot, cb_update(U, "dga:7"))
    assert "already covers all of Budapest" in sess.by_name("SendMessage")[-1].text


def test_parser_reads_address_photos_description():
    p = AlberletParser([URL])
    items = p.parse_list((FIX / "alberlet_list.html").read_text(), URL)
    a = items[0]
    assert a.address == "Bánát utca, XI. kerület" and a.photo_count >= 1 and a.description is None
    assert p.needs_details(a)
    p.parse_detail((FIX / "alberlet_detail.html").read_text(), a)
    assert a.description.startswith("Kiadó igényes") and not p.needs_details(a)


async def test_migration_keeps_old_listings(env):
    async with engine.begin() as c:
        await c.execute(text("DROP TABLE listings"))
        await c.execute(text(
            "CREATE TABLE listings (id INTEGER PRIMARY KEY, source VARCHAR(32), external_id VARCHAR(64), "
            "url TEXT, title TEXT, price_huf INTEGER, district INTEGER, rooms INTEGER, half_rooms INTEGER, "
            "area FLOAT, photo_url TEXT, furnished BOOLEAN, pets BOOLEAN, published_at DATETIME, "
            "first_seen_at DATETIME, fingerprint VARCHAR(64))"))
        await c.execute(text("INSERT INTO listings (id, source, external_id, url, title, price_huf, area, half_rooms) "
                             "VALUES (1, 'alberlet', '1', 'u', 't', 300000, 50, 0)"))
    await init_db()
    async with Session() as s:
        l = await s.get(Listing, 1)
    assert l.price_per_m2 == 6000 and l.address is None and l.description is None
