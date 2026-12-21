"""Platformadan oldin ochilgan do'konlarga ham obuna: ishga tushgan kundan 30 kun bepul."""

from datetime import timedelta

from django.conf import settings
from django.db import migrations
from django.utils import timezone


def forwards(apps, schema_editor):
    Tenant = apps.get_model("tenancy", "Tenant")
    Subscription = apps.get_model("saas", "Subscription")
    ends = timezone.now() + timedelta(days=settings.SAAS_TRIAL_DAYS)
    existing = set(Subscription.objects.values_list("tenant_id", flat=True))
    Subscription.objects.bulk_create(
        [
            Subscription(tenant_id=pk, trial_ends_at=ends, source="legacy",
                         monthly_price=settings.SAAS_MONTHLY_PRICE)
            for pk in Tenant.objects.exclude(pk__in=existing).values_list("pk", flat=True)
        ]
    )  # fmt: skip


class Migration(migrations.Migration):
    dependencies = [("saas", "0001_initial"), ("tenancy", "0001_initial")]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
