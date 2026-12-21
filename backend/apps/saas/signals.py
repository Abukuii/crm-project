from datetime import timedelta

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils import timezone

from apps.tenancy.models import Tenant

from .models import Subscription


@receiver(post_save, sender=Tenant)
def create_subscription(sender, instance: Tenant, created: bool, raw: bool = False, **kwargs):
    """Har bir yangi do'kon avtomatik ravishda bepul sinov bilan boshlanadi."""
    if created and not raw:
        Subscription.objects.get_or_create(
            tenant=instance,
            defaults={
                "trial_ends_at": timezone.now() + timedelta(days=settings.SAAS_TRIAL_DAYS),
                "monthly_price": settings.SAAS_MONTHLY_PRICE,
            },
        )
