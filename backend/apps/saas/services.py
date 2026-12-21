"""Platforma biznes mantig'i: ro'yxatdan o'tish, parolni tiklash, email, obunani uzaytirish."""

import hashlib
import hmac
import logging
import re
import secrets
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework import status

from apps.core import audit
from apps.core.exceptions import DomainError

from .models import Subscription, SubscriptionPayment, TelegramLink, VerificationCode

logger = logging.getLogger(__name__)

CODE_TTL = timedelta(minutes=10)
FLOW_TTL = timedelta(minutes=30)
MAX_ATTEMPTS = 5


def normalize_phone(value: str) -> str:
    """'+998 (90) 123-45-67' → '998901234567'. 9 xonali mahalliy raqamga 998 qo'shiladi."""
    digits = re.sub(r"\D", "", value or "")
    if len(digits) == 9:
        digits = "998" + digits
    return digits


def looks_like_phone(value: str) -> bool:
    return bool(re.fullmatch(r"[\d\s()+\-]{9,20}", (value or "").strip()))


def _hash(code: str) -> str:
    return hmac.new(settings.SECRET_KEY.encode(), code.encode(), hashlib.sha256).hexdigest()


def _new_code() -> str:
    return f"{secrets.randbelow(10**6):06d}"


def bot_url(token: str) -> str:
    username = settings.TELEGRAM_BOT_USERNAME.lstrip("@")
    return f"https://t.me/{username}?start={token}" if username else ""


def send_code_for(vc: VerificationCode) -> None:
    """Yangi kod yaratib, Telegram (signup/reset) yoki email orqali yuboradi."""
    code = _new_code()
    vc.code_hash = _hash(code)
    vc.code_sent_at = timezone.now()
    vc.attempts = 0
    vc.expires_at = max(vc.expires_at, timezone.now() + CODE_TTL)
    vc.save(update_fields=["code_hash", "code_sent_at", "attempts", "expires_at", "updated_at"])
    if vc.purpose == VerificationCode.EMAIL:
        send_mail(
            subject="Savdolarim — tasdiqlash kodi",
            message=(
                f"Tasdiqlash kodingiz: {code}\n\nKod 10 daqiqa amal qiladi. "
                "Agar bu so'rovni siz yubormagan bo'lsangiz, xatni e'tiborsiz qoldiring."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[vc.email],
        )
        return
    from . import bot

    bot.send(vc.telegram_id, bot.text(vc.language, "code", code=code),
             reply_markup={"remove_keyboard": True})  # fmt: skip


def _flow(token: str, purpose: str) -> VerificationCode:
    vc = VerificationCode.objects.filter(token=token, purpose=purpose).first()
    if vc is None or vc.used_at or vc.is_expired:
        raise DomainError(
            "Havola eskirgan. Qaytadan boshlang",
            code="flow_expired",
            status_code=status.HTTP_410_GONE,
        )
    return vc


def check_code(vc: VerificationCode, code: str) -> None:
    if not vc.code_hash:
        raise DomainError("Kod hali yuborilmagan", code="code_not_sent")
    if vc.attempts >= MAX_ATTEMPTS:
        raise DomainError("Urinishlar soni tugadi. Qaytadan boshlang", code="too_many_attempts")
    if vc.code_sent_at and vc.code_sent_at + CODE_TTL < timezone.now():
        raise DomainError("Kod eskirgan. Qaytadan boshlang", code="code_expired")
    if not hmac.compare_digest(vc.code_hash, _hash((code or "").strip())):
        vc.attempts += 1
        vc.save(update_fields=["attempts", "updated_at"])
        raise DomainError("Kod noto'g'ri", code="invalid_code")
    vc.verified_at = timezone.now()
    vc.save(update_fields=["verified_at", "updated_at"])


def _check_password(password: str, user=None) -> None:
    try:
        if len(password or "") < 8 or (password or "").isdigit():
            raise ValidationError("Parol kamida 8 belgi bo'lsin va faqat raqam bo'lmasin")
        validate_password(password, user=user)
    except ValidationError as e:
        raise DomainError(
            "Parol juda oddiy: kamida 8 belgi, faqat raqamdan iborat bo'lmasin",
            code="weak_password",
            details={"password": list(e.messages)},
        ) from None


# ── Ro'yxatdan o'tish ───────────────────────────────────────────────────────


def start_signup(*, full_name: str, shop_name: str, language: str, ip: str | None):
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_BOT_USERNAME:
        raise DomainError(
            "Ro'yxatdan o'tish vaqtincha ishlamayapti. Biz bilan bog'laning",
            code="signup_unavailable",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    return VerificationCode.objects.create(
        purpose=VerificationCode.SIGNUP,
        token=secrets.token_urlsafe(24),
        full_name=full_name.strip(),
        shop_name=shop_name.strip(),
        language=language if language in ("uz", "ru", "en") else "uz",
        expires_at=timezone.now() + FLOW_TTL,
        ip=ip,
    )


@transaction.atomic
def complete_signup(*, token: str, password: str):
    from apps.tenancy.services import provision_tenant

    vc = _flow(token, VerificationCode.SIGNUP)
    vc = VerificationCode.objects.select_for_update().get(pk=vc.pk)
    if not vc.verified_at or vc.used_at:
        raise DomainError("Avval Telegram kodini tasdiqlang", code="not_verified")
    User = get_user_model()
    if (
        User.objects.filter(username=vc.phone).exists()
        or TelegramLink.objects.filter(telegram_id=vc.telegram_id).exists()
    ):
        raise DomainError(
            "Bu raqam yoki Telegram bilan akkaunt allaqachon bor. «Parolni unutdim» orqali kiring",
            code="account_exists",
            status_code=status.HTTP_409_CONFLICT,
        )
    _check_password(password)
    result = provision_tenant(
        name=vc.shop_name,
        owner_username=vc.phone,
        owner_password=password,
        owner_first_name=vc.full_name,
        phone=f"+{vc.phone}",
    )
    owner = result.owner
    owner.language = vc.language
    owner.phone = f"+{vc.phone}"
    owner.save(update_fields=["language", "phone"])
    TelegramLink.objects.create(
        user=owner, telegram_id=vc.telegram_id, telegram_username=vc.telegram_username
    )
    sub = result.tenant.subscription
    sub.source = "web"
    sub.owner_telegram_id = vc.telegram_id
    sub.last_seen_at = timezone.now()
    sub.save(update_fields=["source", "owner_telegram_id", "last_seen_at", "updated_at"])
    vc.used_at = timezone.now()
    vc.save(update_fields=["used_at", "updated_at"])
    audit.record(action="saas.signup", entity="tenant", entity_id=result.tenant.pk,
                 tenant=result.tenant, user=owner)  # fmt: skip
    transaction.on_commit(lambda: notify_admin_new_signup(result.tenant.pk))
    return owner


def notify_admin_new_signup(tenant_id: int) -> None:
    chat_id = settings.SAAS_ADMIN_TELEGRAM_CHAT_ID
    if not chat_id:
        return
    from apps.tenancy.models import Tenant

    from . import bot

    tenant = Tenant.objects.select_related("subscription").get(pk=tenant_id)
    owner = tenant.users.order_by("id").first()
    tg = getattr(getattr(owner, "telegram_link", None), "telegram_username", "")
    bot.send(
        int(chat_id),
        "🆕 <b>Yangi akkaunt</b>\n"
        f"🏪 {tenant.name}\n👤 {owner.first_name if owner else ''}\n📞 {tenant.phone}"
        + (f"\n✈️ @{tg}" if tg else "")
        + f"\n⏳ Sinov: {timezone.localtime(tenant.subscription.trial_ends_at):%d.%m.%Y} gacha",
    )


# ── Parolni tiklash (Telegram orqali) ───────────────────────────────────────


def start_reset(*, login: str, language: str, ip: str | None):
    User = get_user_model()
    value = (login or "").strip()
    username = normalize_phone(value) if looks_like_phone(value) else value
    user = User.objects.filter(username=username, is_active=True).first()
    if user is None or not hasattr(user, "telegram_link"):
        raise DomainError(
            "Bu login bilan Telegram'ga bog'langan akkaunt topilmadi. Do'kon egasi yoki biz bilan "
            "bog'laning",
            code="reset_unavailable",
            status_code=status.HTTP_404_NOT_FOUND,
        )
    return VerificationCode.objects.create(
        purpose=VerificationCode.RESET,
        token=secrets.token_urlsafe(24),
        user=user,
        language=language if language in ("uz", "ru", "en") else "uz",
        expires_at=timezone.now() + FLOW_TTL,
        ip=ip,
    )


@transaction.atomic
def complete_reset(*, token: str, code: str, password: str):
    vc = _flow(token, VerificationCode.RESET)
    vc = VerificationCode.objects.select_for_update().get(pk=vc.pk)
    if not vc.verified_at:
        check_code(vc, code)
    user = vc.user
    _check_password(password, user)
    user.set_password(password)
    user.save(update_fields=["password"])
    vc.used_at = timezone.now()
    vc.save(update_fields=["used_at", "updated_at"])
    audit.record(action="saas.password_reset", entity="user", entity_id=user.pk,
                 tenant=user.tenant, user=user)  # fmt: skip
    return user


# ── Email (Gmail) ulash ─────────────────────────────────────────────────────


def start_email(*, user, email: str):
    if not settings.EMAIL_HOST:
        raise DomainError(
            "Email yuborish hali sozlanmagan. Biz bilan bog'laning",
            code="email_unavailable",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    email = email.strip().lower()
    recent = VerificationCode.objects.filter(
        purpose=VerificationCode.EMAIL,
        user=user,
        created_at__gte=timezone.now() - timedelta(hours=1),
    ).count()
    if recent >= 5:
        raise DomainError("Juda ko'p urinish. Birozdan keyin qayta urinib ko'ring", code="throttled",
                          status_code=status.HTTP_429_TOO_MANY_REQUESTS)  # fmt: skip
    vc = VerificationCode.objects.create(
        purpose=VerificationCode.EMAIL,
        token=secrets.token_urlsafe(24),
        user=user,
        email=email,
        expires_at=timezone.now() + CODE_TTL,
    )
    send_code_for(vc)
    return vc


@transaction.atomic
def verify_email(*, user, code: str) -> str:
    vc = (
        VerificationCode.objects.select_for_update()
        .filter(purpose=VerificationCode.EMAIL, user=user, used_at=None,
                expires_at__gt=timezone.now())
        .order_by("-created_at")
        .first()
    )  # fmt: skip
    if vc is None:
        raise DomainError("Kod eskirgan. Qaytadan yuboring", code="code_expired")
    check_code(vc, code)
    user.email = vc.email
    user.save(update_fields=["email"])
    TelegramLink.objects.filter(user=user).update(email_verified=True)
    vc.used_at = timezone.now()
    vc.save(update_fields=["used_at", "updated_at"])
    return vc.email


# ── Obuna ───────────────────────────────────────────────────────────────────


@transaction.atomic
def extend_subscription(*, tenant, months: int, amount: Decimal | None = None, method: str = "cash", note: str = "",
                        by) -> SubscriptionPayment:  # fmt: skip
    """Admin to'lovni qabul qildi: muddat hozirgi tugash vaqtidan (yoki bugundan) uzaytiriladi."""
    sub = Subscription.objects.select_for_update().get(tenant=tenant)
    now = timezone.now()
    start = max(now, sub.ends_at)
    end = start + timedelta(days=30 * months)
    sub.paid_until = end
    sub.last_reminder = ""
    sub.save(update_fields=["paid_until", "last_reminder", "updated_at"])
    payment = SubscriptionPayment.objects.create(
        tenant=tenant,
        amount=amount if amount is not None else sub.monthly_price * months,
        months=months,
        period_start=start,
        period_end=end,
        method=method,
        note=note,
        created_by=by,
    )
    audit.record(action="saas.extend", entity="tenant", entity_id=tenant.pk, tenant=tenant, user=by,
                 after={"months": months, "amount": str(payment.amount),
                        "paid_until": end.isoformat()})  # fmt: skip
    return payment


def touch_seen(tenant_id: int | None) -> None:
    """Oxirgi faollik vaqti (ko'pi bilan 5 daqiqada bir marta yoziladi)."""
    if not tenant_id:
        return
    now = timezone.now()
    from django.db.models import Q

    Subscription.objects.filter(tenant_id=tenant_id).filter(
        Q(last_seen_at__isnull=True) | Q(last_seen_at__lt=now - timedelta(minutes=5))
    ).update(last_seen_at=now)
