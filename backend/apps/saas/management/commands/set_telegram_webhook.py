"""Platforma botiga webhook o'rnatadi: python manage.py set_telegram_webhook"""

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.saas import bot


class Command(BaseCommand):
    help = "Telegram botga https://<APP_DOMAIN>/api/v1/saas/telegram/webhook/ manzilini o'rnatadi"

    def add_arguments(self, parser):
        parser.add_argument("--delete", action="store_true", help="Webhook'ni o'chirish")

    def handle(self, *args, **opts):
        if not settings.TELEGRAM_BOT_TOKEN:
            raise CommandError("TELEGRAM_BOT_TOKEN bo'sh")
        if opts["delete"]:
            self.stdout.write(str(bot.call("deleteWebhook", {})))
            return
        if not settings.TELEGRAM_WEBHOOK_SECRET:
            raise CommandError("TELEGRAM_WEBHOOK_SECRET bo'sh (masalan: openssl rand -hex 32)")
        url = f"https://{settings.APP_DOMAIN}/api/v1/saas/telegram/webhook/"
        res = bot.call("setWebhook", {"url": url, "secret_token": settings.TELEGRAM_WEBHOOK_SECRET,
                                      "allowed_updates": ["message"]})  # fmt: skip
        self.stdout.write(f"{url}\n{res}")
        me = bot.call("getMe", {}) or {}
        username = (me.get("result") or {}).get("username")
        if username and username != settings.TELEGRAM_BOT_USERNAME.lstrip("@"):
            self.stdout.write(self.style.WARNING(
                f"Diqqat: bot nomi @{username}, .env dagi TELEGRAM_BOT_USERNAME esa "
                f"'{settings.TELEGRAM_BOT_USERNAME}'"
            ))  # fmt: skip
