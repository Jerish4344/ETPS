"""
JWT authentication backend for ETPS.

Maps JWT tokens (issued at login) to Employee records.
Attaches `request.employee` for use by permission classes.
"""
import logging
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError
from .models import Employee

logger = logging.getLogger(__name__)


class EmployeeJWTAuthentication(JWTAuthentication):
    """
    Custom JWT auth that maps tokens to Employee records (not Django Users).

    The JWT payload contains:
      - employee_id: the DB primary key of the Employee record
      - emp_id: the human-readable employee ID (e.g. "RR-8437")
      - role: "admin" or "employee"
    """

    def authenticate(self, request):
        header = self.get_header(request)
        if header is None:
            return None

        raw_token = self.get_raw_token(header)
        if raw_token is None:
            return None

        validated_token = self.get_validated_token(raw_token)

        # Look up Employee instead of Django User
        employee_pk = validated_token.get("employee_id")
        if not employee_pk:
            raise InvalidToken("Token contained no recognizable user identification")

        try:
            employee = Employee.objects.get(pk=employee_pk, is_active=True)
        except Employee.DoesNotExist:
            raise InvalidToken("Employee not found or inactive")

        # Attach employee to request for permission classes
        request.employee = employee

        # Return employee as the "user" so DRF sets request.user
        return employee, validated_token
