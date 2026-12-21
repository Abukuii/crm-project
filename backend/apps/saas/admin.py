from django.contrib import admin

from .models import AiReport, Subscription, SubscriptionPayment, TelegramLink, VerificationCode


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ["tenant", "status", "trial_ends_at", "paid_until", "monthly_price",
                    "last_seen_at", "source"]  # fmt: skip
    search_fields = ["tenant__name", "tenant__phone"]
    list_filter = ["source"]


@admin.register(SubscriptionPayment)
class SubscriptionPaymentAdmin(admin.ModelAdmin):
    list_display = ["tenant", "amount", "months", "period_end", "method", "created_at"]
    list_filter = ["method"]


@admin.register(TelegramLink)
class TelegramLinkAdmin(admin.ModelAdmin):
    list_display = ["user", "telegram_id", "telegram_username", "email_verified"]
    search_fields = ["user__username", "telegram_username"]


@admin.register(VerificationCode)
class VerificationCodeAdmin(admin.ModelAdmin):
    list_display = ["purpose", "phone", "email", "telegram_id", "created_at", "verified_at",
                    "used_at"]  # fmt: skip
    list_filter = ["purpose"]
    exclude = ["code_hash"]
    readonly_fields = ["token"]


@admin.register(AiReport)
class AiReportAdmin(admin.ModelAdmin):
    list_display = ["tenant", "user", "language", "model", "created_at"]
