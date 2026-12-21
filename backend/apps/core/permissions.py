from rest_framework import status
from rest_framework.permissions import SAFE_METHODS, BasePermission

from .exceptions import DomainError


def _subscription_expired(tenant) -> bool:
    try:
        sub = tenant.subscription  # apps.saas — tenant yaratilganda signal orqali ochiladi
    except Exception:  # obuna yo'q (masalan, eski ma'lumot) — cheklov qo'llanmaydi
        return False
    return sub.is_read_only


class IsTenantMember(BasePermission):
    """Faqat faol tenant'ga biriktirilgan faol foydalanuvchi.

    Obuna muddati tugagan do'kon faqat o'qish rejimida: ko'rish va eksport mumkin, yozish yo'q.
    View'da ``allow_read_only_tenant = True`` bo'lsa yozishga ham ruxsat (profil, to'lov va h.k.).
    """

    def has_permission(self, request, view) -> bool:
        user = request.user
        if not (user and user.is_authenticated and user.is_active):
            return False
        tenant = getattr(user, "tenant", None)
        if tenant is None or not tenant.is_active:
            return False
        if (
            request.method not in SAFE_METHODS
            and not getattr(view, "allow_read_only_tenant", False)
            and _subscription_expired(tenant)
        ):
            raise DomainError(
                "Obuna muddati tugagan. Ma'lumotlar saqlanadi, lekin yangi amal kiritish uchun "
                "obunani uzaytiring",
                code="subscription_expired",
                status_code=status.HTTP_402_PAYMENT_REQUIRED,
            )
        return True


class HasPerm(BasePermission):
    """View'dagi ``get_required_perm`` qaytargan ruxsat kodini tekshiradi.

    Yozish amali uchun ruxsat ko'rsatilmagan bo'lsa — rad etiladi (default deny).
    """

    def has_permission(self, request, view) -> bool:
        getter = getattr(view, "get_required_perm", None)
        if getter is None:
            return request.method in SAFE_METHODS
        code = getter(request)
        if code is None:
            return request.method in SAFE_METHODS
        return request.user.has_perm_code(code)
