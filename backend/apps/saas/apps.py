from django.apps import AppConfig


class SaasConfig(AppConfig):
    name = "apps.saas"
    label = "saas"
    verbose_name = "Platforma: obuna va ro'yxatdan o'tish"

    def ready(self):
        from . import signals  # noqa: F401
