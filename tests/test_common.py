from datetime import datetime

from app.parsers.common import (
    parse_area, parse_district, parse_furnished, parse_hu_date, parse_pets, parse_price_huf,
    parse_rooms,
)


def test_price():
    assert parse_price_huf("250 000 Ft/hó") == 250_000
    assert parse_price_huf("250.000 Ft") == 250_000
    assert parse_price_huf("350 ezer Ft / hó") == 350_000
    assert parse_price_huf("1,2 millió Ft/hó") == 1_200_000
    assert parse_price_huf("650 €", eur_huf=400) == 260_000
    assert parse_price_huf("Ár megegyezés szerint") is None


def test_district():
    assert parse_district("Budapest XIII. kerület") == 13
    assert parse_district("Budapest, VIII. ker.") == 8
    assert parse_district("XXIII. kerület, Soroksár") == 23
    assert parse_district("13. kerület") == 13
    assert parse_district("1065 Budapest") == 6
    assert parse_district("", url="https://ingatlan.com/ix-ker/kiado+lakas/x/1234567") == 9
    assert parse_district("Debrecen") is None


def test_rooms_area():
    assert parse_rooms("2 szoba") == (2, 0)
    assert parse_rooms("1 + 2 fél szoba") == (1, 2)
    assert parse_rooms("Szobák 3 + 1 fél") == (3, 1)
    assert parse_area("Alapterület 52 m²") == 52
    assert parse_area("45 nm") == 45
    assert parse_area("nothing") is None


def test_flags():
    assert parse_furnished("Bútorozott: igen") is True
    assert parse_furnished("Bútorozott: nem") is False
    assert parse_furnished("bútorozatlan lakás") is False
    assert parse_pets("Kisállat: hozható") is True
    assert parse_pets("Kisállat: nem hozható") is False
    assert parse_pets("szép lakás") is None


def test_hu_date():
    now = datetime(2026, 12, 10, 15, 0)
    assert parse_hu_date("ma 14:32", now) == datetime(2026, 12, 10, 13, 32)  # UTC (CET = UTC+1)
    assert parse_hu_date("tegnap 09:10", now) == datetime(2026, 12, 9, 8, 10)
    assert parse_hu_date("dec. 3., 12:00", now) == datetime(2026, 12, 3, 11, 0)
    assert parse_hu_date("márc. 3.", now).year == 2026
