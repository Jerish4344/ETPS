"""
Models for the Employee Tasks & Problem Statement Management System.

Relationships:
  Employee 1→N Submission
  Submission 1→N Task
  Submission 1→N Challenge
  Challenge N→1 Theme (auto-classified)
"""
from django.db import models


class Employee(models.Model):
    """Represents an employee in the retail organization."""

    ROLE_CHOICES = [
        ("employee", "Employee"),
        ("admin", "Admin"),
    ]

    emp_id = models.CharField(max_length=20, unique=True, db_index=True)
    name = models.CharField(max_length=150)
    department = models.CharField(max_length=100, db_index=True)
    section = models.CharField(max_length=100, blank=True, default="")
    designation = models.CharField(max_length=100)
    reports_to = models.CharField(max_length=150, blank=True, default="")
    location = models.CharField(max_length=100, blank=True, default="")
    functions = models.CharField(max_length=255, blank=True, default="")
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default="employee", db_index=True)
    is_active = models.BooleanField(default=True)
    email = models.EmailField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["role", "is_active"], name="idx_employee_role_active"),
        ]

    def __str__(self):
        return f"{self.emp_id} — {self.name}"

    @property
    def is_authenticated(self):
        """Required by DRF throttling when Employee is used as request.user."""
        return True


class Theme(models.Model):
    """Auto-classified problem theme derived from challenge text."""

    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, default="")
    keywords = models.TextField(
        help_text="Comma-separated keywords that map to this theme",
        blank=True,
        default="",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Submission(models.Model):
    """A single form submission by an employee."""

    STATUS_CHOICES = [
        ("submitted", "Submitted"),
        ("pending", "Pending"),
        ("reviewed", "Reviewed"),
    ]

    employee = models.ForeignKey(
        Employee, on_delete=models.CASCADE, related_name="submissions"
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="submitted", db_index=True)
    submitted_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True, default="")

    class Meta:
        ordering = ["-submitted_at"]
        indexes = [
            models.Index(fields=["employee", "-submitted_at"], name="idx_sub_emp_date"),
            models.Index(fields=["status", "-submitted_at"], name="idx_sub_status_date"),
        ]

    def __str__(self):
        return f"Submission #{self.pk} by {self.employee.name}"


class Task(models.Model):
    """A task listed by the employee in a submission."""

    submission = models.ForeignKey(
        Submission, on_delete=models.CASCADE, related_name="tasks"
    )
    description = models.TextField()
    priority = models.CharField(
        max_length=20,
        choices=[("low", "Low"), ("medium", "Medium"), ("high", "High")],
        default="medium",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.description[:60]


class Challenge(models.Model):
    """A challenge / problem statement raised in a submission."""

    submission = models.ForeignKey(
        Submission, on_delete=models.CASCADE, related_name="challenges"
    )
    description = models.TextField()
    theme = models.ForeignKey(
        Theme,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="challenges",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.description[:60]


class ActionTracker(models.Model):
    """Tracks action items raised from challenges — Problem → Owner → Status."""

    STATUS_CHOICES = [
        ("open", "Open"),
        ("in_progress", "In Progress"),
        ("resolved", "Resolved"),
        ("closed", "Closed"),
    ]

    challenge = models.ForeignKey(
        Challenge, on_delete=models.CASCADE, related_name="actions"
    )
    problem_summary = models.CharField(max_length=255)
    owner = models.CharField(max_length=150)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="open", db_index=True)
    due_date = models.DateField(null=True, blank=True)
    remarks = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "-created_at"], name="idx_action_status_date"),
        ]

    def __str__(self):
        return f"{self.problem_summary[:40]} → {self.owner}"
