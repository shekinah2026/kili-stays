from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from core.google_auth import GoogleAuthView
from core.views import AuditLogListView, MeView, RegisterView

urlpatterns = [
    path("admin/", admin.site.urls),
    # Auth & Profile
    path("api/auth/register/", RegisterView.as_view(), name="auth-register"),
    path("api/auth/login/", TokenObtainPairView.as_view(), name="auth-login"),
    path("api/auth/refresh/", TokenRefreshView.as_view(), name="auth-refresh"),
    path("api/auth/me/", MeView.as_view(), name="auth-me"),
    path("api/auth/google/", GoogleAuthView.as_view(), name="auth-google"),
    # Audit Trail (Admin)
    path("api/audit-logs/", AuditLogListView.as_view(), name="audit-logs"),
    # Operational Workflow Modules
    path("api/properties/", include("properties.urls")),
    path("api/tenancies/", include("tenancies.urls")),
    path("api/billing/", include("billing.urls")),
    path("api/smart-access/", include("smart_access.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)