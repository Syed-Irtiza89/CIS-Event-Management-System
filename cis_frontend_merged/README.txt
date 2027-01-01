CIS Community - combined frontend preview (organizer + student)

Extract the zip, then open:
  student-home.html   student site (index.html also opens this)
  dashboard.html      organizer console

Static preview only: the two sides are linked by navigation but do not share data yet. An event
created in the organizer pages will not appear on the student pages until the Django backend is
connected.

PRIVACY: CNIC is sensitive. Show it only to organizers. Never write it to logs or URLs.

---------------- SWITCHING BETWEEN SIDES ----------------
  Student navbar / mobile menu   "Login / Register" -> Login as Student or Login as Admin
  Student login page             "Login as Admin" link
  Admin login page               "Login as Student" link
  Student footer                 "Organizer console" opens the admin login (login.html)
  Organizer sidebar              "Student site" opens student-home.html

The login screens are not real authentication. Organizer pages can still be opened directly,
so access must be restricted on the server in Django.

---------------- RECENT CHANGES ----------------
  - Added "Login as Admin" and "Login as Student" to link the two sides
  - Replaced the blurry organizer logo with a sharper one
  - Added the CIS Community logo as the browser tab icon (static/events/img/favicon.png)
  - Applied the student login "network" pattern to the organizer blue areas
  - Matched the student blue backgrounds to the organizer gradient (footer unchanged)
  - Removed the pause/play buttons from the marquee and hero photos

---------------- ORGANIZER NOTES ----------------
Double-click dashboard.html (or login.html). Needs internet for fonts, Bootstrap and Tailwind.
This is a static preview: buttons that save data do nothing. Use the Django package for the
working version.
Click the sidebar logo to collapse or expand the sidebar.
Pages: register (demo student form: register.html?id=hackathon|codesprint|seminar), dashboard,
events, competitions, create, create-competition, edit, detail, detail-competition,
participants, login.

PRIVACY: CNIC is sensitive. Show it only to organizers (masked in the Participants table, in
full only inside the Members window and the CSV). Never write it to logs, URLs or query
strings, and never show it on student-facing pages.

---------------- STUDENT NOTES ----------------
CIS Community · Student site preview (Student 4)

How to open: double-click student-home.html. Needs internet only for fonts.
This is a static preview: nothing is saved to a database. The demo remembers your clicks
(login, registrations, filters) in the browser tab only, so it resets when you close the tab.

Pages (open them in this order to try the whole flow):
  student-home.html              homepage (search, showcase photos, stats, upcoming events,
                                 open competitions, how it works)
  student-events.html            events list (search, sort, status and category filters)
  student-competitions.html      competitions list (same filters)
  student-detail.html?id=4       one activity (ids 1 to 7; 4 = CodeSprint team competition,
                                 1 = Git workshop)
  student-register.html?id=4     registration form (4 = individual or team, 3 = paid,
                                 1 = free individual)
  student-success.html?id=4      "You're in!" page (only works after registering)
  student-my-registrations.html  upcoming / past registrations, cancel a registration
  student-login.html, student-signup.html
  student-about.html

Files:
  static/events/css/student.css          all student styles (carried over from the Figma file)
  static/events/js/student-data.js       SAMPLE DATA (events, demo student) + helpers
                                         <- replaced by Django data
  static/events/js/student-common.js     header, footer, menu, pop-ups, share window, toast
  static/events/js/student-pages.js      one function per page
  static/events/js/vendor/qrcode.js      makes the QR code in the share window
  static/events/img/                     logos, tab icon and the 4 campus photos
  docs/STUDENT_DATA.md                   what the student pages need from the models

File names start with "student-" so they do not clash with the organizer files
(events.html, register.html, ...).