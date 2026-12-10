import time
from datetime import timedelta

import httpx
import pytest

from app.db.models import Base, ParserStatus, Payment, User
from app.db.session import Session, engine, init_db
from app.parsers.http import PoliteClient
from app.parsers.alberlet import AlberletParser
from app.services.expiry import check_expirations
from app.services.scraper import run_source
from app.utils import utcnow
from aiogram.types import Update
from tests.fakebot import cb_update, get_dp, make_bot, msg_update

U = 777


@pytest.fixture
async def env():
    async with engine.begin() as c:
        await c.run_sync(Base.metadata.drop_all)
    await init_db()
    bot, sess = make_bot()
    yield bot, sess, get_dp()


def paid_update(payload, charge, amount, recurring=False, first=False, exp=None):
    sp = {"currency": "XTR", "total_amount": amount, "invoice_payload": payload,
          "telegram_payment_charge_id": charge, "provider_payment_charge_id": ""}
    if recurring:
        sp.update(is_recurring=True, is_first_recurring=first, subscription_expiration_date=exp)
    return Update.model_validate({"update_id": int(time.time() * 1000) % 10**9, "message": {
        "message_id": 9, "date": int(time.time()), "chat": {"id": U, "type": "private"},
        "from": {"id": U, "is_bot": False, "first_name": "U"}, "successful_payment": sp}})


async def test_stars_flow(env):
    bot, sess, dp = env
    await dp.feed_update(bot, msg_update(U, "/start"))
    await dp.feed_update(bot, cb_update(U, "lang:en:onb"))
    await dp.feed_update(bot, msg_update(U, "/subscription"))
    assert "Free trial" in sess.by_name("SendMessage")[-1].text

    await dp.feed_update(bot, cb_update(U, "sub:week"))
    inv = sess.by_name("SendInvoice")[-1]
    assert inv.currency == "XTR" and inv.prices[0].amount == 75 and inv.payload == "week"

    await dp.feed_update(bot, cb_update(U, "sub:month"))
    link = sess.by_name("CreateInvoiceLink")[-1]
    assert link.subscription_period == 2592000

    pq = Update.model_validate({"update_id": 99, "pre_checkout_query": {
        "id": "pq1", "from": {"id": U, "is_bot": False, "first_name": "U"}, "currency": "XTR",
        "total_amount": 75, "invoice_payload": "week"}})
    await dp.feed_update(bot, pq)
    assert sess.by_name("AnswerPreCheckoutQuery")[-1].ok is True

    await dp.feed_update(bot, paid_update("week", "ch_w1", 75))
    async with Session() as s:
        u = await s.get(User, U)
        assert u.premium_until > utcnow() + timedelta(days=6, hours=23)
    await dp.feed_update(bot, paid_update("week", "ch_w1", 75))  # duplicate ignored
    async with Session() as s:
        assert len((await s.execute(Payment.__table__.select())).all()) == 1

    exp = int(time.time()) + 30 * 86400
    await dp.feed_update(bot, paid_update("month", "ch_m1", 250, recurring=True, first=True, exp=exp))
    async with Session() as s:
        u = await s.get(User, U)
        assert u.star_sub_active and u.star_sub_charge_id == "ch_m1"
    await dp.feed_update(bot, cb_update(U, "sub:cancel"))
    call = sess.by_name("EditUserStarSubscription")[-1]
    assert call.is_canceled and call.telegram_payment_charge_id == "ch_m1"
    async with Session() as s:
        assert (await s.get(User, U)).star_sub_active is False

    # expiry: premium over -> user notified once, premium off
    async with Session() as s:
        u = await s.get(User, U)
        u.premium_until = utcnow() - timedelta(minutes=1)
        u.trial_until = utcnow() - timedelta(minutes=1)
        await s.commit()
    await check_expirations(bot)
    await check_expirations(bot)
    expired = [c for c in sess.by_name("SendMessage") if "premium has ended" in (c.text or "")]
    assert len(expired) == 1

    await dp.feed_update(bot, msg_update(1000, "/stats"))
    assert "325 ⭐ total" in sess.by_name("SendMessage")[-1].text


async def test_blocked_parser_alerts_admin(env, monkeypatch):
    bot, sess, _ = env

    def handler(request):
        return httpx.Response(403, headers={"cf-mitigated": "challenge"}, text="<html>Just a moment...</html>")

    orig_init = PoliteClient.__init__

    def patched(self, *a, **k):
        orig_init(self, 0, 0)
        self._client = httpx.AsyncClient(transport=httpx.MockTransport(handler))

    monkeypatch.setattr(PoliteClient, "__init__", patched)
    p = AlberletParser(["https://www.alberlet.hu/kiado-alberlet?ingatlan-tipus=lakas&megye=budapest"])
    await run_source(p, bot)
    assert not [c for c in sess.by_name("SendMessage") if c.chat_id == 1000]
    await run_source(p, bot)
    alerts = [c for c in sess.by_name("SendMessage") if c.chat_id == 1000]
    assert len(alerts) == 1 and "anti-bot" in alerts[0].text and "not a listing" in alerts[0].text and "http" not in alerts[0].text
    async with Session() as s:
        st = await s.get(ParserStatus, "alberlet")
        assert st.consecutive_failures == 2 and st.last_success_at is None
