from pathlib import Path

from app.parsers.ingatlan import IngatlanParser, ingatlan_id

HTML = (Path(__file__).parent / "fixtures" / "ingatlan_list.html").read_text()
URL = "https://ingatlan.com/lista/kiado+lakas+budapest"


def test_id_from_url():
    assert ingatlan_id("https://ingatlan.com/xiii-ker/kiado+lakas/tegla-epitesu-lakas/34512345") == "34512345"
    assert ingatlan_id("https://ingatlan.com/34512345") == "34512345"
    assert ingatlan_id("https://ingatlan.com/lista/kiado+lakas+budapest") is None
    assert ingatlan_id("https://example.com/34512345") is None


def test_parse_list():
    items = {i.external_id: i for i in IngatlanParser([URL]).parse_list(HTML, URL)}
    assert set(items) == {"34512345", "34599901", "34600002"}

    a = items["34512345"]
    assert a.price_huf == 320_000
    assert a.district == 13
    assert a.area == 52
    assert a.rooms == 2
    assert a.photo_url == "https://ot.ingatlancdn.com/aa/bb/34512345_1_l.jpg"
    assert a.url.endswith("/34512345")

    b = items["34599901"]
    assert b.price_huf == 1_200_000
    assert b.district == 6
    assert (b.rooms, b.half_rooms) == (3, 1)
    assert b.area == 110
    assert b.furnished is True
    assert b.photo_url.endswith("34599901_1_m.webp")

    c = items["34600002"]
    assert c.price_huf == 350_000
    assert c.district == 11  # from postcode 1117
    assert c.area == 38.5
    assert c.rooms == 1
