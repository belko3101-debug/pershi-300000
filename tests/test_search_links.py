from app.db.models import Filter
from app.services.search_links import ingatlan_url, jofogas_urls, search_links


def _f(**kw):
    base = dict(name="F", districts=[], rooms=[], currency="HUF", price_min=None, price_max=None)
    base.update(kw)
    return Filter(**base)


def test_whole_city_no_price():
    f = _f()
    assert ingatlan_url(f) == "https://ingatlan.com/lista/kiado+lakas+budapest"
    assert jofogas_urls(f) == [("", "https://ingatlan.jofogas.hu/budapest/lakas?st=u")]


def test_districts_and_price_huf():
    f = _f(districts=[13, 2, 9], price_min=130_000, price_max=170_000)
    assert ingatlan_url(f) == (
        "https://ingatlan.com/lista/kiado+lakas+havi-130-170-ezer-Ft+ii-ker+ix-ker+xiii-ker"
    )
    assert [u for _, u in jofogas_urls(f)] == [
        "https://ingatlan.jofogas.hu/budapest/ii-kerulet/lakas?st=u",
        "https://ingatlan.jofogas.hu/budapest/ix-kerulet/lakas?st=u",
        "https://ingatlan.jofogas.hu/budapest/xiii-kerulet/lakas?st=u",
    ]


def test_only_max_price_eur():
    f = _f(currency="EUR", price_max=500)
    url = ingatlan_url(f)
    assert url.startswith("https://ingatlan.com/lista/kiado+lakas+havi-0-")
    assert url.endswith("-ezer-Ft+budapest")


def test_many_districts_one_jofogas_link():
    f = _f(districts=list(range(1, 10)))
    assert len(jofogas_urls(f)) == 1
    assert len(search_links(f)) == 3


def test_alberlet_link():
    from app.services.search_links import alberlet_url

    f = _f(price_min=200_000, price_max=300_000, rooms=[3, 2], area_min=40, area_max=None)
    assert alberlet_url(f) == (
        "https://www.alberlet.hu/kiado-alberlet?ingatlan-tipus=lakas&megye=budapest"
        "&berleti-dij=200-300-ezer-ft&szoba=2-&meret=40--m2"
    )
    assert alberlet_url(_f()).endswith("megye=budapest")
