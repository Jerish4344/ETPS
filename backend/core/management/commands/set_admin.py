"""Management command to set an employee's role to admin."""
from django.core.management.base import BaseCommand, CommandError
from core.models import Employee


class Command(BaseCommand):
    help = "Set an employee's role to admin by emp_id"

    def add_arguments(self, parser):
        parser.add_argument("emp_id", type=str, help="Employee ID (e.g. RR-8437)")
        parser.add_argument(
            "--revoke", action="store_true",
            help="Revoke admin role (set back to employee)",
        )

    def handle(self, *args, **options):
        emp_id = options["emp_id"]
        try:
            employee = Employee.objects.get(emp_id=emp_id)
        except Employee.DoesNotExist:
            raise CommandError(f'Employee "{emp_id}" not found.')

        if options["revoke"]:
            employee.role = "employee"
            employee.save(update_fields=["role"])
            self.stdout.write(self.style.SUCCESS(f'Revoked admin from "{emp_id}"'))
        else:
            employee.role = "admin"
            employee.save(update_fields=["role"])
            self.stdout.write(self.style.SUCCESS(f'Set "{emp_id}" ({employee.name}) as admin'))
