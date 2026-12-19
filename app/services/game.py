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


# Made-up training examples, the same cases in each language. Each has exactly one red flag.
SCAM_CASES_I18N: dict[str, list[ScamCase]] = {
    "en": [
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
    ],
    "uk": [
        ScamCase(
            "2-кімнатна квартира, V район, 55 м², 140 000 HUF/міс. Чудовий вид на Дунай. Я працюю за кордоном, "
            "тому не можу показати квартиру. Надішліть завдаток, і я надішлю ключі поштою.",
            ("Вид на Дунай", "Власник не може показати квартиру й хоче завдаток наперед",
             "Площа квартири", "Квартира в V районі"),
            1, "Справжній орендодавець показує квартиру до будь-яких грошей. Ключі поштою — класичне шахрайство.",
        ),
        ScamCase(
            "Студія, VII район, 30 м², 190 000 HUF/міс. Зв'язок лише через WhatsApp. "
            "Оплатіть місяць наперед через Western Union, щоб записатися на перегляд.",
            ("Студій мало", "Оплата через Western Union, щоб записатися на перегляд",
             "VII район", "Ціна за місяць"),
            1, "Грошові перекази не можна скасувати. Ніколи не платіть лише за те, щоб побачити квартиру.",
        ),
        ScamCase(
            "3-кімнатна квартира, XIII район, 80 м², 160 000 HUF/міс., новий будинок. "
            "Охочих багато, тож квартиру отримає той, хто першим сьогодні переказав завдаток.",
            ("Новий будинок", "XIII район", "Тиск переказати завдаток сьогодні, ще до перегляду", "3 кімнати"),
            2, "Поспіх із оплатою до перегляду — це тиск. Чесний орендодавець спершу покаже квартиру.",
        ),
        ScamCase(
            "2-кімнатна квартира, VI район, 50 м², 260 000 HUF/міс. Перегляд у суботу о 10:00, візьміть документ. "
            "Завдаток — під час підписання договору. Рахунок належить іншій людині, не власнику, "
            "і завдаток потрібен переказом сьогодні ввечері.",
            ("Взяти документ на перегляд", "Перегляд у суботу",
             "Завдаток на чужий рахунок сьогодні, ще до договору", "Ціна"),
            2, "Завдаток платять людині з договору, коли його підписуєте. Не незнайомцю й не наперед.",
        ),
        ScamCase(
            "1-кімнатна квартира, XI район, 35 м², 210 000 HUF/міс. Зустрітися не можу. "
            "Airbnb надійно потримає вашу оплату й передасть ключі — просто сплатіть за моїм посиланням.",
            ("Посилання на оплату поза сайтом, «під захистом Airbnb»", "XI район", "1 кімната", "Площа 35 м²"),
            0, "Фальшиві посилання «захисту Airbnb» — поширений трюк. Оренда так не працює.",
        ),
        ScamCase(
            "2-кімнатна квартира, VIII район, 48 м², 230 000 HUF/міс. Фото як у готелі, і ті самі знімки є "
            "в оголошеннях інших міст. Власник одразу просить копію паспорта електронною поштою.",
            ("VIII район", "Фото взяті з інших оголошень і паспорт просять одразу", "Ціна за місяць", "2 кімнати"),
            1, "Чужі фото й ранні запити документів — тривожні знаки, а ваш документ можуть використати.",
        ),
        ScamCase(
            "4-кімнатна квартира, II район, 120 м², 150 000 HUF/міс. з усіма комунальними. "
            "Ціна така низька, бо я просто шукаю надійних орендарів.",
            ("II район", "120 м² за 150 000 HUF з комунальними: набагато дешевше за ринок",
             "Пошук надійних орендарів", "4 кімнати"),
            1, "Ціна набагато нижча за схожі квартири — найчастіша приманка. Порівняйте з медіаною району.",
        ),
        ScamCase(
            "Студія, IX район, 28 м², 170 000 HUF/міс. Пишіть лише англійською. Договір надішле мій юрист. "
            "Сплатіть перший місяць і завдаток до перегляду, щоб я притримав квартиру для вас.",
            ("Договір надсилає юрист", "Студія в IX районі",
             "Сплатити перший місяць і завдаток до перегляду", "Писати англійською"),
            2, "Ніколи не платіть, поки не побачите квартиру й не зустрінетеся з власником чи агентом.",
        ),
    ],
    "hu": [
        ScamCase(
            "2 szobás lakás, V. kerület, 55 m², 140 000 Ft/hó. Gyönyörű dunai panoráma. Külföldön dolgozom, "
            "ezért nem tudom megmutatni a lakást. Küldd el a kauciót, és postán küldöm a kulcsokat.",
            ("A dunai panoráma", "A tulaj nem tudja megmutatni a lakást, és előre kéri a kauciót",
             "A lakás mérete", "Az V. kerületben van"),
            1, "Egy valódi bérbeadó megmutatja a lakást, mielőtt bármi pénz gazdát cserél. A postán küldött kulcs klasszikus csalás.",
        ),
        ScamCase(
            "Garzon, VII. kerület, 30 m², 190 000 Ft/hó. Csak WhatsAppon. "
            "Fizess egy hónapot előre Western Unionnal, hogy időpontot kapj a megtekintésre.",
            ("Kevés a garzon", "Western Union fizetés a megtekintési időpontért", "VII. kerület", "Havi ár"),
            1, "A pénzküldő szolgáltatások nem visszafordíthatók. Soha ne fizess csak azért, hogy megnézz egy lakást.",
        ),
        ScamCase(
            "3 szobás lakás, XIII. kerület, 80 m², 160 000 Ft/hó, új építésű ház. "
            "Sokan érdeklődnek, ezért az kapja meg, aki ma elsőként elutalja a kauciót.",
            ("Új építésű ház", "XIII. kerület", "Nyomás, hogy még ma, megtekintés előtt utalj", "3 szoba"),
            2, "A megtekintés előtti fizetésre sürgetés nyomásgyakorlás. Egy tisztességes bérbeadó előbb megmutatja a lakást.",
        ),
        ScamCase(
            "2 szobás lakás, VI. kerület, 50 m², 260 000 Ft/hó. Megtekintés szombaton 10:00-kor, hozz igazolványt. "
            "A kaució a szerződéskötéskor fizetendő. A számla nem a tulajdonosé, hanem valaki másé, "
            "és ma estig kell a kaució átutalással.",
            ("Igazolvány a megtekintésre", "Szombati megtekintés",
             "Kaució más számlájára ma este, szerződés előtt", "Az ár"),
            2, "A kauciót a szerződésben szereplő személynek fizeted aláíráskor. Nem idegennek, és nem előre.",
        ),
        ScamCase(
            "1 szobás lakás, XI. kerület, 35 m², 210 000 Ft/hó. Személyesen nem tudok találkozni. "
            "Az Airbnb biztonságosan megőrzi a fizetésedet és elküldi a kulcsokat, csak fizess az általam küldött linken.",
            ("Fizetési link az oldalon kívül, «Airbnb-védelemmel»", "XI. kerület", "1 szobás lakás", "35 m²"),
            0, "A hamis «Airbnb-védelem» linkek gyakori trükkök. Az albérlet nem így működik.",
        ),
        ScamCase(
            "2 szobás lakás, VIII. kerület, 48 m², 230 000 Ft/hó. A fotók szállodaszerűek, és ugyanezek a képek "
            "más városok hirdetéseiben is szerepelnek. A tulaj már elsőre e-mailben kéri az útleveled másolatát.",
            ("VIII. kerület", "Máshonnan vett fotók és azonnal kért útlevél", "Havi ár", "2 szoba"),
            1, "A lopott fotók és a korai iratkérés figyelmeztető jelek, és az iratoddal vissza lehet élni.",
        ),
        ScamCase(
            "4 szobás lakás, II. kerület, 120 m², 150 000 Ft/hó rezsivel együtt. "
            "Azért ilyen olcsó, mert csak megbízható bérlőket keresek.",
            ("II. kerület", "120 m² 150 000 Ft-ért rezsivel: messze a piaci ár alatt",
             "Megbízható bérlők keresése", "4 szoba"),
            1, "A hasonló lakásoknál jóval alacsonyabb ár a leggyakoribb csali. Hasonlítsd össze a kerületi mediánnal.",
        ),
        ScamCase(
            "Garzon, IX. kerület, 28 m², 170 000 Ft/hó. Csak angolul válaszolj. Az ügyvédem küldi a szerződést. "
            "Fizesd ki az első hónapot és a kauciót a megtekintés előtt, hogy félretegyem neked.",
            ("Ügyvéd küldi a szerződést", "Garzon a IX. kerületben",
             "Első hónap és kaució fizetése a megtekintés előtt", "Angol nyelvű válasz"),
            2, "Soha ne fizess, amíg nem láttad a lakást, és nem találkoztál a tulajjal vagy az ügynökkel.",
        ),
    ],
}
SCAM_CASES = SCAM_CASES_I18N["en"]


def scam_cases(lang: str) -> list[ScamCase]:
    return SCAM_CASES_I18N.get(lang) or SCAM_CASES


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


def player_name(user_id: int, me: int, lang: str = "en") -> str:
    from app.bot.i18n import t

    return t(lang, "g_you") if user_id == me else t(lang, "g_player", n=str(user_id)[-4:])


async def leaderboard(session: AsyncSession, me: int, n: int = 5, lang: str = "en") -> list[str]:
    rows = (await session.execute(
        select(GameStats.user_id, GameStats.day_points)
        .where(GameStats.day == today(), GameStats.day_points > 0)
        .order_by(GameStats.day_points.desc(), GameStats.user_id).limit(n)
    )).all()
    medals = ["🥇", "🥈", "🥉"] + [f"{i}." for i in range(4, n + 1)]
    return [f"{medals[i]} {player_name(uid, me, lang)} — {pts}" for i, (uid, pts) in enumerate(rows)]


async def my_rank(session: AsyncSession, me: int) -> int | None:
    st = await session.get(GameStats, me)
    if not st or st.day != today() or not st.day_points:
        return None
    better = await session.scalar(select(func.count()).select_from(GameStats).where(
        GameStats.day == today(), GameStats.day_points > st.day_points))
    return (better or 0) + 1
