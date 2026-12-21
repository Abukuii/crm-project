"""Platforma egasi paneli (savdolarim.uz/admin) uchun API. Faqat superuser."""

from django.conf import settings
from django.contrib.auth import authenticate
from django.db.models import Q
from django.utils import timezone
from drf_spectacular.utils import (
    OpenApiParameter,
    OpenApiResponse,
    extend_schema,
    inline_serializer,
)
from rest_framework import serializers, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core import audit
from apps.core.exceptions import DomainError
from apps.tenancy.models import Tenant

from . import ai, metrics, services
from .models import AiReport, Subscription, SubscriptionPayment
from .permissions import IsPlatformAdmin
from .serializers import (
    AdminLoginSerializer,
    AdminTenantSerializer,
    AdminTenantUpdateSerializer,
    AiResultSerializer,
    ExtendSerializer,
    PaymentSerializer,
)

COOKIE = {"name": "crm_admin_refresh", "path": "/api/v1/saas/admin/auth/"}

AdminMe = inline_serializer("AdminMe", {"id": serializers.IntegerField(),
                                        "username": serializers.CharField(),
                                        "name": serializers.CharField()})  # fmt: skip
AdminAuth = inline_serializer("AdminAuth", {"access": serializers.CharField(), "user": AdminMe})


def _me(user) -> dict:
    return {"id": user.pk, "username": user.username, "name": user.get_full_name() or user.username}


def _set_cookie(response, refresh: str) -> None:
    response.set_cookie(
        COOKIE["name"],
        refresh,
        max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
        path=COOKIE["path"],
        secure=settings.JWT_REFRESH_COOKIE["secure"],
        httponly=True,
        samesite="Strict",
    )


def _clear_cookie(response) -> None:
    response.delete_cookie(COOKIE["name"], path=COOKIE["path"], samesite="Strict")


def _unauthorized(message="Sessiya tugagan"):
    response = Response({"error": {"code": "session_expired", "message": message, "details": None}},
                        status=status.HTTP_401_UNAUTHORIZED)  # fmt: skip
    _clear_cookie(response)
    return response


@extend_schema(request=AdminLoginSerializer, responses=AdminAuth)
class AdminLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        s = AdminLoginSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        user = authenticate(request, **s.validated_data)
        if user is None or not user.is_active or not user.is_superuser:
            raise DomainError("Login yoki parol noto'g'ri", code="invalid_credentials",
                              status_code=status.HTTP_401_UNAUTHORIZED)  # fmt: skip
        refresh = RefreshToken.for_user(user)
        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])
        audit.record(action="admin.login", entity="user", entity_id=user.pk, user=user,
                     request=request)  # fmt: skip
        response = Response({"access": str(refresh.access_token), "user": _me(user)})
        _set_cookie(response, str(refresh))
        return response


@extend_schema(
    request=None, responses=inline_serializer("AdminAccess", {"access": serializers.CharField()})
)
class AdminRefreshView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        token = request.COOKIES.get(COOKIE["name"])
        if not token:
            return _unauthorized("Sessiya topilmadi")
        try:
            user_id = RefreshToken(token).payload.get("user_id")
        except TokenError:
            return _unauthorized()
        from django.contrib.auth import get_user_model

        if (
            not get_user_model()
            .objects.filter(pk=user_id, is_active=True, is_superuser=True)
            .exists()
        ):
            return _unauthorized()
        s = TokenRefreshSerializer(data={"refresh": token})
        try:
            s.is_valid(raise_exception=True)
        except (TokenError, serializers.ValidationError, Exception):
            return _unauthorized()
        response = Response({"access": s.validated_data["access"]})
        if "refresh" in s.validated_data:
            _set_cookie(response, s.validated_data["refresh"])
        return response


@extend_schema(request=None, responses={204: OpenApiResponse(description="Chiqildi")})
class AdminLogoutView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        token = request.COOKIES.get(COOKIE["name"])
        if token:
            try:
                RefreshToken(token).blacklist()
            except TokenError:
                pass
        response = Response(status=status.HTTP_204_NO_CONTENT)
        _clear_cookie(response)
        return response


class _Admin(APIView):
    permission_classes = [IsAuthenticated, IsPlatformAdmin]


@extend_schema(responses=AdminMe)
class AdminMeView(_Admin):
    def get(self, request):
        return Response(_me(request.user))


@extend_schema(responses=inline_serializer("AdminOverview", {
    "total": serializers.IntegerField(),
    "by_status": serializers.DictField(child=serializers.IntegerField()),
    "mrr": serializers.DecimalField(max_digits=16, decimal_places=2),
    "paid_this_month": serializers.DecimalField(max_digits=16, decimal_places=2),
    "active_7d": serializers.IntegerField(),
    "inactive_14d": serializers.IntegerField(),
    "signups_30d": serializers.ListField(child=serializers.DictField()),
    "expiring_7d": serializers.ListField(child=serializers.DictField()),
}))  # fmt: skip
class AdminOverviewView(_Admin):
    def get(self, request):
        return Response(metrics.admin_overview())


@extend_schema(
    parameters=[
        OpenApiParameter("search", str),
        OpenApiParameter("status", str, enum=["trial", "active", "expired", "blocked"]),
        OpenApiParameter("activity", str, enum=["active", "inactive"]),
    ],
    responses=AdminTenantSerializer(many=True),
)
class AdminTenantListView(_Admin):
    def get(self, request):
        qs = metrics.tenants_queryset().order_by("-created_at")
        search = (request.query_params.get("search") or "").strip()
        if search:
            digits = services.normalize_phone(search) if services.looks_like_phone(search) else ""
            cond = (
                Q(name__icontains=search)
                | Q(phone__icontains=search)
                | Q(users__username__icontains=search)
                | Q(users__first_name__icontains=search)
            )
            if digits:
                cond |= Q(users__username__contains=digits)
            qs = qs.filter(cond).distinct()
        rows = list(qs)
        st = request.query_params.get("status")
        if st:
            rows = [
                t for t in rows if getattr(t, "subscription", None) and t.subscription.status == st
            ]
        activity = request.query_params.get("activity")
        if activity == "active":
            rows = [t for t in rows if (d := metrics.inactive_days(t)) is not None and d < 7]
        elif activity == "inactive":
            rows = [t for t in rows if (d := metrics.inactive_days(t)) is None or d >= 7]
        return Response(AdminTenantSerializer(rows, many=True, context={}).data)


def _tenant(pk: int) -> Tenant:
    t = metrics.tenants_queryset().filter(pk=pk).first()
    if t is None:
        raise DomainError("Topilmadi", code="not_found", status_code=status.HTTP_404_NOT_FOUND)
    return t


TenantDetail = inline_serializer("AdminTenantDetail", {
    "tenant": AdminTenantSerializer(),
    "payments": PaymentSerializer(many=True),
})  # fmt: skip


@extend_schema(responses=TenantDetail)
class AdminTenantDetailView(_Admin):
    def _payload(self, pk):
        t = _tenant(pk)
        return {
            "tenant": AdminTenantSerializer(t, context={}).data,
            "payments": PaymentSerializer(
                SubscriptionPayment.objects.filter(tenant_id=pk).select_related("created_by"),
                many=True,
            ).data,
        }

    def get(self, request, pk: int):
        return Response(self._payload(pk))

    @extend_schema(request=AdminTenantUpdateSerializer, responses=TenantDetail)
    def patch(self, request, pk: int):
        t = _tenant(pk)
        s = AdminTenantUpdateSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        data = s.validated_data
        if "is_active" in data:
            t.is_active = data["is_active"]
            t.save(update_fields=["is_active", "updated_at"])
        sub = Subscription.objects.get(tenant=t)
        fields = [f for f in ("admin_note", "monthly_price", "trial_ends_at") if f in data]
        for f in fields:
            setattr(sub, f, data[f])
        if fields:
            sub.save(update_fields=[*fields, "updated_at"])
        audit.record(action="admin.tenant_update", entity="tenant", entity_id=t.pk, tenant=t,
                     user=request.user, after={k: str(v) for k, v in data.items()})  # fmt: skip
        return Response(self._payload(pk))


@extend_schema(request=ExtendSerializer, responses=TenantDetail)
class AdminExtendView(AdminTenantDetailView):
    def get(self, request, pk: int):  # faqat POST
        return Response(status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def post(self, request, pk: int):
        t = _tenant(pk)
        s = ExtendSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        services.extend_subscription(tenant=t, by=request.user, **s.validated_data)
        return Response(self._payload(pk))


@extend_schema(responses=AiResultSerializer)
class AdminAiView(_Admin):
    def get(self, request):
        report = AiReport.objects.filter(tenant=None).first()
        if report is None:
            return Response(status=status.HTTP_204_NO_CONTENT)
        return Response({**report.result, "created_at": report.created_at, "cached": True})

    @extend_schema(request=None, responses=AiResultSerializer)
    def post(self, request):
        result = ai.ask(ai.ADMIN_PROMPT, {"accounts": metrics.admin_ai_metrics()}, "uz")
        report = AiReport.objects.create(tenant=None, user=request.user, result=result,
                                         model=settings.AI_MODEL)  # fmt: skip
        return Response({**result, "created_at": report.created_at, "cached": False})
