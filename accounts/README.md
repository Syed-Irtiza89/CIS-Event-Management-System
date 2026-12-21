# accounts (Student 2: Authentication & Users)

Login, signup, profile and role permissions. Built **on top of** Student 1's models
(`django.contrib.auth.User` + `events.UserProfile`), no models of his were changed.

## API (`/api/auth/`)
| Method | URL | Who | Purpose |
|---|---|---|---|
| POST | `register/` | anyone | Create a **student** account. Sends a verification email (no token until verified) |
| GET | `verify-email/<uid>/<token>/` | anyone | The link in the email; activates the account |
| POST | `resend-verification/` | anyone | `email`; sends the verification email again |
| POST | `login/` | anyone | `login` (username or email) + `password`, returns token |
| POST | `logout/` | logged in | Invalidates token |
| GET / PATCH | `me/` | logged in | Own account + profile (role is read-only) |
| POST | `change-password/` | logged in | Returns a new token, old one stops working |
| POST | `password-reset/` | anyone | `email`; sends a reset email (same answer whether or not the email exists) |
| POST | `password-reset-confirm/` | anyone | `uid`, `token` (from the email) and `new_password` |
| GET | `audit-log/` | admin | Recent security events. Filters: `?event=login_failed&username=ali` |
| GET / POST | `organizer-requests/` | students | Ask to become an organizer |

Send the token as `Authorization: Token <token>`. Session login also works (browsable API).

## Email verification and password reset
- With `REQUIRE_EMAIL_VERIFICATION = True` (default) new accounts are inactive until the emailed link is opened. Users created by `load_sample_data` and superusers are unaffected.
- In development emails are **printed in the terminal** running `runserver` (console backend). For real email, switch `EMAIL_BACKEND` to SMTP in settings.
- Verification links point to the backend (`SITE_URL`). Password-reset links point to the frontend (`FRONTEND_URL/reset-password?uid=...&token=...`); the frontend should POST those values to `password-reset-confirm/`.
- Reset tokens work once and expire after 3 days (Django default). A reset or password change logs the user out everywhere.

## Audit log
Every register, verify, login (success and failure), logout, password change/reset, organizer request and role change is recorded with the time and IP address. Passwords are never stored. Admins can read it in Django admin (**Accounts → Audit logs**, read-only) or at `/api/auth/audit-log/`.

## Roles
`student`, `organizer` (from `UserProfile.role`), and `admin` (= Django superuser).
Nobody can choose a role at signup or edit it via `me/`. A student submits an organizer request;
an admin approves it in Django admin (**Accounts → Organizer requests → action "Approve"**).

## For other apps
```python
from accounts.permissions import IsStudent, IsOrganizer, IsAdminRole, IsEventOrganizerOrAdmin
from accounts.utils import get_role      # 'student' / 'organizer' / 'admin' / None

class EventCreateView(CreateAPIView):
    permission_classes = [IsOrganizer]

class EventUpdateView(RetrieveUpdateAPIView):
    permission_classes = [IsOrganizer, IsEventOrganizerOrAdmin]   # only the event's own organizer (or admin)
```

## Settings added (in `cis_project/settings.py`)
`rest_framework`, `rest_framework.authtoken`, `corsheaders`, `accounts` in `INSTALLED_APPS`; CORS middleware;
`REST_FRAMEWORK`, `CORS_ALLOWED_ORIGINS`, `ALLOWED_EMAIL_DOMAINS` at the bottom.

## Run
```powershell
python manage.py migrate
python manage.py test accounts
```
