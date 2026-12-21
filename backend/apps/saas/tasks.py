import logging
from datetime import timedelta

from celery import shared_task
from django.utils import timezone

from .models import Subscription

logger = logging.getLogger(__name__)

REMINDERS = {
    "uz": {
        "soon": "⏳ <b>{shop}</b>: obuna muddati {days} kundan keyin ({date}) tugaydi.\n"
        "Oylik to'lov — {price} so'm. To'lov uchun bog'laning: {contacts}",
        "expired": "⚠️ <b>{shop}</b>: obuna muddati tugadi. Ma'lumotlaringiz saqlanadi, lekin "
        "yangi savdo kiritib bo'lmaydi.\nTo'lov uchun bog'laning: {contacts}",
    },
    "ru": {
        "soon": "⏳ <b>{shop}</b>: подписка заканчивается через {days} дн. ({date}).\n"
        "Ежемесячная оплата — {price} сум. Для оплаты свяжитесь: {contacts}",
        "expired": "⚠️ <b>{shop}</b>: подписка закончилась. Данные сохранены, но новые продажи "
        "вводить нельзя.\nДля оплаты свяжитесь: {contacts}",
    },
    "en": {
        "soon": "⏳ <b>{shop}</b>: your subscription ends in {days} day(s) ({date}).\n"
        "Monthly fee — {price} so'm. To pay, contact: {contacts}",
        "expired": "⚠️ <b>{shop}</b>: your subscription has ended. Your data is kept, but new sales "
        "cannot be entered.\nTo pay, contact: {contacts}",
    },
}


def _contacts() -> str:
    from django.conf import settings

    parts = [settings.SAAS_CONTACT_TELEGRAM, settings.SAAS_CONTACT_PHONE]
    return ", ".join(p for p in parts if p)


@shared_task(ignore_result=True)
def send_subscription_reminders() -> int:
    """Har kuni: tugashiga 3 va 1 kun qolganda hamda tugagan kuni egasiga Telegram xabari."""
    from . import bot

    now = timezone.now()
    sent = 0
    subs = Subscription.objects.select_related("tenant").filter(
        tenant__is_active=True, owner_telegram_id__isnull=False
    )
    for sub in subs:
        ends = sub.ends_at
        if ends < now - timedelta(days=1):
            continue  # allaqachon eslatilgan / eski
        days = sub.days_left
        if sub.status == Subscription.EXPIRED:
            kind = "expired"
        elif days in (3, 1):
            kind = "soon"
        else:
            continue
        key = f"{kind}{days}:{timezone.localtime(ends):%Y-%m-%d}"
        if sub.last_reminder == key:
            continue
        owner = sub.tenant.users.order_by("id").first()
        lang = owner.language if owner and owner.language in REMINDERS else "uz"
        bot.send(
            sub.owner_telegram_id,
            REMINDERS[lang][kind].format(
                shop=sub.tenant.name,
                days=days,
                date=f"{timezone.localtime(ends):%d.%m.%Y}",
                price=f"{sub.monthly_price:,.0f}".replace(",", " "),
                contacts=_contacts(),
            ),
        )
        sub.last_reminder = key
        sub.save(update_fields=["last_reminder", "updated_at"])
        sent += 1
    return sent
