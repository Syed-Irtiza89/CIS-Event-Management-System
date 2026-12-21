# accounts (Student 2: Authentication & Users)

Login, signup, profile and role permissions. Built **on top of** Student 1's models
(`django.contrib.auth.User` + `events.UserProfile`), no models of his were changed.

## API (`/api/auth/`)
| Method | URL | Who | Purpose |
|---|---|---|---|
| POST | `register/` | anyone | Create a **student** account, returns token |
| POST | `login/` | anyone | `login` (username or email) + `password`, returns token |
| POST | `logout/` | logged in | Invalidates token |
| GET / PATCH | `me/` | logged in | Own account + profile (role is read-only) |
| POST | `change-password/` | logged in | Returns a new token, old one stops working |
| GET / POST | `organizer-requests/` | students | Ask to become an organizer |

Send the token as `Authorization: Token <token>`. Session login also works (browsable API).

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
