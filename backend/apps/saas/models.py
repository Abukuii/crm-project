"""Ommaviy platforma: obuna, to'lovlar, Telegram/email tasdiqlash kodlari."""

from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel


class Subscription(TimeStampedModel):
    """Har bir do'konning (tenant) obunasi. Tenant yaratilganda signal orqali ochiladi."""

    TRIAL, ACTIVE, EXPIRED, BLOCKED = "trial", "active", "expired", "blocked"
    STATUS_LABELS = {
        TRIAL: "Bepul sinov",
        ACTIVE: "To'langan",
        EXPIRED: "Muddati tugagan",
        BLOCKED: "Bloklangan",
    }

    SOURCE_CHOICES = [("web", "Saytda ro'yxatdan o'tgan"), ("admin", "Admin ochgan"),
                      ("legacy", "Platformadan oldingi do'kon")]  # fmt: skip

    tenant = models.OneToOneField(
        "tenancy.Tenant", on_delete=models.CASCADE, related_name="subscription"
    )
    trial_ends_at = models.DateTimeField("Sinov tugashi")
    paid_until = models.DateTimeField("To'langan muddat", null=True, blank=True)
    monthly_price = models.DecimalField(
        "Oylik narx (so'm)", max_digits=14, decimal_places=2, default=Decimal("300000")
    )
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default="admin")
    owner_telegram_id = models.BigIntegerField(null=True, blank=True, db_index=True)
    last_seen_at = models.DateTimeField("Oxirgi faollik", null=True, blank=True, db_index=True)
    # Eslatma takrorlanmasligi uchun: "3d:2027-01-20" ko'rinishida
    last_reminder = models.CharField(max_length=40, blank=True)
    admin_note = models.TextField("Admin izohi", blank=True)

    class Meta:
        verbose_name = "Obuna"
        verbose_name_plural = "Obunalar"

    def __str__(self) -> str:
        return f"{self.tenant} — {self.status}"

    @property
    def ends_at(self):
        """Joriy kirish huquqi tugaydigan vaqt (sinov yoki to'langan muddat)."""
        if self.paid_until and self.paid_until > self.trial_ends_at:
            return self.paid_until
        return self.trial_ends_at

    @property
    def status(self) -> str:
        if not self.tenant.is_active:
            return self.BLOCKED
        now = timezone.now()
        if self.paid_until and self.paid_until > now:
            return self.ACTIVE
        if self.trial_ends_at > now:
            return self.TRIAL
        return self.EXPIRED

    @property
    def days_left(self) -> int:
        delta = self.ends_at - timezone.now()
        return max(0, delta.days + (1 if delta.seconds else 0)) if delta > timedelta(0) else 0

    @property
    def is_read_only(self) -> bool:
        return self.status == self.EXPIRED


class SubscriptionPayment(TimeStampedModel):
    METHOD_CHOICES = [("cash", "Naqd"), ("card", "Karta"), ("transfer", "O'tkazma"),
                      ("click", "Click"), ("payme", "Payme"), ("other", "Boshqa")]  # fmt: skip

    tenant = models.ForeignKey(
        "tenancy.Tenant", on_delete=models.CASCADE, related_name="subscription_payments"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    months = models.PositiveSmallIntegerField(default=1)
    period_start = models.DateTimeField()
    period_end = models.DateTimeField()
    method = models.CharField(max_length=10, choices=METHOD_CHOICES, default="cash")
    note = models.CharField(max_length=300, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        verbose_name = "Obuna to'lovi"
        verbose_name_plural = "Obuna to'lovlari"
        ordering = ["-created_at"]


class TelegramLink(TimeStampedModel):
    """Foydalanuvchining tasdiqlangan Telegram hisobi (parolni tiklash va eslatmalar uchun)."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="telegram_link"
    )
    telegram_id = models.BigIntegerField(unique=True)
    telegram_username = models.CharField(max_length=64, blank=True)
    email_verified = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Telegram bog'lanishi"
        verbose_name_plural = "Telegram bog'lanishlari"


class VerificationCode(TimeStampedModel):
    """Bir martalik tasdiqlash: ro'yxatdan o'tish, parolni tiklash (Telegram) va email."""

    SIGNUP, RESET, EMAIL = "signup", "reset", "email"
    PURPOSE_CHOICES = [(SIGNUP, "Ro'yxatdan o'tish"), (RESET, "Parolni tiklash"),
                       (EMAIL, "Email tasdiqlash")]  # fmt: skip

    purpose = models.CharField(max_length=10, choices=PURPOSE_CHOICES)
    # Telegram deep link parametri (t.me/bot?start=<token>) va sayt bilan bog'lovchi kalit
    token = models.CharField(max_length=64, unique=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True, related_name="+"
    )
    full_name = models.CharField(max_length=150, blank=True)
    shop_name = models.CharField(max_length=200, blank=True)
    language = models.CharField(max_length=2, default="uz")
    telegram_id = models.BigIntegerField(null=True, blank=True, db_index=True)
    telegram_username = models.CharField(max_length=64, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    code_hash = models.CharField(max_length=128, blank=True)
    code_sent_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    verified_at = models.DateTimeField(null=True, blank=True)
    used_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField()
    ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        verbose_name = "Tasdiqlash kodi"
        verbose_name_plural = "Tasdiqlash kodlari"
        indexes = [models.Index(fields=["purpose", "telegram_id"])]

    @property
    def is_expired(self) -> bool:
        return self.expires_at <= timezone.now()

    @property
    def stage(self) -> str:
        if self.used_at:
            return "used"
        if self.is_expired:
            return "expired"
        if self.verified_at:
            return "verified"
        if self.code_hash:
            return "code_sent"
        if self.telegram_id:
            return "waiting_contact"
        return "waiting_start"


class AiReport(TimeStampedModel):
    """AI tahlil natijalari (kesh va kunlik limit uchun). tenant=None — admin tahlili."""

    tenant = models.ForeignKey(
        "tenancy.Tenant", on_delete=models.CASCADE, null=True, blank=True, related_name="+"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    language = models.CharField(max_length=2, default="uz")
    result = models.JSONField(default=dict)
    model = models.CharField(max_length=100, blank=True)

    class Meta:
        verbose_name = "AI tahlil"
        verbose_name_plural = "AI tahlillar"
        ordering = ["-created_at"]
