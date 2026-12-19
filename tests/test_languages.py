"""Every new screen follows the language the user chose (Ukrainian / Hungarian), games have pictures."""
import pytest
from sqlalchemy import select

from app.bot.handlers.extras import budget_text
from app.bot.i18n import LANGS, TEXTS
from app.bot.i18n_extra import ACHIEVEMENT_TEXT, GUIDE_TEXT
from app.db.models import Base, Listing
from app.db.session import Session, engine, init_db
from app.services import game, images, market, weekly
from app.utils import utcnow
from tests.fakebot import get_dp, make_bot, msg_update
from tests.test_extras import cb, flat, texts

U = 7300
# phrases that must not reach a Ukrainian or Hungarian user
ENGLISH = ("Guess the price", "Higher or lower", "Scam trap", "Flat games", "My saved", "Districts guide",
           "Current median rent", "Correct!", "Not quite", "below market", "Budget calculator", "Achievement",
           "Weekly digest", "Flat of the week", "Message to the owner", "Never pay", "HUF/month")


@pytest.fixture(params=["uk", "hu"])
async def env(request):
    lang = request.param
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.drop_all)
    await init_db()
    market._stats = {}
    bot, sess = make_bot()
    dp = get_dp()
    await dp.feed_update(bot, msg_update(U, "/start", lang))
    await dp.feed_update(bot, cb(U, f"lang:{lang}:onb"))
    async with Session() as s:
        s.add_all([flat(i, price=300_000 - i * 1000, area=50) for i in range(14)])
        s.add_all([flat(100 + i, district=7, price=260_000, area=40, photo_url=None) for i in range(12)])
        await s.commit()
    await market.refresh_medians()
    yield lang, bot, sess, dp
    market._stats = {}


def no_english(txt: str) -> None:
    leaked = [p for p in ENGLISH if p in txt]
    assert not leaked, (leaked, txt)


def test_all_texts_translated():
    assert [(k, l) for k, v in TEXTS.items() for l in LANGS if not v.get(l)] == []
    for lang in LANGS:
        assert set(GUIDE_TEXT[lang]) == set(GUIDE_TEXT["en"])
        assert set(ACHIEVEMENT_TEXT[lang]) == set(ACHIEVEMENT_TEXT["en"])
        assert [c.answer for c in game.scam_cases(lang)] == [c.answer for c in game.SCAM_CASES]


async def test_screens_in_user_language(env):
    lang, bot, sess, dp = env
    async with Session() as s:
        ids = list((await s.scalars(select(Listing.id).order_by(Listing.id))).all())
    start = len(texts(sess))
    for cmd in ("/game", "/saved", "/districts", "/achievements", "/invite", "/week", "/digest", "/budget"):
        await dp.feed_update(bot, msg_update(U, cmd, lang))
    await dp.feed_update(bot, msg_update(U, "900000", lang))
    for data in ("g:price", "g:dist", "g:hl", "g:scam", "dg:13", f"fav:{ids[-1]}", f"tpl:{ids[0]}", "dga:7"):
        await dp.feed_update(bot, cb(U, data))
    await dp.feed_update(bot, cb(U, "gs:0:1"))
    await dp.feed_update(bot, cb(U, f"gp:{ids[0]}:1"))
    await dp.feed_update(bot, msg_update(U, "/saved", lang))
    sent = texts(sess)[start:]
    assert len(sent) > 15
    for txt in sent:
        if "<pre>" in txt:  # the message for the owner is meant to be in English and Hungarian
            txt = txt.split("<pre>")[0]
        no_english(txt)
    word = {"uk": "Ігри про квартири", "hu": "Lakásjátékok"}[lang]
    sent = [x.replace("<b>", "").replace("</b>", "") for x in sent]
    assert any(word in x for x in sent), sent[:3]


async def test_alert_card_in_user_language(env):
    lang, bot, sess, dp = env
    from app.bot.ui import listing_caption, listing_kb
    async with Session() as s:
        l = flat(500, price=220_000, area=50)  # clearly cheaper than the XIII district median
    cap = listing_caption(l, lang)
    no_english(cap)
    want = {"uk": "🟢 Вигідно: на", "hu": "🟢 Jó ár:"}[lang]
    assert want in cap
    kb = listing_kb(l, lang).inline_keyboard[0]
    assert [b.text for b in kb][1:] == {"uk": ["❤️ Зберегти", "✉️ Лист власнику"],
                                         "hu": ["❤️ Mentés", "✉️ Üzenetsablon"]}[lang]
    no_english(budget_text(900_000, lang))
    async with Session() as s:
        from app.db.models import User
        no_english(await weekly.digest_text(s, await s.get(User, U)))


async def test_games_have_pictures(env):
    lang, bot, sess, dp = env
    await dp.feed_update(bot, msg_update(U, "/game", lang))
    await dp.feed_update(bot, cb(U, "g:scam"))
    await dp.feed_update(bot, cb(U, "gs:0:1"))
    photos = sess.by_name("SendPhoto")[-3:]
    assert all(getattr(p.photo, "filename", "").endswith(".png") for p in photos)  # menu, scam card, result
    await dp.feed_update(bot, cb(U, "g:hl"))
    assert sess.by_name("SendMediaGroup") or sess.by_name("SendPhoto")[-1].photo.filename.startswith("hl")


def test_pictures_draw():
    for png in (images.menu_banner("Ігри", "Грай"), images.result_card(True, "HELYES!", "+10 pont", "Összesen: 10"),
                images.result_card(False, "НЕ ЗОВСІМ", "", "Усього: 0", "Серія: 0 (рекорд 3)"),
                images.scam_card("CSALÓCSAPDA", "Találd meg", "Garzon, IX. kerület, 28 m², 170\u00a0000 Ft/hó. " * 3, "x"),
                images.hl_banner("MELYIK DRÁGÁBB?")):
        assert png and png[:8] == b"\x89PNG\r\n\x1a\n"
