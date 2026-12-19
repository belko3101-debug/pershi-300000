"""Mini games built on the bot's own listings: guess the price, higher or lower, guess the district,
and the scam trap (made-up training examples, never real listings)."""
from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db.models import GameStats, Listing
from app.parsers.common import ROMAN_BY_NUM
from app.services.market import price_per_m2
from app.utils import to_local, utcnow

LOOKBACK = timedelta(days=30)
POINTS = {"price": 10, "district": 10, "hl": 5, "scam": 10}
_FACTORS = (0.7, 0.8, 0.88, 1.12, 1.25, 1.4)


def today() -> str:
    return to_local(utcnow(), settings.tz).date().isoformat()


async def random_listings(session: AsyncSession, n: int, need_district: bool = True) -> list[Listing]:
    """n random recent listings with a price and a size (and a district)."""
    q = select(Listing).where(
        Listing.first_seen_at > utcnow() - LOOKBACK, Listing.price_huf > 0, Listing.area > 0,
    )
    if need_district:
        q = q.where(Listing.district.is_not(None))
    return list((await session.scalars(q.order_by(func.random()).limit(n))).all())


def price_options(price: int, rng: random.Random | None = None) -> list[int]:
    """The real price and three wrong ones (rounded to 5,000), shuffled."""
    rng = rng or random.Random()
    wrong: list[int] = []
    for f in rng.sample(_FACTORS, len(_FACTORS)):
        v = int(round(price * f / 5000) * 5000)
        if v > 0 and v != price and v not in wrong and abs(v - price) >= 10_000:
            wrong.append(v)
        if len(wrong) == 3:
            break
    opts = [price, *wrong]
    rng.shuffle(opts)
    return opts


def district_options(district: int, rng: random.Random | None = None) -> list[int]:
    rng = rng or random.Random()
    others = rng.sample([d for d in range(1, 24) if d != district], 3)
    opts = [district, *others]
    rng.shuffle(opts)
    return opts


def roman(d: int) -> str:
    return ROMAN_BY_NUM[d]


def hl_pair_ok(a: Listing, b: Listing) -> bool:
    pa, pb = price_per_m2(a.price_huf, a.area), price_per_m2(b.price_huf, b.area)
    return bool(pa and pb) and abs(pa - pb) / max(pa, pb) >= 0.10  # a clear winner


@dataclass(frozen=True)
class ScamCase:
    text: str
    options: tuple[str, str, str, str]
    answer: int  # index of the red flag
    why: str


# Made-up training examples. Each has exactly one red flag among the options.
SCAM_CASES: list[ScamCase] = [
    ScamCase(
        "2-room flat, District V, 55 m², 140,000 HUF/month. Beautiful view of the Danube. "
        "I am working abroad, so I can't show the flat. Send the deposit and I will post you the keys.",
        ("The view of the Danube", "The owner can't show the flat and wants the deposit first",
         "The size of the flat", "It is in District V"),
        1, "A real landlord shows the flat before any money changes hands. Keys by post is a classic scam.",
    ),
    ScamCase(
        "Studio, District VII, 30 m², 190,000 HUF/month. Contact only on WhatsApp. "
        "Pay one month in advance via Western Union to book a viewing.",
        ("Studio flats are rare", "Paying via Western Union to book a viewing",
         "District VII", "The price is per month"),
        1, "Money transfer services can't be reversed. Never pay just to see a flat.",
    ),
    ScamCase(
        "3-room flat, District XIII, 80 m², 160,000 HUF/month, brand new building. "
        "Many people are interested, so the first person to transfer the deposit today gets it.",
        ("It is a new building", "District XIII", "Pressure to transfer the deposit today, before seeing it",
         "It has 3 rooms"),
        2, "Rushing you to pay before a viewing is a pressure tactic. A fair landlord lets you see it first.",
    ),
    ScamCase(
        "2-room flat, District VI, 50 m², 260,000 HUF/month. Viewing on Saturday at 10:00. "
        "Please bring an ID. Deposit is paid when the contract is signed. The account belongs to a different "
        "person than the owner, and I need the deposit by bank transfer tonight.",
        ("Bring an ID to the viewing", "Viewing on a Saturday",
         "Deposit to someone else's account tonight, before the contract", "The price"),
        2, "The deposit goes to the person on the contract, when you sign it. Not to a stranger, not in advance.",
    ),
    ScamCase(
        "1-room flat, District XI, 35 m², 210,000 HUF/month. I can't meet in person. "
        "Airbnb will hold your payment safely and send the keys, just pay through the link I send you.",
        ("A payment link outside the website, 'held by Airbnb'", "District XI",
         "It is a 1-room flat", "The size is 35 m²"),
        0, "Fake 'Airbnb / booking protection' links are a common trick. Rentals don't work like that.",
    ),
    ScamCase(
        "2-room flat, District VIII, 48 m², 230,000 HUF/month. The photos look like a hotel and the same "
        "pictures appear in listings in other cities. The owner asks for a copy of your passport by e-mail first.",
        ("District VIII", "Photos copied from elsewhere and the passport requested up front",
         "The price per month", "It has 2 rooms"),
        1, "Stolen photos and early requests for documents are warning signs, and your ID can be misused.",
    ),
    ScamCase(
        "4-room flat, District II, 120 m², 150,000 HUF/month including all bills. "
        "The price is so low because I just want reliable tenants.",
        ("District II", "120 m² for 150,000 HUF with all bills: far below the market",
         "Wanting reliable tenants", "It has 4 rooms"),
        1, "A price far below similar flats is the most common bait. Compare it with the district median.",
    ),
    ScamCase(
        "Studio, District IX, 28 m², 170,000 HUF/month. Reply in English only. My lawyer will "
        "send the contract. Pay the first month and the deposit before the viewing to keep it for you.",
        ("A lawyer sends the contract", "Studio in District IX",
         "Pay the first month and the deposit before the viewing", "Replying in English"),
        2, "Never pay before you see the flat and meet the owner or agent.",
    ),
]


async def get_stats(session: AsyncSession, user_id: int) -> GameStats:
    st = await session.get(GameStats, user_id)
    if st is None:
        st = GameStats(user_id=user_id, points=0, games=0, correct=0, day=today(), day_points=0,
                       hl_streak=0, hl_best=0, scam_solved=0)
        session.add(st)
        await session.flush()
    return st


def record(st: GameStats, kind: str, correct: bool) -> int:
    """Update the stats after an answer; returns the points won."""
    if st.day != today():
        st.day, st.day_points = today(), 0
    st.games = (st.games or 0) + 1
    won = POINTS[kind] if correct else 0
    if correct:
        st.correct = (st.correct or 0) + 1
    if kind == "hl":
        st.hl_streak = (st.hl_streak or 0) + 1 if correct else 0
        st.hl_best = max(st.hl_best or 0, st.hl_streak)
    if kind == "scam" and correct:
        st.scam_solved = (st.scam_solved or 0) + 1
    st.points = (st.points or 0) + won
    st.day_points = (st.day_points or 0) + won
    return won


def player_name(user_id: int, me: int) -> str:
    return "You" if user_id == me else f"Player #{str(user_id)[-4:]}"


async def leaderboard(session: AsyncSession, me: int, n: int = 5) -> list[str]:
    rows = (await session.execute(
        select(GameStats.user_id, GameStats.day_points)
        .where(GameStats.day == today(), GameStats.day_points > 0)
        .order_by(GameStats.day_points.desc(), GameStats.user_id).limit(n)
    )).all()
    medals = ["🥇", "🥈", "🥉"] + [f"{i}." for i in range(4, n + 1)]
    return [f"{medals[i]} {player_name(uid, me)} — {pts}" for i, (uid, pts) in enumerate(rows)]


async def my_rank(session: AsyncSession, me: int) -> int | None:
    st = await session.get(GameStats, me)
    if not st or st.day != today() or not st.day_points:
        return None
    better = await session.scalar(select(func.count()).select_from(GameStats).where(
        GameStats.day == today(), GameStats.day_points > st.day_points))
    return (better or 0) + 1
