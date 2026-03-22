"""SaccoVault – Root URL Configuration"""
from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenRefreshView
from accounts.views import CustomTokenObtainPairView, LogoutView

urlpatterns = [
    path("admin/", admin.site.urls),

    # ── Auth ────────────────────────────────────────────────────────────────
    path("api/auth/login/",   CustomTokenObtainPairView.as_view(), name="token_obtain"),
    path("api/auth/refresh/", TokenRefreshView.as_view(),          name="token_refresh"),
    path("api/auth/logout/",  LogoutView.as_view(),                name="logout"),

    # ── Feature apps ────────────────────────────────────────────────────────
    path("api/accounts/",     include("accounts.urls")),
    path("api/transactions/", include("transactions.urls")),
    path("api/loans/",        include("loans.urls")),
    path("api/insurance/",    include("insurance.urls")),
    path("api/marketing/",    include("marketing.urls")),
    path("api/hr/",           include("hr.urls")),
    path("api/it/",           include("it.urls")),
    path("api/audit/",        include("audit.urls")),
]
