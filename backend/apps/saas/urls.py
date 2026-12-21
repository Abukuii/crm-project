from django.urls import path

from . import admin_views as a
from . import views as v

urlpatterns = [
    path("contacts/", v.ContactsView.as_view(), name="saas-contacts"),
    path("signup/start/", v.SignupStartView.as_view(), name="saas-signup-start"),
    path("signup/verify/", v.SignupVerifyView.as_view(), name="saas-signup-verify"),
    path("signup/complete/", v.SignupCompleteView.as_view(), name="saas-signup-complete"),
    path("flow/<str:token>/", v.FlowStatusView.as_view(), name="saas-flow-status"),
    path("reset/start/", v.ResetStartView.as_view(), name="saas-reset-start"),
    path("reset/complete/", v.ResetCompleteView.as_view(), name="saas-reset-complete"),
    path("telegram/webhook/", v.TelegramWebhookView.as_view(), name="saas-telegram-webhook"),
    path("subscription/", v.MySubscriptionView.as_view(), name="saas-subscription"),
    path("email/start/", v.EmailStartView.as_view(), name="saas-email-start"),
    path("email/verify/", v.EmailVerifyView.as_view(), name="saas-email-verify"),
    path("ai/insights/", v.AiInsightsView.as_view(), name="saas-ai-insights"),
    # Platforma egasi paneli
    path("admin/auth/login/", a.AdminLoginView.as_view(), name="saas-admin-login"),
    path("admin/auth/refresh/", a.AdminRefreshView.as_view(), name="saas-admin-refresh"),
    path("admin/auth/logout/", a.AdminLogoutView.as_view(), name="saas-admin-logout"),
    path("admin/me/", a.AdminMeView.as_view(), name="saas-admin-me"),
    path("admin/overview/", a.AdminOverviewView.as_view(), name="saas-admin-overview"),
    path("admin/tenants/", a.AdminTenantListView.as_view(), name="saas-admin-tenants"),
    path("admin/tenants/<int:pk>/", a.AdminTenantDetailView.as_view(), name="saas-admin-tenant"),
    path("admin/tenants/<int:pk>/extend/", a.AdminExtendView.as_view(), name="saas-admin-extend"),
    path("admin/ai/", a.AdminAiView.as_view(), name="saas-admin-ai"),
]
