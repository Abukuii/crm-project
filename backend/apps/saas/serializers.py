from datetime import datetime

from django.conf import settings
from rest_framework import serializers

from apps.accounts.models import User

from .metrics import inactive_days, last_activity
from .models import Subscription, SubscriptionPayment


class SignupStartSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=150)
    shop_name = serializers.CharField(max_length=200)
    language = serializers.ChoiceField(choices=User.LANG_CHOICES, default="uz")


class FlowSerializer(serializers.Serializer):
    token = serializers.CharField()
    telegram_url = serializers.CharField()
    expires_at = serializers.DateTimeField()


class FlowStatusSerializer(serializers.Serializer):
    stage = serializers.CharField()
    phone = serializers.CharField(allow_blank=True)


class CodeSerializer(serializers.Serializer):
    token = serializers.CharField()
    code = serializers.CharField(max_length=6)


class SignupCompleteSerializer(serializers.Serializer):
    token = serializers.CharField()
    password = serializers.CharField(write_only=True)


class ResetStartSerializer(serializers.Serializer):
    login = serializers.CharField(max_length=150)
    language = serializers.ChoiceField(choices=User.LANG_CHOICES, default="uz")


class ResetCompleteSerializer(serializers.Serializer):
    token = serializers.CharField()
    code = serializers.CharField(max_length=6, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True)


class EmailStartSerializer(serializers.Serializer):
    email = serializers.EmailField()


class EmailCodeSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=6)


class ContactsSerializer(serializers.Serializer):
    name = serializers.CharField()
    telegram = serializers.CharField(allow_blank=True)
    phone = serializers.CharField(allow_blank=True)
    email = serializers.CharField(allow_blank=True)


def contacts() -> dict:
    return {
        "name": settings.SAAS_CONTACT_NAME,
        "telegram": settings.SAAS_CONTACT_TELEGRAM,
        "phone": settings.SAAS_CONTACT_PHONE,
        "email": settings.SAAS_CONTACT_EMAIL,
    }


class MySubscriptionSerializer(serializers.Serializer):
    status = serializers.CharField()
    status_label = serializers.CharField()
    trial_ends_at = serializers.DateTimeField()
    paid_until = serializers.DateTimeField(allow_null=True)
    ends_at = serializers.DateTimeField()
    days_left = serializers.IntegerField()
    read_only = serializers.BooleanField()
    monthly_price = serializers.DecimalField(max_digits=14, decimal_places=2)
    email = serializers.CharField(allow_blank=True)
    email_verified = serializers.BooleanField()
    telegram_linked = serializers.BooleanField()
    ai_enabled = serializers.BooleanField()
    contacts = ContactsSerializer()


class AiResultSerializer(serializers.Serializer):
    summary = serializers.CharField(allow_blank=True)
    good = serializers.ListField(child=serializers.CharField())
    problems = serializers.ListField(child=serializers.CharField())
    actions = serializers.ListField(child=serializers.CharField())
    created_at = serializers.DateTimeField()
    cached = serializers.BooleanField()


# ── Admin ───────────────────────────────────────────────────────────────────


class AdminLoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class AdminTenantSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    phone = serializers.CharField()
    owner_name = serializers.SerializerMethodField()
    owner_login = serializers.SerializerMethodField()
    owner_email = serializers.SerializerMethodField()
    owner_telegram = serializers.SerializerMethodField()
    is_active = serializers.BooleanField()
    created_at = serializers.DateTimeField()
    status = serializers.SerializerMethodField()
    status_label = serializers.SerializerMethodField()
    source = serializers.SerializerMethodField()
    trial_ends_at = serializers.SerializerMethodField()
    paid_until = serializers.SerializerMethodField()
    ends_at = serializers.SerializerMethodField()
    days_left = serializers.SerializerMethodField()
    monthly_price = serializers.SerializerMethodField()
    last_seen_at = serializers.SerializerMethodField()
    last_sale_at = serializers.DateTimeField(allow_null=True)
    last_activity_at = serializers.SerializerMethodField()
    inactive_days = serializers.SerializerMethodField()
    sales_30d = serializers.SerializerMethodField()
    revenue_30d = serializers.SerializerMethodField()
    users_count = serializers.IntegerField()
    admin_note = serializers.SerializerMethodField()

    def _sub(self, obj) -> Subscription | None:
        return getattr(obj, "subscription", None)

    def _owner(self, obj):
        cache = self.context.setdefault("_owners", {})
        if obj.pk not in cache:
            cache[obj.pk] = (
                obj.users.filter(roles__is_system=True, roles__name="Egasi").order_by("id").first()
                or obj.users.order_by("id").first()
            )
        return cache[obj.pk]

    def get_owner_name(self, obj) -> str:
        u = self._owner(obj)
        return (u.get_full_name() or u.username) if u else ""

    def get_owner_login(self, obj) -> str:
        u = self._owner(obj)
        return u.username if u else ""

    def get_owner_email(self, obj) -> str:
        u = self._owner(obj)
        return u.email if u else ""

    def get_owner_telegram(self, obj) -> str:
        u = self._owner(obj)
        link = getattr(u, "telegram_link", None) if u else None
        return link.telegram_username if link else ""

    def get_status(self, obj) -> str:
        s = self._sub(obj)
        return s.status if s else "unknown"

    def get_status_label(self, obj) -> str:
        s = self._sub(obj)
        return Subscription.STATUS_LABELS.get(s.status, "") if s else ""

    def get_source(self, obj) -> str:
        s = self._sub(obj)
        return s.source if s else ""

    def get_trial_ends_at(self, obj) -> datetime | None:
        s = self._sub(obj)
        return s.trial_ends_at if s else None

    def get_paid_until(self, obj) -> datetime | None:
        s = self._sub(obj)
        return s.paid_until if s else None

    def get_ends_at(self, obj) -> datetime | None:
        s = self._sub(obj)
        return s.ends_at if s else None

    def get_days_left(self, obj) -> int:
        s = self._sub(obj)
        return s.days_left if s else 0

    def get_monthly_price(self, obj) -> str:
        s = self._sub(obj)
        return str(s.monthly_price) if s else "0"

    def get_last_seen_at(self, obj) -> datetime | None:
        s = self._sub(obj)
        return s.last_seen_at if s else None

    def get_last_activity_at(self, obj) -> datetime | None:
        return last_activity(obj)

    def get_inactive_days(self, obj) -> int | None:
        return inactive_days(obj)

    def get_sales_30d(self, obj) -> int:
        return obj.sales_30d or 0

    def get_revenue_30d(self, obj) -> str:
        return str(obj.revenue_30d or 0)

    def get_admin_note(self, obj) -> str:
        s = self._sub(obj)
        return s.admin_note if s else ""


class PaymentSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = SubscriptionPayment
        fields = ["id", "amount", "months", "period_start", "period_end", "method", "note",
                  "created_at", "created_by_name"]  # fmt: skip

    def get_created_by_name(self, obj) -> str:
        return obj.created_by.username if obj.created_by else ""


class ExtendSerializer(serializers.Serializer):
    months = serializers.IntegerField(min_value=1, max_value=24, default=1)
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, required=False,
                                      allow_null=True, min_value=0)  # fmt: skip
    method = serializers.ChoiceField(choices=[c for c, _ in SubscriptionPayment.METHOD_CHOICES],
                                     default="cash")  # fmt: skip
    note = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")


class AdminTenantUpdateSerializer(serializers.Serializer):
    is_active = serializers.BooleanField(required=False)
    admin_note = serializers.CharField(required=False, allow_blank=True)
    monthly_price = serializers.DecimalField(max_digits=14, decimal_places=2, required=False,
                                             min_value=0)  # fmt: skip
    trial_ends_at = serializers.DateTimeField(required=False)
