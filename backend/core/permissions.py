"""
Permission classes for role-based access control.

Roles:
  - admin: Full access to all endpoints (dashboard, all submissions, actions, export)
  - employee: Can submit forms, view own submissions/report only
"""
from rest_framework.permissions import BasePermission


class IsAuthenticated(BasePermission):
    """Requires a valid JWT token (employee record attached to request)."""

    def has_permission(self, request, view):
        return hasattr(request, "employee") and request.employee is not None


class IsAdmin(BasePermission):
    """Only admin-role employees can access."""

    def has_permission(self, request, view):
        return (
            hasattr(request, "employee")
            and request.employee is not None
            and request.employee.role == "admin"
        )


class IsEmployee(BasePermission):
    """Any authenticated employee (admin or regular)."""

    def has_permission(self, request, view):
        return hasattr(request, "employee") and request.employee is not None


class IsOwnerOrAdmin(BasePermission):
    """
    Object-level: allow if the requesting employee owns the object or is admin.
    Expects the object to have an 'employee' or 'employee_id' attribute.
    """

    def has_object_permission(self, request, view, obj):
        if not hasattr(request, "employee") or request.employee is None:
            return False
        if request.employee.role == "admin":
            return True
        # Check ownership
        if hasattr(obj, "employee_id"):
            return obj.employee_id == request.employee.id
        if hasattr(obj, "employee"):
            return obj.employee == request.employee
        return False
