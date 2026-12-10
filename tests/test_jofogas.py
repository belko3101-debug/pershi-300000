from pathlib import Path

from app.parsers.jofogas import JofogasParser, jofogas_id

HTML = (Path(__file__).parent / "fixtures" / "jofogas_list.html").read_text()
URL = "https://www.jofogas.hu/budapest/kiado-lakas"


def test_id():
    assert jofogas_id("https://www.jofogas.hu/budapest/kiado-lakas-xiii_148812345.htm") == "148812345"
    assert jofogas_id("https://www.jofogas.hu/budapest/kiado-lakas?o=2") is None


def test_parse_list():
    items = {i.external_id: i for i in JofogasParser([URL]).parse_list(HTML, URL)}
    assert set(items) == {"148812345", "148899999"}
    a = items["148812345"]
    assert a.title == "Kiadó 2 szobás lakás a Váci úton"
    assert (a.price_huf, a.district, a.rooms, a.area) == (280_000, 13, 2, 48)
    assert a.photo_url.endswith("148812345_1.jpg")
    assert a.published_at is not None
    b = items["148899999"]
    assert (b.price_huf, b.district, b.rooms, b.half_rooms, b.area) == (190_000, 8, 1, 1, 29)
    assert b.furnished is True and b.pets is True
    assert b.photo_url.endswith("148899999_1.jpg")
    assert b.url == "https://www.jofogas.hu/budapest/kiado-lakas-viii-kerulet_148899999.htm"


NEXT = (Path(__file__).parent / "fixtures" / "jofogas_next.html").read_text()
NEXT_URL = "https://ingatlan.jofogas.hu/budapest/lakas?st=u"


def test_parse_next_data():
    items = {i.external_id: i for i in JofogasParser([NEXT_URL]).parse_list(NEXT, NEXT_URL)}
    assert set(items) == {"170000001", "170000002"}  # the sale ad (st=s) is dropped
    a = items["170000001"]
    assert (a.price_huf, a.district, a.rooms, a.area) == (280_000, 13, 2, 48)
    assert a.furnished is True and a.pets is True
    assert a.photo_url == "https://img.jofogas.hu/620x620aspect/XIII_Kerulet_Vaci_ut_2_szobas_111.jpg"
    assert a.published_at.year == 2026
    b = items["170000002"]
    assert (b.district, b.rooms, b.half_rooms, b.area) == (7, 5, 1, 160)
    assert b.furnished is False and b.pets is False and b.photo_url is None
    assert b.url == "https://ingatlan.jofogas.hu/budapest/Nagy_lakas_170000002.htm"
