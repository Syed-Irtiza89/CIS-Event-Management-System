# What the student pages need (for the Django teammates)

The student pages read the same Event fields as the organizer templates (see the organizer docs/MODEL_FIELDS.md).
Where the sample data uses a different name, the right-hand column is the model name.

| Sample data (student-data.js) | Event model field |
|---|---|
| title, venue, capacity, status, description | same |
| short | short_description |
| kind ("Event" / "Competition") | type |
| category | category |
| start, end | start_datetime, end_datetime |
| deadline | registration_deadline |
| registered | registered_count (number of registrations; a team counts every member) |
| image / banner | card_image / banner_image (falls back to the campus photos when empty) |
| team {min, max} | team_min_size, team_max_size (only when allow_teams) |
| audience ("Open to all students" / "NED students only") | **new field needed**, not in the organizer model yet |
| schedule (sessions list: title, start, end, description) | **sessions** (the organizer "Schedule" switch); each has title, start, end, description |
| Organizer name on the detail page ("Ahmed Khan · CIS Community") | event.organizer |

## What the student pages show for each activity
* Card: type tag, status badge, audience, title, date + duration, venue, sessions count, seats left, progress bar, "Register by" date, button.
* Button text comes from one rule (`outcome` in student-data.js): Cancelled > Registered > Full > Registration closed > Register.
  Full means fewer seats left than one person (or than the smallest team for a competition).
* Detail page: key facts, about, timeline (only if sessions exist), sticky "Reserve your seat" box with a countdown to the deadline.

## Registration
student-register.html uses the same fields, names, rules and messages as the organizer register.html
(see MODEL_FIELDS.md: Registration, TeamMember, TeamFee). Sample keys: fee = individual_fee / fee_amount,
teamFees = TeamFee rows, team = team_min_size / team_max_size, individual = allow_individual.

## Still needed before going live (backend)
1. Django templates, views and database in place of student-data.js and sessionStorage.
2. Real login and signup (the preview accepts any email with an 8+ character password).
3. Server-side validation of everything, CSRF token, file upload checks, CNIC unique per event.
4. Real payment account, contact email and social links in place of the placeholders.
