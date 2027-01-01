# CIS Event Management System

A full-stack university event and competition management platform built for the **CIS Department (NED University)** using **Django**, **Django REST Framework**, and **PostgreSQL (Supabase)**.

**Live Deployment:** [https://cis-event-management-system.onrender.com](https://cis-event-management-system.onrender.com)  
**Repository:** [Syed-Irtiza89/CIS-Event-Management-System](https://github.com/Syed-Irtiza89/CIS-Event-Management-System)

---

## Features

- **Role-based accounts (`accounts`):** Student registration, token & session authentication, email verification, password reset, organizer upgrade requests, and admin audit logging via DRF.
- **Event & registration management (`events`, `registration`):**
  - Events and competitions with categories, capacity checks, deadlines, speakers, and schedules.
  - Individual and team registrations with configurable team sizes and per-size fees (`TeamFee`, `TeamMember`).
  - Payment proof upload and organizer verification/rejection workflow.
  - Organizer dashboard actions: create, edit, cancel, delete, duplicate events, and formula-safe CSV participant export.
  - Database-level integrity constraints (`UniqueConstraint` preventing duplicate registrations, `CheckConstraint` enforcing `capacity >= 1`).
- **Live student frontend (`cis_frontend_merged`):** Responsive student UI served directly by Django at `/` and `/student/<page>/`, hydrated with live data from `/api/events/`.
- **Django Admin:** Full management interface for users, profiles, events, registrations, team fees, speakers, schedules, and audit logs.
- **Production-ready deployment:** Configured with `gunicorn`, `whitenoise`, and environment-driven settings for Render + Supabase PostgreSQL.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3.12, Django 5.1.4, Django REST Framework 3.16.0 |
| Database | PostgreSQL (Supabase Pooler) / SQLite fallback for local tests |
| Auth & CORS | DRF Token + Session Auth, `django-cors-headers` 4.9.0 |
| Static & Media | WhiteNoise 6.9.0, Pillow 13.0.0 |
| Deployment | Render (`gunicorn` 23.0.0) |
| Frontend | HTML, CSS, Vanilla JavaScript, QRCode.js |

---

## Project Structure

```text
CIS-Event-Management-System/
├── cis_project/              # Django project config (settings.py, urls.py, wsgi.py)
├── events/                   # Core database models, migrations, admin, sample data, live API & student views
│   ├── models.py             # UserProfile, Event, TeamFee, Speaker, ScheduleItem, Registration, TeamMember
│   ├── views.py              # /api/events/ JSON endpoint and student page views
│   ├── templates/events/     # Django wrapper template injecting live event/user data
│   └── management/commands/  # load_sample_data command
├── accounts/                 # DRF auth API, permissions, organizer requests, email verification, audit log
├── registration/             # Event registration, payment review, organizer CRUD, CSV export, login template
├── cis_frontend_merged/      # Student & organizer UI assets (CSS, JS, images) and static preview HTML
├── requirements.txt
├── .env.example              # Environment variable template (never commit .env)
└── TEAM.md                   # Team collaboration rules & Git workflow
```

---

## Key Routes

| Route | Description |
|---|---|
| `/` | Student Home (live data) |
| `/student/events/` | Browse & filter events |
| `/student/competitions/` | Browse & filter competitions |
| `/student/detail/?id=<id>` | Event detail view |
| `/api/events/` | Live JSON list of events (schedules, fees, capacity) |
| `/api/auth/` | Auth API (`register/`, `login/`, `logout/`, `me/`, `verify-email/`, `password-reset/`, `organizer-requests/`, `audit-log/`) |
| `/accounts/login/` | Web login page (used by `@login_required` / `@organizer_required`) |
| `/events/` | Upcoming events summary |
| `/events/<id>/` | Event registration detail page |
| `/events/<id>/register/` | Individual / team registration form |
| `/my-registrations/` | Student's registered events |
| `/organizer/events/` | Organizer event management & payment review |
| `/admin/` | Django Admin panel |

---

## Database Schema

```mermaid
erDiagram
    AUTH_USER ||--|| USER_PROFILE : has
    AUTH_USER ||--o{ EVENT : organizes
    AUTH_USER ||--o{ REGISTRATION : makes
    EVENT ||--o{ REGISTRATION : receives
    EVENT ||--o{ TEAM_FEE : defines
    EVENT ||--o{ SPEAKER : hosts
    EVENT ||--o{ SCHEDULE_ITEM : schedules
    REGISTRATION ||--o{ TEAM_MEMBER : includes

    USER_PROFILE {
        int id PK
        int user_id FK
        string role
        string student_id
        string phone
        string department
    }

    EVENT {
        int id PK
        string title
        string type
        string category
        datetime start_datetime
        datetime end_datetime
        datetime registration_deadline
        int capacity
        string status
        bool is_paid
        int organizer_id FK
    }

    REGISTRATION {
        int id PK
        int event_id FK
        int student_id FK
        string team_name
        int team_size
        int total_fee
        string payment_status
        string transaction_id
        datetime registered_at
    }

    TEAM_MEMBER {
        int id PK
        int registration_id FK
        string name
        string phone
        string cnic
        string email
        bool is_leader
    }
```

### Integrity Rules
- `Event.capacity` must be at least `1`.
- `(event, student)` is unique on `Registration` (enforced in both model validation and PostgreSQL).
- Only users with `profile.role == "student"` may register for events.
- Registrations are blocked for cancelled, completed, full, or past-deadline events.
- `Registration.save()` runs `full_clean()` to enforce validation across Python, admin, and views.

---

## Local Setup

### 1. Clone and create a virtual environment

```powershell
git clone https://github.com/Syed-Irtiza89/CIS-Event-Management-System.git
cd CIS-Event-Management-System
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and fill in your PostgreSQL / Supabase credentials:

```powershell
copy .env.example .env
```

```env
DB_NAME=postgres
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=your_db_host
DB_PORT=5432
DEBUG=True
```

> **Note:** Never commit `.env` or real database credentials to GitHub.

### 3. Run migrations, load sample data, and start the server

```powershell
python manage.py migrate
python manage.py load_sample_data
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`.

### Sample Accounts
Password for all sample accounts: `password123`
- **Organizers:** `organizer1`, `organizer2`
- **Students:** `ali`, `sara`, `hamza`, `ayesha`

---

## Running Tests

Run the full test suite (`events`, `accounts`, `registration`):

```powershell
python manage.py test events accounts registration
```

If PostgreSQL is unavailable locally, you can run tests against SQLite:

```powershell
$env:USE_SQLITE="1"
python manage.py test events accounts registration
```

---

## Deploying to Render

1. Create a **Web Service** on Render connected to this repository (`main` branch).
2. Set the commands:
   - **Build Command:** `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate`
   - **Start Command:** `gunicorn cis_project.wsgi:application`
3. Add these **Environment Variables** in Render:
   - `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` (Supabase pooler connection details)
   - `SECRET_KEY` (strong random value)
   - `DEBUG=False`
   - `ALLOWED_HOSTS=.onrender.com` *(auto-includes `RENDER_EXTERNAL_HOSTNAME`)*

> **Note on media uploads:** Render's free tier uses an ephemeral filesystem; uploaded event images and payment proofs stored in local `media/` reset on redeploy unless moved to persistent storage (e.g., Supabase Storage).

---

## Team & Collaboration

See **[TEAM.md](TEAM.md)** for branch naming, file ownership, and pull request guidelines.

| Role | GitHub |
|---|---|
| Student 1 — Database & Integration | [Syed-Irtiza89](https://github.com/Syed-Irtiza89) |
| Student 2 — Auth API (`accounts`) | — |
| Student 3 — Registration & Organizer Views (`registration`) | — |
| Student 4/5 — Student & Organizer UI (`cis_frontend_merged`) | — |
