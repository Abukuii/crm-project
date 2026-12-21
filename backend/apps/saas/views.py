"""Ommaviy API: ro'yxatdan o'tish, parolni tiklash, Telegram webhook, obuna, email, AI tahlil."""

import hmac
import logging
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.auth_views import _issue_tokens, _set_refresh_cookie
from apps.accounts.serializers import AuthResponseSerializer, MeSerializer
from apps.core.exceptions import DomainError
from apps.core.permissions import HasPerm, IsTenantMember

from . import ai, bot, metrics, services
from .models import AiReport, Subscription, TelegramLink, VerificationCode
from .serializers import (
    AiResultSerializer,
    CodeSerializer,
    ContactsSerializer,
    EmailCodeSerializer,
    EmailStartSerializer,
    FlowSerializer,
    FlowStatusSerializer,
    MySubscriptionSerializer,
    ResetCompleteSerializer,
    ResetStartSerializer,
    SignupCompleteSerializer,
    SignupStartSerializer,
    contacts,
)

logger = logging.getLogger(__name__)


def _ip(request) -> str | None:
    fwd = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return fwd.split(",")[0].strip() if fwd else request.META.get("REMOTE_ADDR")


def _flow_payload(vc: VerificationCode) -> dict:
    return {
        "token": vc.token,
        "telegram_url": services.bot_url(vc.token),
        "expires_at": vc.expires_at,
    }


def _masked(phone: str) -> str:
    return f"+{phone[:5]}***{phone[-2:]}" if len(phone) > 7 else ""


class _Public(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "signup"


@extend_schema(request=SignupStartSerializer, responses=FlowSerializer)
class SignupStartView(_Public):
    def post(self, request):
        s = SignupStartSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        vc = services.start_signup(**s.validated_data, ip=_ip(request))
        return Response(_flow_payload(vc), status=status.HTTP_201_CREATED)


@extend_schema(responses=FlowStatusSerializer)
class FlowStatusView(APIView):
    """Sayt shu manzilni har 2-3 soniyada so'raydi: bot kod yubordimi?"""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, token: str):
        vc = VerificationCode.objects.filter(
            token=token, purpose__in=[VerificationCode.SIGNUP, VerificationCode.RESET]
        ).first()
        if vc is None:
            raise DomainError("Topilmadi", code="not_found", status_code=status.HTTP_404_NOT_FOUND)
        return Response({"stage": vc.stage, "phone": _masked(vc.phone)})


@extend_schema(request=CodeSerializer, responses=FlowStatusSerializer)
class SignupVerifyView(_Public):
    throttle_scope = "code"

    def post(self, request):
        s = CodeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        vc = services._flow(s.validated_data["token"], VerificationCode.SIGNUP)
        if not vc.verified_at:
            services.check_code(vc, s.validated_data["code"])
        return Response({"stage": vc.stage, "phone": _masked(vc.phone)})


@extend_schema(request=SignupCompleteSerializer, responses=AuthResponseSerializer)
class SignupCompleteView(_Public):
    def post(self, request):
        s = SignupCompleteSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        owner = services.complete_signup(**s.validated_data)
        access, refresh = _issue_tokens(owner)
        response = Response({"access": access, "user": MeSerializer(owner).data},
                            status=status.HTTP_201_CREATED)  # fmt: skip
        _set_refresh_cookie(response, refresh)
        return response


@extend_schema(request=ResetStartSerializer, responses=FlowSerializer)
class ResetStartView(_Public):
    def post(self, request):
        s = ResetStartSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        vc = services.start_reset(**s.validated_data, ip=_ip(request))
        return Response(_flow_payload(vc), status=status.HTTP_201_CREATED)


@extend_schema(request=ResetCompleteSerializer, responses={204: OpenApiResponse(description="OK")})
class ResetCompleteView(_Public):
    throttle_scope = "code"

    def post(self, request):
        s = ResetCompleteSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        services.complete_reset(token=s.validated_data["token"],
                                code=s.validated_data.get("code", ""),
                                password=s.validated_data["password"])  # fmt: skip
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(exclude=True)
class TelegramWebhookView(APIView):
    """Telegram yangilanishlari. Faqat maxfiy sarlavha to'g'ri bo'lsa qabul qilinadi."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        secret = settings.TELEGRAM_WEBHOOK_SECRET
        got = request.META.get("HTTP_X_TELEGRAM_BOT_API_SECRET_TOKEN", "")
        if not secret or not hmac.compare_digest(secret, got):
            return Response(status=status.HTTP_403_FORBIDDEN)
        try:
            bot.handle_update(request.data if isinstance(request.data, dict) else {})
        except Exception:  # Telegram qayta-qayta yubormasligi uchun har doim 200
            logger.exception("Telegram webhook xatosi")
        return Response({"ok": True})


# ── Do'kon foydalanuvchisi uchun ────────────────────────────────────────────


def my_subscription(user) -> dict:
    sub = Subscription.objects.select_related("tenant").get(tenant_id=user.tenant_id)
    link = TelegramLink.objects.filter(user=user).first()
    return {
        "status": sub.status,
        "status_label": Subscription.STATUS_LABELS[sub.status],
        "trial_ends_at": sub.trial_ends_at,
        "paid_until": sub.paid_until,
        "ends_at": sub.ends_at,
        "days_left": sub.days_left,
        "read_only": sub.is_read_only,
        "monthly_price": sub.monthly_price,
        "email": user.email,
        "email_verified": bool(link and link.email_verified and user.email),
        "telegram_linked": link is not None,
        "ai_enabled": ai.is_configured(),
        "contacts": contacts(),
    }


@extend_schema(responses=MySubscriptionSerializer)
class MySubscriptionView(APIView):
    permission_classes = [IsAuthenticated, IsTenantMember]
    allow_read_only_tenant = True

    def get(self, request):
        return Response(my_subscription(request.user))


@extend_schema(responses=ContactsSerializer)
class ContactsView(APIView):
    """Login sahifasi uchun platforma egasining kontaktlari."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response(contacts())


@extend_schema(request=EmailStartSerializer, responses={204: OpenApiResponse(description="OK")})
class EmailStartView(APIView):
    permission_classes = [IsAuthenticated, IsTenantMember]
    allow_read_only_tenant = True

    def post(self, request):
        s = EmailStartSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        services.start_email(user=request.user, email=s.validated_data["email"])
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(request=EmailCodeSerializer, responses=MySubscriptionSerializer)
class EmailVerifyView(APIView):
    permission_classes = [IsAuthenticated, IsTenantMember]
    allow_read_only_tenant = True

    def post(self, request):
        s = EmailCodeSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        services.verify_email(user=request.user, code=s.validated_data["code"])
        return Response(my_subscription(request.user))


def _ai_result(report: AiReport, cached: bool) -> dict:
    return {**report.result, "created_at": report.created_at, "cached": cached}


@extend_schema(responses=AiResultSerializer)
class AiInsightsView(APIView):
    """GET — oxirgi tahlil (bo'lsa), POST — yangi tahlil (kuniga cheklangan)."""

    permission_classes = [IsAuthenticated, IsTenantMember, HasPerm]
    allow_read_only_tenant = True

    def get_required_perm(self, request):
        return "reports.view"

    def get(self, request):
        report = AiReport.objects.filter(tenant_id=request.user.tenant_id).first()
        if report is None:
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response(_ai_result(report, cached=True))

    @extend_schema(request=None, responses=AiResultSerializer)
    def post(self, request):
        tenant = request.user.tenant
        since = timezone.now() - timedelta(hours=24)
        used = AiReport.objects.filter(tenant=tenant, created_at__gte=since).count()
        if used >= settings.AI_DAILY_LIMIT:
            raise DomainError(
                "Bugungi AI tahlil limiti tugadi. Ertaga qayta urinib ko'ring",
                code="ai_limit",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        lang = request.user.language or "uz"
        data = metrics.tenant_metrics(tenant)
        if not request.user.has_perm_code("cost.view"):
            for key in ("last_30_days", "previous_30_days"):
                data[key].pop("gross_profit", None)
            for row in data["top_products"]:
                row.pop("profit", None)
        result = ai.ask(ai.TENANT_PROMPT, data, lang)
        report = AiReport.objects.create(tenant=tenant, user=request.user, language=lang,
                                         result=result, model=settings.AI_MODEL)  # fmt: skip
        return Response(_ai_result(report, cached=False))
