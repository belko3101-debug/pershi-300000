"""alberlet.hu parser on trimmed copies of real pages (saved 2026-12-10)."""
from pathlib import Path

from app.parsers.alberlet import AlberletParser, furnished_from_field, jpeg_photo

FIX = Path(__file__).parent / "fixtures"
URL = "https://www.alberlet.hu/kiado-alberlet?ingatlan-tipus=lakas&megye=budapest"


def test_list_page():
    items = AlberletParser([URL]).parse_list((FIX / "alberlet_list.html").read_text(), URL)
    assert [i.external_id for i in items] == ["786495", "784353", "760453"]
    a = items[0]
    assert a.url == "https://www.alberlet.hu/kiado-alberlet/budapest-XI-kerulet-banat-utca-44m2-2-szoba_786495"
    assert (a.price_huf, a.district, a.rooms, a.half_rooms, a.area) == (280_000, 11, 2, 0, 44.0)
    assert a.photo_url.endswith("@800x600xjpg.jpg")
    assert a.title == "Bánát utca, XI. kerület"
    assert items[1].title.endswith("Frissen felújított")
    c = items[2]
    assert (c.rooms, c.half_rooms, c.district) == (1, 1, 14)


def test_detail_page():
    p = AlberletParser([URL])
    item = p.parse_list((FIX / "alberlet_list.html").read_text(), URL)[0]
    p.parse_detail((FIX / "alberlet_detail.html").read_text(), item)
    assert item.furnished is True
    assert item.pets is True  # "Kisállat előzetes egyeztetés alapján hozható"


def test_helpers():
    assert furnished_from_field("Berendezetlen") is False
    assert furnished_from_field("Részben berendezett") is True
    assert furnished_from_field("") is None
    assert jpeg_photo("/hirdetes-kep/x_1-2@500x70xpng.webp") == "https://www.alberlet.hu/hirdetes-kep/x_1-2@800x600xjpg.jpg"


def test_paging():
    p = AlberletParser([URL])
    assert p.page_url(URL, 1) == URL and p.page_url(URL, 3) == URL + "/page:3"


async def test_newest_first_after_seeding():
    from app.db.models import Base, Filter, User
    from app.db.session import Session, engine, init_db
    from app.services.catalog import matching_listings
    from app.services.scraper import _store_and_queue

    async with engine.begin() as c:
        await c.run_sync(Base.metadata.drop_all)
    await init_db()
    items = AlberletParser([URL]).parse_list((FIX / "alberlet_list.html").read_text(), URL)
    await _store_and_queue("alberlet", items)  # page order: newest first
    async with Session() as s:
        s.add(User(id=5, lang="uk"))
        await s.flush()
        f = Filter(user_id=5, name="f", districts=[], rooms=[], currency="HUF", active=True)
        s.add(f)
        await s.commit()
        shown = [l.external_id for l in await matching_listings(s, f)]
    assert shown == ["786495", "784353", "760453"]


def test_old_enabled_sources_value_still_runs_alberlet():
    from app.config import settings
    from app.parsers import get_parsers

    old = settings.enabled_sources
    try:
        for value in (["ingatlan", "jofogas"], ["ingatlan"], [], ["alberlet", "jofogas"]):
            object.__setattr__(settings, "enabled_sources", value)
            assert list(get_parsers()) == ["alberlet"]
    finally:
        object.__setattr__(settings, "enabled_sources", old)
