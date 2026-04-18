"""
API views for the ETPS system.

Endpoints:
  POST   /api/login/                  → Proxy login via StyleHR + issue JWT
  POST   /api/token/refresh/          → Refresh JWT token
  POST   /api/submit/                 → Create a new submission (authenticated)
  GET    /api/submissions/            → List submissions (admin: all, employee: own)
  GET    /api/submissions/<id>/       → Submission detail (owner or admin)
  GET    /api/my-submissions/         → Employee's own submissions
  GET    /api/employees/              → List employees (admin only)
  GET    /api/dashboard/summary/      → Overview stats (admin only)
  GET    /api/dashboard/departments/  → Department-wise breakdown (admin only)
  GET    /api/dashboard/challenges/   → Aggregated challenges (admin only)
  GET    /api/dashboard/themes/       → Grouped problem themes (admin only)
  GET    /api/dashboard/tracker/      → Submission tracker (admin only)
  GET    /api/actions/                → Action tracker items (admin only)
  POST   /api/actions/                → Create action item (admin only)
  PATCH  /api/actions/<id>/           → Update action status (admin only)
  GET    /api/export/submissions/     → CSV export (admin only)
  GET    /api/health/                 → Health check
"""
import csv
import logging
from datetime import timedelta

import requests as http_requests
from django.conf import settings
from django.contrib.auth import authenticate as django_authenticate
from django.core.cache import cache
from django.db import connection
from django.db.models import Count, Q, Prefetch
from django.http import HttpResponse
from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Employee, Submission, Challenge, Theme, ActionTracker
from .permissions import IsAuthenticated, IsAdmin, IsEmployee, IsOwnerOrAdmin
from .serializers import (
    SubmissionCreateSerializer,
    SubmissionListSerializer,
    SubmissionDetailSerializer,
    EmployeeSerializer,
    ActionTrackerSerializer,
)

logger = logging.getLogger(__name__)

STYLEHR_LOGIN_URL = "https://stylehr.in/api/login/"

# Cache key constants
CACHE_SUMMARY = "dashboard:summary"
CACHE_DEPARTMENTS = "dashboard:departments"
CACHE_THEMES = "dashboard:themes"
CACHE_TRACKER = "dashboard:tracker"
CACHE_TTL = 60  # seconds


class LoginRateThrottle(AnonRateThrottle):
    rate = "5/min"


# ── Authentication (StyleHR proxy + JWT) ───────────────────────────────────


def _build_emp_id(data):
    """Build employee ID from StyleHR response: {firm.abbreviation}-{employee_code}."""
    firm_abbr = ""
    if isinstance(data.get("store"), dict):
        firm = data["store"].get("firm", {})
        if isinstance(firm, dict):
            firm_abbr = firm.get("abbreviation", "")
    emp_code = data.get("employee_code", "")
    if firm_abbr and emp_code:
        return f"{firm_abbr}-{emp_code}"
    return str(data.get("employee_code", data.get("id", "")))


def _issue_jwt(employee):
    """Issue JWT tokens with employee claims embedded."""
    refresh = RefreshToken()
    # Set user_id so simplejwt considers the token valid
    refresh["user_id"] = employee.pk
    refresh["employee_id"] = employee.pk
    refresh["emp_id"] = employee.emp_id
    refresh["role"] = employee.role
    refresh["name"] = employee.name
    return {
        "access": str(refresh.access_token),
        "refresh": str(refresh),
    }


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([LoginRateThrottle])
def login(request):
    """
    POST /api/login/ — Authenticate user.

    1. Try StyleHR API first.
    2. If StyleHR fails, fall back to local Django auth (superusers/staff).

    Expects: { "email": "<Email or Emp ID>", "password": "<Password>" }
    Returns: { tokens: {access, refresh}, employee: {...}, role: "..." }
    """
    email = request.data.get("email", "").strip()
    password = request.data.get("password", "")

    if not email or not password:
        return Response(
            {"detail": "Email/Employee ID and password are required."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # ── Attempt 1: StyleHR API ──────────────────────────────────────────
    stylehr_success = False
    stylehr_data = None

    try:
        resp = http_requests.post(
            STYLEHR_LOGIN_URL,
            json={"email": email, "password": password},
            timeout=15,
        )
        if resp.status_code == 200:
            try:
                data = resp.json()
                if isinstance(data, dict):
                    stylehr_success = True
                    stylehr_data = data
            except ValueError:
                pass
    except http_requests.RequestException as exc:
        logger.warning("StyleHR login request failed: %s", exc)

    if stylehr_success and stylehr_data:
        # Build local employee ID and upsert Employee record
        emp_id = _build_emp_id(stylehr_data)
        emp_name = stylehr_data.get("username", stylehr_data.get("name", ""))
        emp_email = stylehr_data.get("email", "")

        employee, created = Employee.objects.update_or_create(
            emp_id=emp_id,
            defaults={
                "name": emp_name,
                "email": emp_email,
                "is_active": True,
            },
        )

        tokens = _issue_jwt(employee)

        return Response({
            "tokens": tokens,
            "employee": {
                "id": employee.pk,
                "emp_id": employee.emp_id,
                "name": employee.name,
                "department": employee.department,
                "designation": employee.designation,
                "role": employee.role,
                "email": employee.email,
            },
            "stylehr_profile": stylehr_data,
        }, status=status.HTTP_200_OK)

    # ── Attempt 2: Local Django auth (superuser / staff) ────────────────
    django_user = django_authenticate(request=request, username=email, password=password)
    if django_user is None:
        # Also try with email field
        from django.contrib.auth import get_user_model
        User = get_user_model()
        try:
            user_obj = User.objects.get(email=email)
            django_user = django_authenticate(request=request, username=user_obj.username, password=password)
        except User.DoesNotExist:
            pass

    if django_user is not None and django_user.is_active:
        # Upsert an Employee record for this Django user
        emp_id = f"ADMIN-{django_user.pk}"
        employee, created = Employee.objects.update_or_create(
            emp_id=emp_id,
            defaults={
                "name": django_user.get_full_name() or django_user.username,
                "email": django_user.email or "",
                "role": "admin" if (django_user.is_superuser or django_user.is_staff) else "employee",
                "is_active": True,
            },
        )

        tokens = _issue_jwt(employee)

        return Response({
            "tokens": tokens,
            "employee": {
                "id": employee.pk,
                "emp_id": employee.emp_id,
                "name": employee.name,
                "department": employee.department,
                "designation": employee.designation,
                "role": employee.role,
                "email": employee.email,
            },
            "stylehr_profile": None,
        }, status=status.HTTP_200_OK)

    # ── Both failed ─────────────────────────────────────────────────────
    return Response(
        {"detail": "Invalid username/password"},
        status=status.HTTP_401_UNAUTHORIZED,
    )


# ── Submission CRUD ─────────────────────────────────────────────────────────


@api_view(["POST"])
@permission_classes([IsEmployee])
def submit(request):
    """POST /api/submit/ — Create a new employee submission."""
    serializer = SubmissionCreateSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    submission = serializer.save()
    return Response(
        SubmissionDetailSerializer(submission).data,
        status=status.HTTP_201_CREATED,
    )


class SubmissionListView(generics.ListAPIView):
    """GET /api/submissions/ — admin sees all, employee sees own."""
    serializer_class = SubmissionListSerializer
    permission_classes = [IsEmployee]

    def get_queryset(self):
        qs = (
            Submission.objects.select_related("employee")
            .annotate(
                task_count=Count("tasks", distinct=True),
                challenge_count=Count("challenges", distinct=True),
            )
        )

        # Employee can only see their own submissions
        employee = getattr(self.request, "employee", None)
        if employee and employee.role != "admin":
            qs = qs.filter(employee=employee)

        dept = self.request.query_params.get("department")
        emp = self.request.query_params.get("employee")
        status_filter = self.request.query_params.get("status")
        search = self.request.query_params.get("search")

        if dept:
            qs = qs.filter(employee__department__icontains=dept)
        if emp:
            qs = qs.filter(
                Q(employee__name__icontains=emp) | Q(employee__emp_id__icontains=emp)
            )
        if status_filter:
            qs = qs.filter(status=status_filter)
        if search:
            qs = qs.filter(
                Q(employee__name__icontains=search)
                | Q(employee__emp_id__icontains=search)
                | Q(employee__department__icontains=search)
            )
        return qs


class SubmissionDetailView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/submissions/<id>/ — owner or admin."""
    queryset = Submission.objects.select_related("employee").prefetch_related(
        "tasks", "challenges__theme"
    )
    serializer_class = SubmissionDetailSerializer
    permission_classes = [IsOwnerOrAdmin]


class MySubmissionsView(generics.ListAPIView):
    """GET /api/my-submissions/ — employee's own submissions only."""
    serializer_class = SubmissionListSerializer
    permission_classes = [IsEmployee]

    def get_queryset(self):
        employee = getattr(self.request, "employee", None)
        if not employee:
            return Submission.objects.none()
        return (
            Submission.objects.filter(employee=employee)
            .select_related("employee")
            .annotate(
                task_count=Count("tasks", distinct=True),
                challenge_count=Count("challenges", distinct=True),
            )
        )


# ── Employee list ───────────────────────────────────────────────────────────


class EmployeeListView(generics.ListAPIView):
    serializer_class = EmployeeSerializer
    permission_classes = [IsAdmin]

    def get_queryset(self):
        qs = Employee.objects.filter(is_active=True)
        search = self.request.query_params.get("search")
        if search:
            qs = qs.filter(
                Q(name__icontains=search)
                | Q(emp_id__icontains=search)
                | Q(department__icontains=search)
            )
        return qs


# ── Dashboard endpoints (admin only, cached) ───────────────────────────────


@api_view(["GET"])
@permission_classes([IsAdmin])
def dashboard_summary(request):
    """GET /api/dashboard/summary/ — overview cards data."""
    cached = cache.get(CACHE_SUMMARY)
    if cached:
        return Response(cached)

    total_employees = Employee.objects.filter(is_active=True).count()
    employees_submitted = (
        Employee.objects.filter(is_active=True, submissions__isnull=False).distinct().count()
    )
    pending = total_employees - employees_submitted
    submitted_pct = round((employees_submitted / total_employees) * 100, 1) if total_employees else 0
    pending_pct = round(100 - submitted_pct, 1)

    total_submissions = Submission.objects.count()
    reviewed = Submission.objects.filter(status="reviewed").count()

    result = {
        "total_employees": total_employees,
        "employees_submitted": employees_submitted,
        "employees_pending": pending,
        "submitted_pct": submitted_pct,
        "pending_pct": pending_pct,
        "total_submissions": total_submissions,
        "reviewed_submissions": reviewed,
    }
    cache.set(CACHE_SUMMARY, result, CACHE_TTL)
    return Response(result)


@api_view(["GET"])
@permission_classes([IsAdmin])
def dashboard_departments(request):
    """GET /api/dashboard/departments/ — submission counts per department."""
    cached = cache.get(CACHE_DEPARTMENTS)
    if cached:
        return Response(cached)

    departments = (
        Employee.objects.filter(is_active=True)
        .values("department")
        .annotate(
            total_employees=Count("id"),
            submitted=Count("submissions", distinct=True),
        )
        .order_by("department")
    )
    result = []
    for d in departments:
        total = d["total_employees"]
        submitted = min(d["submitted"], total)
        result.append({
            "department": d["department"],
            "total_employees": total,
            "submitted": submitted,
            "pending": total - submitted,
            "submission_rate": round((submitted / total) * 100, 1) if total else 0,
        })
    cache.set(CACHE_DEPARTMENTS, result, CACHE_TTL)
    return Response(result)


@api_view(["GET"])
@permission_classes([IsAdmin])
def dashboard_challenges(request):
    """GET /api/dashboard/challenges/ — all challenges with theme info."""
    challenges = (
        Challenge.objects.select_related("theme", "submission__employee")
        .values(
            "id",
            "description",
            "theme__name",
            "submission__employee__name",
            "submission__employee__department",
            "created_at",
        )
        .order_by("-created_at")[:200]
    )
    return Response(list(challenges))


@api_view(["GET"])
@permission_classes([IsAdmin])
def dashboard_themes(request):
    """GET /api/dashboard/themes/ — problem themes grouped with counts."""
    cached = cache.get(CACHE_THEMES)
    if cached:
        return Response(cached)

    themes = list(
        Theme.objects.annotate(challenge_count=Count("challenges"))
        .values("id", "name", "challenge_count")
        .order_by("-challenge_count")
    )
    cache.set(CACHE_THEMES, themes, CACHE_TTL)
    return Response(themes)


@api_view(["GET"])
@permission_classes([IsAdmin])
def dashboard_tracker(request):
    """GET /api/dashboard/tracker/ — who submitted vs. who hasn't."""
    cache_key = CACHE_TRACKER
    dept_filter = request.query_params.get("department", "")
    search = request.query_params.get("search", "")

    # Use cache only for unfiltered requests
    if not dept_filter and not search:
        cached = cache.get(cache_key)
        if cached:
            return Response(cached)

    employees = (
        Employee.objects.filter(is_active=True)
        .prefetch_related(
            Prefetch(
                "submissions",
                queryset=Submission.objects.order_by("-submitted_at"),
            )
        )
    )

    if dept_filter:
        employees = employees.filter(department__icontains=dept_filter)
    if search:
        employees = employees.filter(
            Q(name__icontains=search) | Q(emp_id__icontains=search)
        )

    data = []
    for emp in employees:
        # Use prefetch cache — don't call .exists() which bypasses it
        subs = emp.submissions.all()
        latest = subs[0] if subs else None
        data.append({
            "emp_id": emp.emp_id,
            "name": emp.name,
            "department": emp.department,
            "designation": emp.designation,
            "location": emp.location,
            "has_submitted": bool(subs),
            "latest_submission_date": latest.submitted_at if latest else None,
            "latest_status": latest.status if latest else None,
        })

    if not dept_filter and not search:
        cache.set(cache_key, data, CACHE_TTL // 2)
    return Response(data)


# ── Action Tracker (admin only) ────────────────────────────────────────────


class ActionListCreateView(generics.ListCreateAPIView):
    queryset = ActionTracker.objects.select_related("challenge").all()
    serializer_class = ActionTrackerSerializer
    permission_classes = [IsAdmin]


class ActionUpdateView(generics.RetrieveUpdateAPIView):
    queryset = ActionTracker.objects.all()
    serializer_class = ActionTrackerSerializer
    permission_classes = [IsAdmin]


# ── CSV Export (admin only) ────────────────────────────────────────────────


@api_view(["GET"])
@permission_classes([IsAdmin])
def export_submissions_csv(request):
    """GET /api/export/submissions/ — download all submissions as CSV."""
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="etps_submissions.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "Submission ID", "Emp ID", "Name", "Department", "Designation",
        "Location", "Status", "Submitted At", "Tasks", "Challenges", "Themes",
    ])

    submissions = (
        Submission.objects.select_related("employee")
        .prefetch_related("tasks", "challenges__theme")
        .all()
    )

    for sub in submissions:
        tasks = " | ".join(t.description for t in sub.tasks.all())
        challenges = " | ".join(c.description for c in sub.challenges.all())
        themes = " | ".join(
            set(c.theme.name for c in sub.challenges.all() if c.theme)
        )
        writer.writerow([
            sub.id,
            sub.employee.emp_id,
            sub.employee.name,
            sub.employee.department,
            sub.employee.designation,
            sub.employee.location,
            sub.status,
            sub.submitted_at.strftime("%Y-%m-%d %H:%M"),
            tasks,
            challenges,
            themes,
        ])

    return response


# ── Health Check ───────────────────────────────────────────────────────────


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    """GET /api/health/ — system health status."""
    health = {"status": "healthy", "db": "ok", "cache": "ok"}

    # Check database
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except Exception as exc:
        health["db"] = f"error: {exc}"
        health["status"] = "degraded"

    # Check cache (Redis)
    try:
        cache.set("health_check", "ok", 10)
        val = cache.get("health_check")
        if val != "ok":
            health["cache"] = "error: read mismatch"
            health["status"] = "degraded"
    except Exception as exc:
        health["cache"] = f"error: {exc}"
        health["status"] = "degraded"

    status_code = 200 if health["status"] == "healthy" else 503
    return Response(health, status=status_code)
