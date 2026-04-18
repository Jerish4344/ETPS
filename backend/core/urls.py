"""URL routing for core API."""
from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from . import views

urlpatterns = [
    # Authentication
    path("login/", views.login, name="login"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),

    # Submission
    path("submit/", views.submit, name="submit"),
    path("submissions/", views.SubmissionListView.as_view(), name="submission-list"),
    path("submissions/<int:pk>/", views.SubmissionDetailView.as_view(), name="submission-detail"),
    path("my-submissions/", views.MySubmissionsView.as_view(), name="my-submissions"),

    # Employees
    path("employees/", views.EmployeeListView.as_view(), name="employee-list"),

    # Dashboard
    path("dashboard/summary/", views.dashboard_summary, name="dashboard-summary"),
    path("dashboard/departments/", views.dashboard_departments, name="dashboard-departments"),
    path("dashboard/challenges/", views.dashboard_challenges, name="dashboard-challenges"),
    path("dashboard/themes/", views.dashboard_themes, name="dashboard-themes"),
    path("dashboard/tracker/", views.dashboard_tracker, name="dashboard-tracker"),

    # Action tracker
    path("actions/", views.ActionListCreateView.as_view(), name="action-list"),
    path("actions/<int:pk>/", views.ActionUpdateView.as_view(), name="action-detail"),

    # Export
    path("export/submissions/", views.export_submissions_csv, name="export-csv"),

    # Health check
    path("health/", views.health_check, name="health-check"),
]
