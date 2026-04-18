# ETPS — Employee Tasks & Problem Statement Management System

A production-grade internal tool for a retail organization with 200+ employees to manage task submissions, problem statements, and leadership insights.

## Architecture

```
ETPS/
├── backend/                   # Django REST Framework API
│   ├── etps/                  # Project settings & root config
│   ├── core/                  # Main application
│   │   ├── models.py          # Employee, Submission, Task, Challenge, Theme, ActionTracker
│   │   ├── serializers.py     # DRF serializers (read + write)
│   │   ├── views.py           # API endpoints + dashboard aggregations
│   │   ├── classifier.py      # Keyword-based NLP challenge classifier
│   │   ├── admin.py           # Django admin configuration
│   │   └── management/commands/seed_data.py  # Sample data generator
│   ├── manage.py
│   └── requirements.txt
├── frontend/                  # Vanilla JS + Tailwind CSS
│   ├── index.html             # Employee submission form
│   ├── dashboard.html         # Leadership dashboard
│   ├── js/
│   │   ├── api.js             # API communication layer + CSV fallback
│   │   ├── form.js            # Dynamic form logic
│   │   └── dashboard.js       # Charts, tables, filters
│   └── css/
│       └── custom.css         # Custom styles & animations
└── README.md
```

## Quick Start

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows

# Install dependencies
pip install -r requirements.txt

# Run migrations
python manage.py migrate

# Seed sample data (35 employees, ~80% with submissions)
python manage.py seed_data

# Optional: create admin user
python manage.py createsuperuser

# Start the server
python manage.py runserver
```

### 2. Frontend

Open `frontend/index.html` in a browser, or serve with any static file server:

```bash
cd frontend
python3 -m http.server 5500
# Open http://localhost:5500
```

## API Endpoints

| Method | Endpoint                     | Description                        |
|--------|------------------------------|------------------------------------|
| POST   | `/api/submit/`               | Create a new submission            |
| GET    | `/api/submissions/`          | List submissions (paginated)       |
| GET    | `/api/submissions/<id>/`     | Submission detail                  |
| GET    | `/api/employees/`            | List employees                     |
| GET    | `/api/dashboard/summary/`    | Overview: totals, %s               |
| GET    | `/api/dashboard/departments/`| Department-wise breakdown          |
| GET    | `/api/dashboard/challenges/` | All challenges with themes         |
| GET    | `/api/dashboard/themes/`     | Grouped problem themes + counts    |
| GET    | `/api/dashboard/tracker/`    | Who submitted / who hasn't         |
| GET    | `/api/actions/`              | Action tracker items               |
| POST   | `/api/actions/`              | Create action item                 |
| PATCH  | `/api/actions/<id>/`         | Update action status               |
| GET    | `/api/export/submissions/`   | Download submissions as CSV        |

### Query Parameters

- `?department=Sales` — filter by department
- `?employee=Rajesh` — filter by employee name or ID
- `?status=submitted` — filter by status
- `?search=keyword` — search across name, ID, department

## Intelligence Layer

Challenges are auto-classified into themes using keyword matching:

| Theme               | Sample Keywords                              |
|---------------------|----------------------------------------------|
| System Issue        | SAP, system, software, server, downtime      |
| People Issue        | team, accountability, attrition, training     |
| Process Issue       | workflow, SOP, bottleneck, approval, delay    |
| Resource Issue      | budget, shortage, equipment, infrastructure   |
| Customer Issue      | complaint, feedback, delivery, satisfaction   |
| Communication Issue | silos, transparency, escalation, coordination |
| General Issue       | (fallback when no keywords match)             |

## Features

- **Dynamic form** with add/remove rows for tasks & challenges
- **Auto-classification** of challenges into problem themes
- **Dashboard** with animated stat cards, Chart.js bar & donut charts
- **Department risk highlighting** (< 50% = High Risk, < 75% = At Risk)
- **Submission tracker** with search & filter
- **CSV export** of all submission data
- **Google Sheet CSV import** as fallback data source
- **Django Admin** at `/admin/` for direct data management
- **Action tracker**: Problem → Owner → Status workflow

## Tech Stack

- **Backend**: Python 3.10+, Django 4.2, Django REST Framework
- **Frontend**: HTML5, Tailwind CSS (CDN), vanilla JavaScript, Chart.js
- **Database**: SQLite (dev) — swap to PostgreSQL for production
