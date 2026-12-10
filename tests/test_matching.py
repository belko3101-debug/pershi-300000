from datetime import datetime

from app.db.models import Filter, HiddenRule, Listing
from app.services.matching import matches_filter, matches_hidden
from app.services.notifier import is_night, night_end_utc


def L(**kw):
    base = dict(price_huf=300_000, district=13, rooms=2, area=55.0, furnished=None, pets=None, fingerprint=None)
    base.update(kw)
    return Listing(**base)


def F(**kw):
    base = dict(districts=[], currency="HUF", price_min=None, price_max=None, rooms=[], area_min=None,
                area_max=None, furnished=None, pets=None)
    base.update(kw)
    return Filter(**base)


def test_filter_basic():
    assert matches_filter(L(), F())
    assert matches_filter(L(), F(districts=[13, 5]))
    assert not matches_filter(L(), F(districts=[5]))
    assert not matches_filter(L(district=None), F(districts=[5]))
    assert matches_filter(L(), F(price_min=250_000, price_max=350_000))
    assert not matches_filter(L(price_huf=None), F(price_max=350_000))
    assert matches_filter(L(rooms=5), F(rooms=[4]))  # 4+
    assert matches_filter(L(rooms=0), F(rooms=[1]))  # only half rooms -> 1
    assert not matches_filter(L(area=30), F(area_min=40))
    assert matches_filter(L(area=None), F(area_min=40))
    assert matches_filter(L(furnished=None), F(furnished=True))
    assert not matches_filter(L(furnished=False), F(furnished=True))
    assert not matches_filter(L(pets=False), F(pets=True))


def test_filter_eur(monkeypatch):
    import app.services.currency as c
    monkeypatch.setattr(c, "_rate", 400.0)
    assert matches_filter(L(price_huf=300_000), F(currency="EUR", price_min=700, price_max=800))
    assert not matches_filter(L(price_huf=300_000), F(currency="EUR", price_max=700))


def test_hidden():
    r = HiddenRule(district=13, rooms=2, area=55, price_huf=300_000)
    assert matches_hidden(L(price_huf=320_000, area=58), r)
    assert not matches_hidden(L(price_huf=400_000), r)
    assert not matches_hidden(L(district=5), r)
    assert matches_hidden(L(district=5, fingerprint="x"), HiddenRule(fingerprint="x"))


def test_night():
    # winter: Budapest = UTC+1
    assert is_night(datetime(2026, 12, 10, 22, 30))      # 23:30 local
    assert is_night(datetime(2026, 12, 10, 5, 0))        # 06:00 local
    assert not is_night(datetime(2026, 12, 10, 8, 0))    # 09:00 local
    assert night_end_utc(datetime(2026, 12, 10, 22, 30)) == datetime(2026, 12, 11, 7, 0)
    assert night_end_utc(datetime(2026, 12, 10, 5, 0)) == datetime(2026, 12, 10, 7, 0)
