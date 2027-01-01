/* ==========================================================================
   CIS Community · Student site · SAMPLE DATA + small helpers (Student 4)
   Plain JavaScript. Everything marked SAMPLE DATA stands in for the Django views / models
   (Event, TeamFee, Registration, Student). Delete it when the real data is connected.
   ========================================================================== */
(function () {
  'use strict';
  var C = window.CIS = window.CIS || {};

  /* ---------- icons (same drawings as the Figma file) ---------- */
  var ICONS = {"calendar": "<rect x=\"3\" y=\"5\" width=\"18\" height=\"16\" rx=\"2\"/><path d=\"M16 3v4M8 3v4M3 10h18\"/>", "trophy": "<path d=\"M8 21h8M12 17v4M7 4h10v4a5 5 0 0 1-10 0Z\"/><path d=\"M7 6H3v2a4 4 0 0 0 4 4M17 6h4v2a4 4 0 0 1-4 4\"/>", "clock": "<circle cx=\"12\" cy=\"12\" r=\"9\"/><path d=\"M12 7v5l3 2\"/>", "users": "<path d=\"M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2\"/><circle cx=\"9\" cy=\"7\" r=\"4\"/><path d=\"M22 21v-2a4 4 0 0 0-3-3.87\"/>", "search": "<circle cx=\"11\" cy=\"11\" r=\"7\"/><path d=\"m20 20-4-4\"/>", "plus": "<path d=\"M12 5v14M5 12h14\"/>", "chevron": "<path d=\"m9 18 6-6-6-6\"/>", "arrow": "<path d=\"m15 18-6-6 6-6\"/>", "check": "<path d=\"m5 12 4 4L19 6\"/>", "alert": "<path d=\"M12 3 2 20h20L12 3Z\"/><path d=\"M12 9v4m0 4h.01\"/>", "pin": "<path d=\"M20 10c0 6-8 11-8 11s-8-5-8-11a8 8 0 1 1 16 0Z\"/><circle cx=\"12\" cy=\"10\" r=\"2.5\"/>", "share": "<path d=\"M12 16V3m0 0L8 7m4-4 4 4M5 12v7a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-7\"/>", "menu": "<path d=\"M4 7h16M4 12h16M4 17h16\"/>", "pause": "<path d=\"M9 5v14m6-14v14\"/>", "play": "<path d=\"m8 5 11 7-11 7Z\"/>", "up": "<path d=\"m5 12 7-7 7 7m-7-7v14\"/>", "mail": "<rect x=\"3\" y=\"5\" width=\"18\" height=\"14\" rx=\"2\"/><path d=\"m3 7 9 6 9-6\"/>", "phone": "<path d=\"M7 3H4a1 1 0 0 0-1 1c0 9.4 7.6 17 17 17a1 1 0 0 0 1-1v-3l-5-2-2 2a12 12 0 0 1-7-7l2-2Z\"/>"};
  C.icon = function (name, size) {
    size = size || 18;
    return '<svg aria-hidden="true" width="' + size + '" height="' + size + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">' + ICONS[name] + '</svg>';
  };

  /* ---------- SAMPLE DATA: events (dates are relative to today so the demo never goes stale) ---------- */
  var pad = function (n) { return (n < 10 ? '0' : '') + n; };
  function localDateTime(d) { return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 16); }
  function localDate(offsetDays, hhmm) {
    var d = new Date(), t = hhmm.split(':');
    d.setDate(d.getDate() + offsetDays); d.setHours(+t[0], +t[1], 0, 0);
    return localDateTime(d);
  }
  var seed = [
    { id: 1, title: 'Intro to Git & GitHub', short: 'Build confidence with collaborative version control.', description: 'A practical workshop for students who want to collaborate confidently with Git and GitHub.', venue: 'Lab 3', start: localDate(1, '10:00'), end: localDate(1, '12:00'), deadline: localDate(1, '09:00'), registered: 43, capacity: 50, status: 'Upcoming', kind: 'Event', category: 'Workshop', schedule: [{ id: 1, title: 'Git foundations', start: '10:00', end: '10:45', description: 'Repositories, commits and branches.' }, { id: 2, title: 'Team workflow', start: '11:00', end: '12:00', description: 'Pull requests and code reviews.' }] },
    { id: 2, title: 'CIS Hackathon 2026', short: 'Build solutions for a smarter campus.', description: 'Build, collaborate, and solve a meaningful campus challenge in 24 hours with mentors from industry.', venue: 'Main Hall', start: localDate(0, '09:00'), end: localDate(1, '09:00'), deadline: localDate(-1, '23:59'), registered: 120, capacity: 120, status: 'Ongoing', kind: 'Competition', category: 'Hackathon', individual: false, team: { min: 2, max: 4 }, teamFees: { 2: 1000, 3: 1400, 4: 1800 }, schedule: [{ id: 1, title: 'Opening and challenge reveal', start: '09:00', end: '10:00', description: 'Rules, teams and challenge briefing.' }, { id: 2, title: 'Final demos', start: '07:00', end: '09:00', description: 'Team presentations and judging.' }] },
    { id: 3, title: 'AI Seminar: Beyond the Hype', short: 'Responsible AI and its real-world impact.', description: 'An accessible discussion about responsible AI, current research, and practical applications.', venue: 'Auditorium B', start: localDate(8, '14:00'), end: localDate(8, '16:00'), deadline: localDate(6, '18:00'), registered: 73, capacity: 80, status: 'Upcoming', kind: 'Event', category: 'Seminar', fee: 500, schedule: [] },
    { id: 4, title: 'CodeSprint Karachi', short: 'Fast-paced algorithmic problem solving.', description: 'A competitive coding challenge for individuals or teams of two to three across three difficulty rounds.', venue: 'Innovation Hub', start: localDate(12, '11:00'), end: localDate(12, '16:00'), deadline: localDate(9, '23:59'), registered: 58, capacity: 70, status: 'Upcoming', kind: 'Competition', category: 'Coding Competition', schedule: [], team: { min: 2, max: 3 }, audience: 'NED students only' },
    { id: 5, title: 'Cloud Computing Bootcamp', short: 'Learn modern cloud infrastructure.', description: 'A guided introduction to modern cloud infrastructure, deployment and observability.', venue: 'Lab 1', start: localDate(15, '10:00'), end: localDate(15, '15:00'), deadline: localDate(12, '17:00'), registered: 19, capacity: 45, status: 'Cancelled', kind: 'Event', category: 'Bootcamp', schedule: [] },
    { id: 6, title: 'FutureTech Campus Forum', short: 'Responsible AI and its real-world impact.', description: 'An accessible discussion about responsible AI, current research, and practical applications.', venue: 'Auditorium B', start: localDate(-18, '14:00'), end: localDate(-18, '16:00'), deadline: localDate(-20, '18:00'), registered: 76, capacity: 80, status: 'Completed', kind: 'Event', category: 'Conference', schedule: [] },
    { id: 7, title: 'Build for the Web', short: 'Ship your first responsive website with other students.', description: 'Bring your laptop and go from a blank page to a responsive site in a hands-on bootcamp with peer mentors.', venue: 'Lab 1', start: localDate(15, '10:00'), end: localDate(15, '15:00'), deadline: localDate(12, '17:00'), registered: 31, capacity: 45, status: 'Upcoming', kind: 'Event', category: 'Bootcamp', schedule: [] }
  ];
  var IMG = window.CIS_STATIC_IMG || 'static/events/img/';
  if (Array.isArray(window.CIS_LIVE_EVENTS)) {
    seed = window.CIS_LIVE_EVENTS;
  }
  C.photos = [IMG + 'campus-0.webp', IMG + 'campus-1.webp', IMG + 'campus-2.webp', IMG + 'campus-3.webp'];
  C.sampleImages = { 1: C.photos[1], 2: C.photos[0], 3: C.photos[2], 4: C.photos[3], 5: C.photos[1], 6: C.photos[0], 7: C.photos[3] };
  C.logo = IMG + 'student-cis-logo.png';
  C.reelCaptions = ['Hackathon · 320 attendees', 'Git Workshop · 85 attendees', 'Tech Forum · 210 attendees', 'CodeSprint · 140 attendees'];

  /* SAMPLE DATA: the signed-in student. Real login comes from the Django auth teammate. */
  C.studentDemo = { name: 'Ayesha Khan', email: 'ayesha.khan@neduet.edu.pk', id: 'CIS/2024/061', department: 'Software Engineering', phone: '+92 333 7788991', program: 'BE Software Engineering', year: 'Semester 5' };

  C.money = function (n) { return 'PKR ' + Number(n || 0).toLocaleString('en-US'); };
  /* SAMPLE DATA: same placeholder account as the organizer register.js */
  C.payment = { method: 'Bank transfer', bank: 'Standard Chartered', title: 'CIS Community NEDUET', number: 'PK36 SCBL 0000 0011 2345 6702', instr: 'Send the fee, then upload the screenshot while registering.' };

  /* ---------- demo memory (sessionStorage). Django: replace with session / database ---------- */
  var KEY = 'cis-student-demo-v2';
  var state = null;
  function load() {
    if (state) return state;
    try { state = JSON.parse(sessionStorage.getItem(KEY)); } catch (e) { state = null; }
    if (!state) {
      state = {
        registrations: Array.isArray(window.CIS_LIVE_REGISTERED) ? window.CIS_LIVE_REGISTERED : [6],
        teams: {},
        payments: {},
        counts: {},
        profile: window.CIS_LIVE_STUDENT || C.studentDemo,
        signedIn: !!window.CIS_LIVE_STUDENT,
        backTo: '',
        regTab: 'Upcoming',
        filters: { events: null, competitions: null }
      };
    }
    if (window.CIS_DJANGO_MODE) {
      state.signedIn = !!window.CIS_LIVE_STUDENT;
      state.profile = window.CIS_LIVE_STUDENT || { name: '', email: '', id: '', department: '', phone: '', program: '', year: '' };
      state.registrations = Array.isArray(window.CIS_LIVE_REGISTERED) ? window.CIS_LIVE_REGISTERED : [];
      state.counts = {};
    }
    return state;
  }
  C.store = {
    get: function () { return load(); },
    save: function () { try { sessionStorage.setItem(KEY, JSON.stringify(load())); } catch (e) { /* private mode: demo still works on this page */ } }
  };
  C.freshFilters = function () { return { status: 'All', category: '', query: '', sort: 'Soonest' }; };
  C.filtersFor = function (key) { var s = load(); if (!s.filters[key]) s.filters[key] = C.freshFilters(); return s.filters[key]; };

  /* events with the registered counts the student changed */
  C.events = function () {
    var s = load();
    return seed.map(function (e) { var c = {}; for (var k in e) c[k] = e[k]; if (s.counts[e.id] !== undefined) c.registered = s.counts[e.id]; return c; });
  };
  C.eventById = function (id) { return C.events().filter(function (e) { return e.id === Number(id); })[0]; };
  C.setRegistration = function (id, add, team) {
    var s = load(), has = s.registrations.indexOf(id) > -1;
    if (add === has) return;
    var ev = C.eventById(id), amount = (add ? team : s.teams[id]) ? (add ? team : s.teams[id]).members.length : 1;
    if (add && team) s.teams[id] = team;
    if (!add) { delete s.teams[id]; delete s.payments[id]; }
    s.registrations = add ? s.registrations.concat([id]) : s.registrations.filter(function (x) { return x !== id; });
    s.counts[id] = Math.max(0, ev.registered + (add ? amount : -amount));
    C.store.save();
  };

  /* ---------- helpers (same rules as the Figma file) ---------- */
  C.day = function (v) { return new Date(v).toLocaleDateString('en-PK', { day: 'numeric', month: 'short', year: 'numeric' }); };
  C.shortDay = function (v) { return new Date(v).toLocaleDateString('en-PK', { day: 'numeric', month: 'short' }); };
  C.time = function (v) { return new Date(v).toLocaleTimeString('en-PK', { hour: 'numeric', minute: '2-digit' }); };
  C.seats = function (e) { return Math.max(0, e.capacity - e.registered); };
  C.isPast = function (e) { return e.status === 'Cancelled' || e.status === 'Completed' || Date.parse(e.end) < Date.now(); };
  C.outcome = function (e, registered) {
    if (e.status === 'Cancelled') return 'Cancelled';
    if (registered) return 'Registered';
    if (C.seats(e) < (e.individual === false && e.team ? e.team.min : 1)) return 'Full';
    if (C.isPast(e) || Date.parse(e.deadline) <= Date.now()) return 'Registration closed';
    return 'Register';
  };
  C.group = function (e) { return e.kind === 'Event' ? 'events' : 'competitions'; };
  C.duration = function (e) {
    var mins = Math.max(0, Math.round((Date.parse(e.end) - Date.parse(e.start)) / 60000)), h = Math.floor(mins / 60), out = [];
    if (h > 0) out.push(h + ' hr'); if (mins % 60) out.push((mins % 60) + ' min');
    return out.join(' ') || '0 min';
  };
  C.registered = function (id) { return load().registrations.indexOf(Number(id)) > -1; };
  C.esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };

  /* page addresses (Django: live routes when served by Django, static html otherwise) */
  C.url = function (path) {
    var p = path.split('/'), id = p[1];
    if (window.CIS_DJANGO_MODE) {
      var dj = {
        home: '/',
        events: '/student/events/',
        competitions: '/student/competitions/',
        registrations: '/my-registrations/',
        login: window.CIS_LOGIN_URL || '/accounts/login/',
        signup: '/accounts/signup/',
        about: '/student/about/'
      };
      if (p[0] === 'detail') return '/student/detail/?id=' + id;
      if (p[0] === 'register') return '/events/' + id + '/register/';
      if (p[0] === 'success') return '/events/' + id + '/';
      return dj[p[0]] || '/';
    }
    var map = { home: 'student-home.html', events: 'student-events.html', competitions: 'student-competitions.html', registrations: 'student-my-registrations.html', login: 'student-login.html', signup: 'student-signup.html', about: 'student-about.html' };
    if (p[0] === 'detail') return 'student-detail.html?id=' + id;
    if (p[0] === 'register') return 'student-register.html?id=' + id;
    if (p[0] === 'success') return 'student-success.html?id=' + id;
    return map[p[0]] || 'student-home.html';
  };
  C.go = function (path) { location.href = C.url(path); };
  C.ORGANIZER_URL = window.CIS_ORGANIZER_URL || 'login.html';   /* the organizer console */
})();
