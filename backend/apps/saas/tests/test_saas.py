from datetime import timedelta
from decimal import Decimal

import pytest
from django.core import mail
from django.utils import timezone

from apps.accounts.models import User
from apps.saas import bot, services
from apps.saas.models import Subscription, SubscriptionPayment, TelegramLink, VerificationCode

SECRET = "test-webhook-secret"


@pytest.fixture
def tg(settings, monkeypatch):
    """Telegram API chaqiruvlarini yozib boradi (tarmoqqa chiqmaydi)."""
    settings.TELEGRAM_BOT_TOKEN = "123:abc"
    settings.TELEGRAM_BOT_USERNAME = "savdolarim_bot"
    settings.TELEGRAM_WEBHOOK_SECRET = SECRET
    calls: list[tuple[str, dict]] = []
    monkeypatch.setattr(bot, "call", lambda method, payload: calls.append((method, payload)) or {})
    return calls


def _hook(api, update):
    return api().post("/api/v1/saas/telegram/webhook/", update, format="json",
                      HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN=SECRET)  # fmt: skip


def _msg(tg_id, **kw):
    return {"message": {"from": {"id": tg_id, "username": "ali", "language_code": "uz"},
                        "chat": {"id": tg_id, "type": "private"}, **kw}}  # fmt: skip


def _last_code(calls) -> str:
    text = [p["text"] for m, p in calls if m == "sendMessage"][-1]
    return text.split("<b>")[1].split("</b>")[0]


def _signup(api, tg, tg_id=555, phone="+998 90 123 45 67"):
    res = api().post("/api/v1/saas/signup/start/",
                     {"full_name": "Ali Valiyev", "shop_name": "Ali Qurilish"}, format="json")  # fmt: skip
    assert res.status_code == 201, res.content
    token = res.data["token"]
    assert res.data["telegram_url"] == f"https://t.me/savdolarim_bot?start={token}"
    assert _hook(api, _msg(tg_id, text=f"/start {token}")).status_code == 200
    assert api().get(f"/api/v1/saas/flow/{token}/").data["stage"] == "waiting_contact"
    _hook(api, _msg(tg_id, contact={"user_id": tg_id, "phone_number": phone}))
    assert api().get(f"/api/v1/saas/flow/{token}/").data["stage"] == "code_sent"
    return token, _last_code(tg)


@pytest.mark.django_db
def test_full_signup_creates_trial_tenant(api, tg):
    token, code = _signup(api, tg)
    bad = api().post(
        "/api/v1/saas/signup/verify/", {"token": token, "code": "000000"}, format="json"
    )
    assert bad.status_code == 400 and bad.data["error"]["code"] == "invalid_code"
    ok = api().post("/api/v1/saas/signup/verify/", {"token": token, "code": code}, format="json")
    assert ok.status_code == 200 and ok.data["stage"] == "verified"
    weak = api().post("/api/v1/saas/signup/complete/", {"token": token, "password": "123"},
                      format="json")  # fmt: skip
    assert weak.status_code == 400
    res = api().post("/api/v1/saas/signup/complete/",
                     {"token": token, "password": "Yaxshi-parol1"}, format="json")  # fmt: skip
    assert res.status_code == 201, res.content
    assert res.data["access"] and res.cookies.get("crm_refresh")
    owner = User.objects.get(username="998901234567")
    assert owner.tenant.name == "Ali Qurilish" and owner.is_owner
    sub = owner.tenant.subscription
    assert sub.status == Subscription.TRIAL and sub.source == "web"
    assert 29 <= sub.days_left <= 30
    assert TelegramLink.objects.get(user=owner).telegram_id == 555
    # telefon raqami bilan kirish
    login = api().post("/api/v1/auth/login/",
                       {"username": "+998 (90) 123-45-67", "password": "Yaxshi-parol1"},
                       format="json")  # fmt: skip
    assert login.status_code == 200
    # bir martalik: qayta ishlatib bo'lmaydi
    again = api().post("/api/v1/saas/signup/complete/",
                       {"token": token, "password": "Yaxshi-parol1"}, format="json")  # fmt: skip
    assert again.status_code == 410


@pytest.mark.django_db
def test_signup_rejects_foreign_contact_and_existing_phone(api, tg):
    res = api().post("/api/v1/saas/signup/start/", {"full_name": "A", "shop_name": "B"},
                     format="json")  # fmt: skip
    token = res.data["token"]
    _hook(api, _msg(7, text=f"/start {token}"))
    _hook(api, _msg(7, contact={"user_id": 999, "phone_number": "998901111111"}))
    assert api().get(f"/api/v1/saas/flow/{token}/").data["stage"] == "waiting_contact"

    User.objects.create_user(username="998902222222", password="x")
    _hook(api, _msg(7, contact={"user_id": 7, "phone_number": "998902222222"}))
    assert api().get(f"/api/v1/saas/flow/{token}/").data["stage"] == "waiting_contact"


@pytest.mark.django_db
def test_webhook_requires_secret(api, tg):
    res = api().post("/api/v1/saas/telegram/webhook/", _msg(1, text="/start"), format="json")
    assert res.status_code == 403


@pytest.mark.django_db
def test_signup_unavailable_without_bot(api, settings):
    settings.TELEGRAM_BOT_TOKEN = ""
    res = api().post("/api/v1/saas/signup/start/", {"full_name": "A", "shop_name": "B"},
                     format="json")  # fmt: skip
    assert res.status_code == 503


@pytest.mark.django_db
def test_password_reset_via_telegram(api, tg):
    token, code = _signup(api, tg, tg_id=777, phone="998935554433")
    api().post("/api/v1/saas/signup/verify/", {"token": token, "code": code}, format="json")
    api().post("/api/v1/saas/signup/complete/", {"token": token, "password": "Birinchi-parol1"},
               format="json")  # fmt: skip

    res = api().post("/api/v1/saas/reset/start/", {"login": "93 555 44 33"}, format="json")
    assert res.status_code == 201
    rtoken = res.data["token"]
    _hook(api, _msg(888, text=f"/start {rtoken}"))  # boshqa Telegram — rad
    assert api().get(f"/api/v1/saas/flow/{rtoken}/").data["stage"] == "waiting_start"
    _hook(api, _msg(777, text=f"/start {rtoken}"))
    assert api().get(f"/api/v1/saas/flow/{rtoken}/").data["stage"] == "code_sent"
    done = api().post("/api/v1/saas/reset/complete/",
                      {"token": rtoken, "code": _last_code(tg), "password": "Yangi-parol-22"},
                      format="json")  # fmt: skip
    assert done.status_code == 204, done.content
    assert User.objects.get(username="998935554433").check_password("Yangi-parol-22")


@pytest.mark.django_db
def test_new_tenant_gets_trial_and_expired_is_read_only(api, owner, tenant):
    sub = tenant.subscription
    assert sub.status == Subscription.TRIAL
    client = api(owner)
    assert client.post("/api/v1/finance/expense-categories/", {"name": "Sinov xarajati"},
                       format="json").status_code == 201  # fmt: skip

    sub.trial_ends_at = timezone.now() - timedelta(days=1)
    sub.save()
    tenant.refresh_from_db()
    owner.refresh_from_db()
    client = api(owner)
    res = client.post(
        "/api/v1/finance/expense-categories/", {"name": "Sinov xarajati 2"}, format="json"
    )
    assert res.status_code == 402
    assert res.data["error"]["code"] == "subscription_expired"
    assert client.get("/api/v1/finance/expense-categories/").status_code == 200
    me = client.get("/api/v1/saas/subscription/")
    assert me.data["status"] == "expired" and me.data["read_only"] is True
    assert client.patch("/api/v1/auth/me/", {"theme": "dark"}, format="json").status_code == 200


@pytest.fixture
def admin_user(db):
    return User.objects.create_superuser(username="boss", password="Admin-parol1")


@pytest.mark.django_db
def test_admin_panel_requires_superuser(api, owner, admin_user):
    assert api(owner).get("/api/v1/saas/admin/overview/").status_code == 403
    assert api().get("/api/v1/saas/admin/overview/").status_code == 401
    bad = api().post("/api/v1/saas/admin/auth/login/",
                     {"username": owner.username, "password": "Str0ng-pass!"}, format="json")  # fmt: skip
    assert bad.status_code == 401
    ok = api().post("/api/v1/saas/admin/auth/login/",
                    {"username": "boss", "password": "Admin-parol1"}, format="json")  # fmt: skip
    assert ok.status_code == 200 and ok.cookies.get("crm_admin_refresh")
    # do'kon egasining oddiy kirishi superuser'ni do'kon sifatida kiritmaydi
    shop = api().post("/api/v1/auth/login/", {"username": "boss", "password": "Admin-parol1"},
                      format="json")  # fmt: skip
    assert shop.status_code == 401


@pytest.mark.django_db
def test_admin_list_extend_block(api, tenant, owner, admin_user, make_tenant):
    make_tenant("Ikkinchi do'kon")
    client = api(admin_user)
    overview = client.get("/api/v1/saas/admin/overview/").data
    assert overview["total"] == 2 and overview["by_status"]["trial"] == 2
    rows = client.get("/api/v1/saas/admin/tenants/", {"search": "Qurilish"}).data
    assert [r["id"] for r in rows] == [tenant.pk]
    assert rows[0]["owner_login"] == owner.username and rows[0]["status"] == "trial"

    res = client.post(f"/api/v1/saas/admin/tenants/{tenant.pk}/extend/",
                      {"months": 2, "method": "transfer", "note": "Dekabr-yanvar"}, format="json")  # fmt: skip
    assert res.status_code == 200, res.content
    assert res.data["tenant"]["status"] == "active"
    pay = SubscriptionPayment.objects.get(tenant=tenant)
    assert pay.amount == Decimal("600000") and pay.months == 2
    # muddat sinov tugashidan keyin qo'shiladi (sinov kunlari yo'qolmaydi)
    sub = Subscription.objects.get(tenant=tenant)
    assert sub.paid_until >= sub.trial_ends_at + timedelta(days=59)
    assert str(client.get("/api/v1/saas/admin/overview/").data["mrr"]) == "300000.00"

    blocked = client.patch(f"/api/v1/saas/admin/tenants/{tenant.pk}/", {"is_active": False},
                           format="json")  # fmt: skip
    assert blocked.data["tenant"]["status"] == "blocked"
    login = api().post("/api/v1/auth/login/", {"username": owner.username,
                                               "password": "Str0ng-pass!"}, format="json")  # fmt: skip
    assert login.status_code == 401
    assert (
        client.get("/api/v1/saas/admin/tenants/", {"status": "blocked"}).data[0]["id"] == tenant.pk
    )


@pytest.mark.django_db
def test_email_verification(api, owner, settings):
    settings.EMAIL_HOST = "smtp.example.com"
    TelegramLink.objects.create(user=owner, telegram_id=42)
    client = api(owner)
    assert client.post("/api/v1/saas/email/start/", {"email": "Ali@Gmail.com"},
                       format="json").status_code == 204  # fmt: skip
    code = mail.outbox[-1].body.split(": ")[1][:6]
    res = client.post("/api/v1/saas/email/verify/", {"code": code}, format="json")
    assert res.status_code == 200 and res.data["email_verified"] is True
    owner.refresh_from_db()
    assert owner.email == "ali@gmail.com"


@pytest.mark.django_db
def test_ai_insights(api, owner, settings, monkeypatch):
    client = api(owner)
    assert client.post("/api/v1/saas/ai/insights/").status_code == 503
    settings.AI_API_KEY = "key"
    captured = {}

    class Res:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "choices": [
                    {
                        "message": {
                            "content": '{"summary": "Yaxshi", "good": ["a"], '
                            '"problems": [], "actions": ["b"]}'
                        }
                    }
                ]
            }

    def fake_post(url, headers, json, timeout):
        captured["data"] = json["messages"][1]["content"]
        return Res()

    monkeypatch.setattr("apps.saas.ai.httpx.post", fake_post)
    res = client.post("/api/v1/saas/ai/insights/")
    assert res.status_code == 200 and res.data["summary"] == "Yaxshi" and not res.data["cached"]
    assert "last_30_days" in captured["data"]
    assert client.get("/api/v1/saas/ai/insights/").data["cached"] is True


def test_normalize_phone():
    assert services.normalize_phone("+998 (90) 123-45-67") == "998901234567"
    assert services.normalize_phone("90 123 45 67") == "998901234567"


@pytest.mark.django_db
def test_reminders(tenant, settings, tg):
    from apps.saas.tasks import send_subscription_reminders

    sub = tenant.subscription
    sub.owner_telegram_id = 99
    sub.trial_ends_at = timezone.now() + timedelta(days=2, hours=12)
    sub.save()
    assert send_subscription_reminders() == 1
    assert send_subscription_reminders() == 0  # takrorlanmaydi
    assert VerificationCode.objects.count() == 0
