from app.db.models import Filter
from app.services.search_links import alberlet_url, search_links


def _f(**kw):
    base = dict(name="F", districts=[], rooms=[], currency="HUF", price_min=None, price_max=None,
                area_min=None, area_max=None)
    base.update(kw)
    return Filter(**base)


def test_no_filter():
    assert alberlet_url(_f()) == "https://www.alberlet.hu/kiado-alberlet?ingatlan-tipus=lakas&megye=budapest"


def test_price_rooms_size():
    f = _f(price_min=200_000, price_max=300_000, rooms=[3, 2], area_min=40)
    assert alberlet_url(f) == (
        "https://www.alberlet.hu/kiado-alberlet?ingatlan-tipus=lakas&megye=budapest"
        "&berleti-dij=200-300-ezer-ft&szoba=2-&meret=40--m2"
    )


def test_only_max_price_eur():
    url = alberlet_url(_f(currency="EUR", price_max=500))
    assert "&berleti-dij=-" in url and url.endswith("-ezer-ft")


def test_one_link():
    assert [l.site for l in search_links(_f(districts=[1, 2, 3]))] == ["alberlet.hu"]
