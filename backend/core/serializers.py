"""Serializers for the ETPS core API."""
from rest_framework import serializers
from .models import Employee, Submission, Task, Challenge, Theme, ActionTracker
from .classifier import classify_challenge


# ── Read-only / nested serializers ──────────────────────────────────────────

class ThemeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Theme
        fields = ["id", "name", "description"]


class TaskSerializer(serializers.ModelSerializer):
    class Meta:
        model = Task
        fields = ["id", "description", "priority", "created_at"]


class ChallengeSerializer(serializers.ModelSerializer):
    theme = ThemeSerializer(read_only=True)

    class Meta:
        model = Challenge
        fields = ["id", "description", "theme", "created_at"]


class EmployeeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = [
            "id", "emp_id", "name", "department", "section",
            "designation", "reports_to", "location", "functions",
            "role", "is_active", "email", "created_at",
        ]


class SubmissionListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for listing submissions."""
    employee_name = serializers.CharField(source="employee.name", read_only=True)
    employee_emp_id = serializers.CharField(source="employee.emp_id", read_only=True)
    department = serializers.CharField(source="employee.department", read_only=True)
    # Use annotated fields from queryset (avoids N+1)
    task_count = serializers.IntegerField(read_only=True)
    challenge_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Submission
        fields = [
            "id", "employee_name", "employee_emp_id", "department",
            "status", "submitted_at", "task_count", "challenge_count",
        ]


class SubmissionDetailSerializer(serializers.ModelSerializer):
    """Full detail serializer including nested tasks and challenges."""
    employee = EmployeeSerializer(read_only=True)
    tasks = TaskSerializer(many=True, read_only=True)
    challenges = ChallengeSerializer(many=True, read_only=True)

    class Meta:
        model = Submission
        fields = [
            "id", "employee", "status", "submitted_at", "updated_at",
            "notes", "tasks", "challenges",
        ]


class ActionTrackerSerializer(serializers.ModelSerializer):
    challenge_description = serializers.CharField(
        source="challenge.description", read_only=True
    )

    class Meta:
        model = ActionTracker
        fields = [
            "id", "challenge", "challenge_description", "problem_summary",
            "owner", "status", "due_date", "remarks", "created_at", "updated_at",
        ]


# ── Write serializers ──────────────────────────────────────────────────────

class TaskInputSerializer(serializers.Serializer):
    description = serializers.CharField()
    priority = serializers.ChoiceField(
        choices=["low", "medium", "high"], default="medium"
    )


class ChallengeInputSerializer(serializers.Serializer):
    description = serializers.CharField()


class SubmissionCreateSerializer(serializers.Serializer):
    """
    Accepts a full submission payload:
      - employee info (creates or updates employee)
      - list of tasks
      - list of challenges (auto-classified into themes)
    """
    # Employee fields
    emp_id = serializers.CharField(max_length=20)
    name = serializers.CharField(max_length=150)
    department = serializers.CharField(max_length=100)
    section = serializers.CharField(max_length=100, required=False, default="")
    designation = serializers.CharField(max_length=100)
    reports_to = serializers.CharField(max_length=150, required=False, default="")
    location = serializers.CharField(max_length=100, required=False, default="")
    functions = serializers.CharField(max_length=255, required=False, default="")

    # Nested items
    tasks = TaskInputSerializer(many=True, min_length=1)
    challenges = ChallengeInputSerializer(many=True, min_length=1)

    def create(self, validated_data):
        tasks_data = validated_data.pop("tasks")
        challenges_data = validated_data.pop("challenges")

        # Upsert employee by emp_id
        employee, _ = Employee.objects.update_or_create(
            emp_id=validated_data["emp_id"],
            defaults={
                "name": validated_data["name"],
                "department": validated_data["department"],
                "section": validated_data.get("section", ""),
                "designation": validated_data["designation"],
                "reports_to": validated_data.get("reports_to", ""),
                "location": validated_data.get("location", ""),
                "functions": validated_data.get("functions", ""),
            },
        )

        # Create submission
        submission = Submission.objects.create(employee=employee, status="submitted")

        # Bulk-create tasks
        Task.objects.bulk_create([
            Task(submission=submission, **t) for t in tasks_data
        ])

        # Classify challenges and bulk-create
        theme_names = set()
        for ch in challenges_data:
            theme_names.add(classify_challenge(ch["description"]))

        # Ensure all themes exist (batch)
        existing_themes = {t.name: t for t in Theme.objects.filter(name__in=theme_names)}
        new_themes = [Theme(name=n) for n in theme_names if n not in existing_themes]
        if new_themes:
            Theme.objects.bulk_create(new_themes, ignore_conflicts=True)
            # Re-fetch to get all theme objects with PKs
            existing_themes = {t.name: t for t in Theme.objects.filter(name__in=theme_names)}

        challenge_objects = []
        for ch in challenges_data:
            theme_name = classify_challenge(ch["description"])
            challenge_objects.append(
                Challenge(
                    submission=submission,
                    description=ch["description"],
                    theme=existing_themes.get(theme_name),
                )
            )
        Challenge.objects.bulk_create(challenge_objects)

        return submission
