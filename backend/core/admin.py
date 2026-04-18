"""Django admin configuration for ETPS models."""
from django.contrib import admin
from .models import Employee, Submission, Task, Challenge, Theme, ActionTracker


class TaskInline(admin.TabularInline):
    model = Task
    extra = 0


class ChallengeInline(admin.TabularInline):
    model = Challenge
    extra = 0


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("emp_id", "name", "department", "designation", "location", "role", "is_active")
    search_fields = ("emp_id", "name", "department", "email")
    list_filter = ("department", "location", "role", "is_active")


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ("id", "employee", "status", "submitted_at")
    list_filter = ("status", "submitted_at")
    search_fields = ("employee__name", "employee__emp_id")
    inlines = [TaskInline, ChallengeInline]


@admin.register(Theme)
class ThemeAdmin(admin.ModelAdmin):
    list_display = ("name", "description")


@admin.register(ActionTracker)
class ActionTrackerAdmin(admin.ModelAdmin):
    list_display = ("problem_summary", "owner", "status", "due_date")
    list_filter = ("status",)
    search_fields = ("problem_summary", "owner")


admin.site.register(Task)
admin.site.register(Challenge)
