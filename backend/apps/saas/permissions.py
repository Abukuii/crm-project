from rest_framework.permissions import BasePermission


class IsPlatformAdmin(BasePermission):
    """Faqat platforma egasi (superuser). Do'kon egalari bu yerga kira olmaydi."""

    def has_permission(self, request, view) -> bool:
        user = request.user
        return bool(user and user.is_authenticated and user.is_active and user.is_superuser)
