"""Root URL configuration for ETPS project."""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("core.urls")),

    # Frontend pages served by Django
    path("", TemplateView.as_view(template_name="login.html"), name="login-page"),
    path("form/", TemplateView.as_view(template_name="index.html"), name="form-page"),
    path("dashboard/", TemplateView.as_view(template_name="dashboard.html"), name="dashboard-page"),
    path("my-report/", TemplateView.as_view(template_name="my-report.html"), name="my-report-page"),
]

# Serve frontend static files (JS, CSS) in development
if settings.DEBUG:
    urlpatterns += static("/js/", document_root=settings.FRONTEND_DIR / "js")
    urlpatterns += static("/css/", document_root=settings.FRONTEND_DIR / "css")
