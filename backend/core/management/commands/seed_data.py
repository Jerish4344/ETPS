"""
Management command to populate the database with realistic sample data.

Usage:
    python manage.py seed_data
    python manage.py seed_data --employees 50   # custom count
    python manage.py seed_data --clear           # wipe before seeding
"""
import random
from django.core.management.base import BaseCommand
from core.models import Employee, Submission, Task, Challenge, Theme
from core.classifier import classify_challenge


DEPARTMENTS = [
    "Sales", "Marketing", "Finance", "HR", "IT", "Operations",
    "Supply Chain", "Merchandising", "Store Operations", "Legal",
    "Customer Service", "Procurement", "Warehousing", "Audit",
]

SECTIONS = [
    "North Zone", "South Zone", "East Zone", "West Zone",
    "HQ", "Region 1", "Region 2", "Central",
]

DESIGNATIONS = [
    "Store Manager", "Assistant Manager", "Team Lead", "Executive",
    "Senior Executive", "Analyst", "Coordinator", "Supervisor",
    "Area Manager", "Regional Head", "Specialist", "Officer",
]

LOCATIONS = [
    "Mumbai", "Delhi", "Bangalore", "Chennai", "Hyderabad",
    "Pune", "Kolkata", "Ahmedabad", "Jaipur", "Lucknow",
    "Kochi", "Chandigarh", "Indore", "Nagpur", "Bhopal",
]

MANAGERS = [
    "Rajesh Kumar", "Priya Sharma", "Amit Patel", "Sunita Reddy",
    "Vikram Singh", "Ananya Das", "Mohammed Ali", "Deepa Nair",
]

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", "Sai", "Reyansh",
    "Ayaan", "Krishna", "Ishaan", "Ananya", "Diya", "Myra", "Sara",
    "Aadhya", "Isha", "Kiara", "Riya", "Anvi", "Prisha", "Neha",
    "Rahul", "Pooja", "Suresh", "Kiran", "Manish", "Swati", "Deepak",
    "Meera", "Rohan", "Sneha", "Gaurav", "Kavita", "Akash", "Priyanka",
]

LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Reddy", "Kumar", "Singh", "Das",
    "Nair", "Gupta", "Joshi", "Iyer", "Menon", "Rao", "Bhat",
    "Pillai", "Chauhan", "Mishra", "Tiwari", "Yadav", "Pandey",
]

SAMPLE_TASKS = [
    "Manage daily store operations and ensure targets are met",
    "Coordinate with vendors for timely stock replenishment",
    "Prepare weekly sales reports and share with regional head",
    "Conduct team meetings every Monday to review performance",
    "Handle customer escalations and ensure resolution within 24hrs",
    "Monitor inventory levels and flag items below reorder point",
    "Train new joinees on POS system and company SOPs",
    "Ensure compliance with visual merchandising guidelines",
    "Review and approve purchase orders within budget limits",
    "Analyze sales trends and recommend promotional strategies",
    "Manage employee scheduling and shift rotations",
    "Conduct quarterly performance reviews for direct reports",
    "Oversee store maintenance and housekeeping standards",
    "Implement loss prevention measures and audit cash counters",
    "Coordinate with IT for system upgrades and troubleshooting",
    "Process payroll data and resolve discrepancies",
    "Manage customer loyalty program enrollment drives",
    "Organize monthly town hall meetings for store staff",
    "Track KPIs and update dashboards for leadership review",
    "Liaise with marketing team for campaign execution in-store",
]

SAMPLE_CHALLENGES = [
    "SAP system is extremely slow during peak hours, affecting billing speed",
    "Frequent server downtime causes loss of transaction data",
    "Team members lack accountability for their assigned tasks",
    "Manual approval process for purchase orders takes 3-4 days",
    "High attrition rate among frontline staff in festive season",
    "Customer complaints about delayed delivery are increasing",
    "No standardized SOP for handling product returns across stores",
    "Network connectivity issues at remote store locations",
    "Budget constraints limiting investment in training programs",
    "Communication silos between HQ and regional offices",
    "Inventory management software crashes during stock-take",
    "People skills gap — team leads not trained in conflict resolution",
    "Process bottleneck in vendor onboarding — takes 2 weeks minimum",
    "Lack of integration between POS and inventory management systems",
    "Equipment shortage — only 2 billing counters for 500+ daily footfall",
    "Workflow inefficiency — duplicate data entry in 3 different systems",
    "Customer feedback mechanism is outdated and not digital",
    "Staffing shortage on weekends leading to poor service quality",
    "Email communication overload — important updates get buried",
    "Compliance process is too bureaucratic with excessive paperwork",
    "Application login issues — password resets take too long via IT",
    "Resource allocation is uneven across stores in the same region",
    "Morale is low due to lack of recognition and reward programs",
    "Supply chain delays due to single-source dependency for key products",
    "Training material is outdated and doesn't cover new product lines",
]


class Command(BaseCommand):
    help = "Seed the database with realistic sample employee and submission data"

    def add_arguments(self, parser):
        parser.add_argument(
            "--employees",
            type=int,
            default=35,
            help="Number of employees to create (default: 35)",
        )
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Clear existing data before seeding",
        )

    def handle(self, *args, **options):
        if options["clear"]:
            self.stdout.write("Clearing existing data...")
            Challenge.objects.all().delete()
            Task.objects.all().delete()
            Submission.objects.all().delete()
            Employee.objects.all().delete()
            Theme.objects.all().delete()

        num_employees = options["employees"]
        self.stdout.write(f"Creating {num_employees} employees with submissions...")

        employees_created = 0
        submissions_created = 0

        for i in range(1, num_employees + 1):
            first = random.choice(FIRST_NAMES)
            last = random.choice(LAST_NAMES)
            name = f"{first} {last}"
            emp_id = f"EMP{i:04d}"

            emp, created = Employee.objects.get_or_create(
                emp_id=emp_id,
                defaults={
                    "name": name,
                    "department": random.choice(DEPARTMENTS),
                    "section": random.choice(SECTIONS),
                    "designation": random.choice(DESIGNATIONS),
                    "reports_to": random.choice(MANAGERS),
                    "location": random.choice(LOCATIONS),
                    "functions": random.choice([
                        "Sales & Operations", "Planning & Analysis",
                        "People Management", "Customer Service",
                        "Procurement & Logistics", "Finance & Audit",
                    ]),
                },
            )
            if created:
                employees_created += 1

            # ~80% of employees have submitted — some left pending for dashboard
            if random.random() < 0.80:
                sub = Submission.objects.create(
                    employee=emp,
                    status=random.choice(["submitted", "submitted", "reviewed"]),
                )
                submissions_created += 1

                # Add 2–5 tasks
                task_count = random.randint(2, 5)
                for t_desc in random.sample(SAMPLE_TASKS, min(task_count, len(SAMPLE_TASKS))):
                    Task.objects.create(
                        submission=sub,
                        description=t_desc,
                        priority=random.choice(["low", "medium", "high"]),
                    )

                # Add 1–4 challenges
                ch_count = random.randint(1, 4)
                for ch_desc in random.sample(SAMPLE_CHALLENGES, min(ch_count, len(SAMPLE_CHALLENGES))):
                    theme_name = classify_challenge(ch_desc)
                    theme, _ = Theme.objects.get_or_create(name=theme_name)
                    Challenge.objects.create(
                        submission=sub,
                        description=ch_desc,
                        theme=theme,
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"Done! Created {employees_created} employees, "
                f"{submissions_created} submissions."
            )
        )
