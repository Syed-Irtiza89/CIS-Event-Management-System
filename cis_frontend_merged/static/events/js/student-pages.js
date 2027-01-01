/* ==========================================================================
   CIS Community · Student site · the pages (Student 4)
   Plain JavaScript. One function per page, chosen by <body data-page="...">.
   Django: each function's HTML becomes a template (templates/events/student_*.html).
   ========================================================================== */
(function () {
  'use strict';
  var C = window.CIS, esc = C.esc, icon = C.icon, $ = C.$, $$ = C.$$, btn = C.btn;
  var params = new URLSearchParams(location.search);
  var page = document.body.dataset.page;
  var store = C.store.get();

  /* ---------- event card (used on home, events, competitions) ---------- */
  function card(e) {
    var state = C.outcome(e, C.registered(e.id)), href = C.url('detail/' + e.id), left = C.seats(e);
    return '<div><article class="s-card' + (e.kind === 'Competition' ? ' s-competition' : '') + '"><div class="s-card-media">' +
      C.poster(e.banner || e.image || C.sampleImages[e.id], 's-card-art',
        '<a class="s-image-link" href="' + href + '" aria-label="View ' + esc(e.title) + '"></a><div class="s-card-tags">' + C.badge(e.status) + '</div>' +
        btn({ size: 'icon', variant: 'accent', cls: 's-card-share', attrs: 'aria-label="Share ' + esc(e.title) + '" data-act="share" data-id="' + e.id + '"', html: icon('share', 19) })) +
      '<div class="s-card-logo" aria-hidden="true">' + C.logoBox() + '</div></div>' +
      '<div class="s-card-body"><div class="s-card-organizer"><p class="s-kicker">CIS Community</p>' + C.typeTag(e.kind) + '</div><p class="s-card-audience">' + esc(e.audience || 'Open to all students') + '</p>' +
      '<h3><a href="' + href + '">' + esc(e.title) + '</a></h3><div class="s-card-meta"><span>' + icon('calendar', 17) + C.day(e.start) + ' · ' + C.duration(e) + '</span><span>' + icon('pin', 17) + esc(e.venue) + '</span>' +
      (e.schedule.length > 0 ? '<span>' + icon('clock', 17) + esc(e.category) + ' · ' + e.schedule.length + ' sessions</span>' : '') + '</div>' +
      '<div class="s-seats"><span>' + left + ' seats left</span><span>' + e.registered + ' / ' + e.capacity + '</span></div>' + C.progress(e.registered, e.capacity, left <= 10) +
      '<div class="s-card-bottom"><span>' + icon('clock', 16) + 'Register by ' + C.shortDay(e.deadline) + '</span>' +
      btn({ solid: true, disabled: state !== 'Register', attrs: 'data-act="register" data-id="' + e.id + '"', html: state + (state === 'Register' ? '<span class="s-action-arrow">' + icon('chevron', 16) + '</span>' : '') }) +
      '</div></div></article></div>';
  }
  C.acts.share = function (el) { C.share(C.eventById(el.dataset.id)); };
  C.acts.register = function (el) {
    store.backTo = C.page.listing ? C.page.key : 'home'; C.store.save(); C.go('register/' + el.dataset.id);
  };
  function unavailable() {
    return '<section class="s-wrap s-section">' + C.empty('Activity unavailable', 'This activity or confirmation isn’t available in your current session.', btn({ solid: true, attrs: 'data-act="go" data-to="events"', html: 'Browse events' })) + '</section>';
  }

  /* =========================== HOME =========================== */
  function home() {
    var ev = C.events(), reg = function (e) { return C.outcome(e, false) === 'Register'; };
    var next = ev.filter(function (e) { return e.status === 'Upcoming' && Date.parse(e.start) > Date.now(); }).sort(function (a, b) { return Date.parse(a.start) - Date.parse(b.start); })[0];
    var photos = C.photos.map(function (p, i) {
      return '<figure style="--slot:' + i + ';--reel-delay:' + (i * 110) + 'ms" class="reel-photo reel-slot-' + i + '">' + C.poster(p) + '<figcaption>' + icon(i === 0 || i === 3 ? 'trophy' : 'calendar', 13) + C.reelCaptions[i] + '</figcaption></figure>';
    }).join('');
    var reel = '<div class="s-reel">' +
      '<div class="s-reel-photos">' + photos + '</div>' +
      (next ? '<a href="' + C.url('detail/' + next.id) + '" class="s-next"><span><i></i> NEXT UP</span><strong>' + esc(next.title) + '</strong>' + C.count(next.start, true) + '</a>' : '') + '</div>';
    var stats = [[ev.filter(function (e) { return e.kind === 'Event'; }).length, 'Campus events', 'calendar'], [ev.filter(function (e) { return e.kind === 'Competition'; }).length, 'Competitions', 'trophy'],
      [ev.reduce(function (s, e) { return s + e.registered; }, 0), 'Registrations', 'users'], [ev.filter(reg).length, 'Open for registration', 'clock']];
    var sections = [['Upcoming Events', 'ON THE CALENDAR', 'events'], ['Open Competitions', 'THE CHALLENGE STARTS HERE', 'competitions']].map(function (s) {
      var rows = ev.filter(function (e) { return C.group(e) === s[2] && (s[2] === 'events' ? e.status === 'Upcoming' : reg(e)); }).sort(function (a, b) { return Date.parse(a.start) - Date.parse(b.start); }).slice(0, 3);
      return '<section class="s-wrap s-section"><div class="s-section-heading"><div><p class="s-kicker">' + s[1] + '</p><h2>' + s[0] + '</h2></div>' + btn({ size: 'sm', variant: 'accent', attrs: 'data-act="go" data-to="' + s[2] + '"', html: 'View all ' + icon('chevron', 17) }) + '</div>' +
        (rows.length ? '<div class="s-grid">' + rows.map(card).join('') + '</div>' : C.empty('Nothing on the calendar yet', 'Check back for more CIS activities.', '')) + '</section>';
    }).join('');
    var how = [['Find your thing', 'Browse workshops, talks and challenges that match your interests.'], ['Save a seat', 'Review the activity details and confirm your registration.'], ['Show up', 'Add it to your calendar, bring your student ID and meet the community.']];
    var main =
      '<section class="s-home-hero"><div class="s-wrap s-hero-grid"><div class="s-home-copy"><h1>Discover. Register.<br><span>' + C.flip('Show up.') + '</span></h1>' +
      '<p class="s-intro">Hands-on workshops, bold ideas, and challenges worth showing up for. Find your next CIS Community experience.</p>' +
      '<form class="s-hero-search" id="heroSearch">' + icon('search', 21) + '<input aria-label="Find an activity" placeholder="Search workshops, hackathons, and more…">' + btn({ size: 'sm', solid: true, type: 'submit', html: 'Search' }) + '</form>' +
      '<p class="s-search-hint">' + C.flip('Try: Hackathon') + '</p><div class="s-hero-actions">' +
      btn({ solid: true, attrs: 'data-act="go" data-to="events"', html: 'Explore events ' + icon('chevron', 17) }) + btn({ variant: 'dark', attrs: 'data-act="go" data-to="competitions"', html: 'Join a competition ' + icon('trophy', 17) }) +
      '</div></div>' + reel + '</div></section>' +
      '<div class="s-wrap s-stats">' + stats.map(function (s) { return '<div><i>' + icon(s[2], 22) + '</i><div><strong>' + s[0] + '</strong><span>' + s[1] + '</span></div></div>'; }).join('') + '</div>' +
      C.marquee(false) + sections +
      '<section class="s-how" id="how"><div class="s-wrap s-section"><p class="s-kicker">FROM DISCOVERY TO CHECK-IN</p><h2>How it works</h2><div class="s-grid">' +
      how.map(function (h, i) { return '<article class="s-box"><b>0' + (i + 1) + '</b><h3>' + h[0] + '</h3><p>' + h[1] + '</p></article>'; }).join('') + '</div></div></section>';
    C.page = { listing: false, key: 'home', active: 'home' };
    C.shell({ active: 'home', main: main });

    /* hero search: goes to Competitions only when the words match a competition and no event */
    $('#heroSearch').addEventListener('submit', function (e) {
      e.preventDefault();
      var raw = $('input', this).value, q = raw.trim().toLowerCase();
      var has = function (kind) { return ev.some(function (x) { return x.kind === kind && (x.title + ' ' + x.category + ' ' + x.venue).toLowerCase().indexOf(q) > -1; }); };
      var key = has('Competition') && !has('Event') ? 'competitions' : 'events', f = C.freshFilters(); f.query = raw;
      store.filters[key] = f; C.store.save(); C.go(key);
    });

    /* showcase photos: rotate every 6.5 s unless hovered */
    var offset = 0, hover = false, box = $('.s-reel'), figs = $$('.reel-photo');
    var sync = function () { box.classList.toggle('reel-paused', hover); };
    box.addEventListener('mouseenter', function () { hover = true; sync(); });
    box.addEventListener('mouseleave', function () { hover = false; sync(); });
    setInterval(function () {
      if (hover || C.reduced) return;
      offset = (offset + 1) % 4;
      figs.forEach(function (f, i) { var s = (i + offset) % 4; f.style.setProperty('--slot', s); f.className = 'reel-photo reel-slot-' + s; });
    }, 6500);
  }

  /* =========================== EVENTS / COMPETITIONS =========================== */
  function listing(key) {
    var isEvents = key === 'events', filter = C.filtersFor(key), ev = C.events(), loading = true;
    var cats = isEvents ? ['Bootcamp', 'Workshop', 'Conference', 'Seminar'] : ['Hackathon', 'Coding Competition'];
    var chip = function (act, v, pressed) { return btn({ size: 'sm', variant: 'accent', attrs: 'aria-pressed="' + pressed + '" data-act="' + act + '" data-v="' + esc(v) + '"', html: esc(v) }); };
    var list = function () {
      return ev.filter(function (e) {
        return C.group(e) === key && (!filter.status || filter.status === 'All' || e.status === filter.status) && (!filter.category || filter.category === e.category) &&
          (e.title + ' ' + e.category + ' ' + e.short + ' ' + e.venue).toLowerCase().indexOf(filter.query.trim().toLowerCase()) > -1;
      }).sort(function (a, b) { return filter.sort === 'Most seats' ? C.seats(b) - C.seats(a) : filter.sort === 'Title A–Z' ? a.title.localeCompare(b.title) : Date.parse(a.start) - Date.parse(b.start); });
    };
    var tag = function (html) { return html.replace('<div class="', '<div data-slot class="'); };
    var main = C.heading(isEvents ? 'Events' : 'Competitions', isEvents ? 'Find hands-on workshops, seminars, conferences and bootcamps.' : 'Put your skills to work in a hackathon or coding challenge.') +
      '<section class="s-wrap s-section"><div class="s-box s-filters"><div class="s-filter-top"><label class="s-list-search">' + icon('search') + '<input id="fQuery" aria-label="Search activities" placeholder="Search by title, category or venue" value="' + esc(filter.query) + '"></label>' +
      '<div class="s-filter-actions"><label class="s-sort">Sort by <select id="fSort">' + ['Soonest', 'Most seats', 'Title A–Z'].map(function (s) { return '<option' + (s === filter.sort ? ' selected' : '') + '>' + s + '</option>'; }).join('') + '</select></label>' + btn({ size: 'sm', variant: 'accent', attrs: 'data-act="f-clear"', html: 'Clear all' }) + '</div></div>' +
      '<div class="s-filter-line"><b>Status</b><div class="s-chips">' + ['All', 'Upcoming', 'Ongoing', 'Completed'].map(function (s) { return chip('f-status', s, filter.status === s); }).join('') + '</div></div>' +
      '<div class="s-filter-line"><b>Category</b><div class="s-chips">' + cats.map(function (c) { return chip('f-cat', c, filter.category === c); }).join('') + '</div></div></div>' +
      '<div class="s-results"><span role="status" id="fCount"></span></div><div data-slot></div></section>';
    C.page = { listing: true, key: key, active: key };
    C.shell({ active: key, listing: true, main: main });

    function paint() {
      var rows = list(), slot = $('[data-slot]');
      $('#fCount').textContent = loading ? 'Loading results…' : rows.length + ' ' + (rows.length === 1 ? 'result' : 'results');
      $$('[data-act=f-status]').forEach(function (b) { b.setAttribute('aria-pressed', String(filter.status === b.dataset.v)); });
      $$('[data-act=f-cat]').forEach(function (b) { b.setAttribute('aria-pressed', String(filter.category === b.dataset.v)); });
      var html = loading ? '<div class="s-grid" aria-hidden="true"><div class="skeleton s-card-skeleton"></div><div class="skeleton s-card-skeleton"></div><div class="skeleton s-card-skeleton"></div></div>'
        : rows.length ? '<div class="s-grid">' + rows.map(card).join('') + '</div>'
        : C.empty('No matching activities', 'Try a broader search or clear your filters to see more activities.', btn({ size: 'sm', variant: 'accent', attrs: 'data-act="f-clear"', html: 'Clear filters' }));
      slot.outerHTML = tag(html);
    }
    var change = function (v) { for (var k in v) filter[k] = v[k]; C.store.save(); paint(); };
    $('#fQuery').addEventListener('input', function () { change({ query: this.value }); });
    $('#fSort').addEventListener('change', function () { change({ sort: this.value }); });
    C.acts['f-status'] = function (el) { change({ status: el.dataset.v }); };
    C.acts['f-cat'] = function (el) { change({ category: filter.category === el.dataset.v ? '' : el.dataset.v }); };
    C.acts['f-clear'] = function () {
      var f = C.freshFilters(); for (var k in f) filter[k] = f[k];
      $('#fQuery').value = ''; $('#fSort').value = 'Soonest'; C.store.save(); paint();
    };
    paint();
    setTimeout(function () { loading = false; paint(); }, 230);   /* short "loading" look, same as the Figma file */
  }

  /* =========================== DETAIL =========================== */
  function detail() {
    var e = C.eventById(params.get('id')), main;
    if (!e) { C.page = { active: 'events' }; C.shell({ active: 'events', main: unavailable() }); return; }
    var out = C.outcome(e, C.registered(e.id)), g = C.group(e);
    var facts = [['Date', C.day(e.start), 'calendar'], ['Time', C.time(e.start) + ' – ' + C.time(e.end), 'clock'], ['Venue', e.venue, 'pin'], ['Capacity', C.seats(e) + ' of ' + e.capacity + ' seats left', 'users'],
      ['Registration deadline', C.day(e.deadline) + ' · ' + C.time(e.deadline), 'clock'], ['Organizer', 'Ahmed Khan · CIS Community', 'users']];
    main = C.poster(e.banner || e.image || C.sampleImages[e.id], 's-detail-hero',
        '<div class="s-wrap"><div class="s-crumb"><a href="' + C.url('home') + '">Home</a>' + icon('chevron', 14) + '<a href="' + C.url(g) + '">' + (e.kind === 'Event' ? 'Events' : 'Competitions') + '</a>' + icon('chevron', 14) + '<span>' + esc(e.title) + '</span></div>' +
        '<div class="s-tag-row">' + C.typeTag(e.kind) + C.badge(e.status) + '</div><div class="s-detail-title"><h1>' + esc(e.title) + '</h1>' + btn({ variant: 'dark', size: 'sm', attrs: 'data-act="share-this"', html: icon('share') + 'Share' }) + '</div><p>' + esc(e.short) + '</p></div>') +
      '<div class="s-wrap s-section"><a class="s-plain" href="' + C.url(store.backTo || g) + '">' + icon('arrow') + 'Back to results</a><div class="s-detail-columns"><div>' +
      '<section class="s-facts"><h2>Key facts</h2><dl>' + facts.map(function (f) { return '<div><i>' + icon(f[2]) + '</i><div><dt>' + f[0] + '</dt><dd>' + esc(f[1]) + '</dd></div></div>'; }).join('') + '</dl></section>' +
      '<section class="s-box s-about"><p class="s-kicker">THE EXPERIENCE</p><h2>About</h2><p>' + esc(e.description) + '</p></section>' +
      (e.schedule.length ? '<section class="s-box s-about"><p class="s-kicker">SCHEDULE</p><h2>Activity timeline</h2><ol class="s-timeline">' + e.schedule.map(function (s) { return '<li><time>' + s.start + ' – ' + s.end + '</time><div><h3>' + esc(s.title) + '</h3><p>' + esc(s.description) + '</p></div></li>'; }).join('') + '</ol></section>' : '') +
      '</div><aside class="s-box s-register-sticky"><div><p class="s-kicker">RESERVE YOUR SEAT</p><h2>' + C.seats(e) + ' seats left</h2><p>Register by ' + C.shortDay(e.deadline) + '</p>' + (out === 'Register' ? C.count(e.deadline) : '') + '</div>' +
      btn({ solid: true, disabled: out !== 'Register', attrs: 'data-act="go" data-to="register/' + e.id + '"', html: out }) + '</aside></div></div>';
    C.page = { listing: false, key: g, active: g };
    C.shell({ active: g, main: main });
    C.acts['share-this'] = function () { C.share(e, 'dark'); };
  }

  /* =========================== REGISTER ===========================
     Same fields, field names, rules and messages as the organizer register.html / register.js.
     CNIC is SENSITIVE: it is never saved in the browser and never shown again after submitting. */
  var ISSUES = { Full: 'There aren’t enough seats available. Browse other activities.', Cancelled: 'This activity was cancelled. Browse other activities.', Registered: 'You’re already registered. Go to My Registrations to see your booking.', 'Registration closed': 'The deadline has passed. Browse activities still open for registration.' };
  var digits = function (v) { return String(v).replace(/\D/g, ''); };
  var fmtCnic = function (v) { var d = digits(v).slice(0, 13); return d.length > 12 ? d.slice(0, 5) + '-' + d.slice(5, 12) + '-' + d.slice(12) : d.length > 5 ? d.slice(0, 5) + '-' + d.slice(5) : d; };
  var fmtPhone = function (v) { var d = digits(v); if (d.indexOf('92') === 0 && d.length > 11) d = '0' + d.slice(2); d = d.slice(0, 11); return d.length > 4 ? d.slice(0, 4) + '-' + d.slice(4) : d; };
  var CHECK = {
    name: function (v) { return v.trim().length < 2 ? 'Enter the full name.' : ''; },
    phone: function (v) { var d = digits(v); return d.length !== 11 || d.slice(0, 2) !== '03' ? 'Use 11 digits starting with 03, like 0300-1234567.' : ''; },
    cnic: function (v) { return digits(v).length !== 13 ? 'CNIC must have 13 digits, like 12345-1234567-1.' : ''; },
    email: function (v) { return !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.trim()) ? 'Enter a valid email address.' : ''; }
  };
  function register() {
    var e = C.eventById(params.get('id'));
    if (!e) { C.page = { active: 'events' }; C.shell({ active: 'events', main: unavailable() }); return; }
    var profile = store.profile, state = C.outcome(e, C.registered(e.id));
    var rules = e.team, individual = e.individual !== false, paid = !!(e.fee || e.teamFees);
    var kept = [null, { name: profile.name, phone: fmtPhone(profile.phone), email: profile.email, cnic: '' }];
    var formats = [];
    if (individual) formats.push(['individual', 'Individual']);
    if (rules) formats.push(['team', 'Group / team']);
    var sizes = '';
    if (rules) for (var n = rules.min; n <= rules.max; n++) sizes += '<option value="' + n + '">' + n + ' members</option>';
    var lbl = function (id, text) { return '<label class="lbl" for="' + id + '">' + text + ' <i>*</i></label>'; };
    var err = '<span class="fld-err" hidden></span>';
    var pay = '';
    if (paid) {
      var P = C.payment;
      pay = '<section class="s-box form-card" id="payCard"><h2 class="fc-title">Payment</h2><dl class="pay">' +
        [['Method', P.method], ['Bank / wallet', P.bank], ['Account title', P.title]].map(function (r) { return '<div><dt>' + r[0] + '</dt><dd>' + r[1] + '</dd></div>'; }).join('') +
        '<div><dt>Account number</dt><dd class="acct-row"><span class="mono">' + P.number + '</span>' + btn({ size: 'sm', variant: 'accent', attrs: 'data-act="reg-copy"', html: 'Copy' }) + '</dd></div>' +
        '<div><dt>Instructions</dt><dd>' + P.instr + '</dd></div></dl><div class="s-fields-grid">' +
        '<div>' + lbl('txnId', 'Transaction ID') + '<input class="inp" id="txnId" name="transaction_id" autocomplete="off" placeholder="e.g. TXN4200310">' + err + '</div>' +
        '<div>' + lbl('shot', 'Upload payment screenshot') + '<input class="inp" id="shot" name="payment_screenshot" type="file" accept="image/*">' + err + '</div></div></section>';
    }
    var main = '<div class="s-wrap s-section s-registration">' + btn({ size: 'sm', variant: 'accent', attrs: 'data-act="go" data-to="detail/' + e.id + '"', html: icon('arrow') + 'Back to activity' }) +
      '<div class="s-reg-head">' + C.typeTag(e.kind) + '<h1>' + esc(e.title) + '</h1><p>' + esc(e.venue) + ' · ' + C.day(e.start) + '</p></div>' +
      (ISSUES[state] ? '<p class="s-error" role="alert">' + icon('alert') + ISSUES[state] + '</p>' : '') +
      /* Django: add method="post" enctype="multipart/form-data" action and {% csrf_token %} */
      '<form id="regForm" novalidate' + (state !== 'Register' ? ' hidden' : '') + '>' +
      '<section class="s-box form-card"><h2 class="fc-title">How will you take part?</h2><div class="seg-big fmt-pick" role="radiogroup" aria-label="Participation format">' +
      formats.map(function (f, i) { return '<label><input type="radio" name="format" value="' + f[0] + '"' + (i === 0 ? ' checked' : '') + '><span>' + f[1] + '</span></label>'; }).join('') + '</div>' +
      (rules ? '<div id="teamBox" class="s-fields-grid" hidden><div>' + lbl('teamName', 'Team name') + '<input class="inp" id="teamName" name="team_name" maxlength="60" autocomplete="off" placeholder="e.g. Byte Bandits">' + err + '</div><div>' + lbl('teamSize', 'Team size') + '<select class="inp" id="teamSize" name="team_size">' + sizes + '</select>' + err + '</div></div>' : '') + '</section>' +
      '<section class="s-box form-card"><h2 class="fc-title" id="memTitle"></h2><p id="memHint"></p><div id="members"></div></section>' +
      '<div class="total-line" aria-live="polite"><span id="totalLabel">Total fee</span><b id="totalFee">Free</b></div>' + pay +
      btn({ solid: true, type: 'submit', cls: 'wide', html: icon('check') + 'Submit registration' }) +
      '<p class="s-note">Demo page: nothing is saved to a server. Your CNIC is only used by organizers to verify entries.</p></form></div>';
    C.page = { listing: false, key: C.group(e), active: C.group(e) };
    C.shell({ active: C.group(e), main: main });

    var form = $('#regForm');
    var format = function () { return $('input[name=format]:checked', form).value; };
    var size = function () { return format() === 'team' ? +$('#teamSize').value : 1; };
    var fee = function () { return !paid ? 0 : format() === 'team' ? ((e.teamFees || {})[size()] || 0) : (e.fee || 0); };
    var field = function (n, k, label, ph, type, mode) {
      var id = 'm' + n + k;
      return '<div>' + lbl(id, label) + '<input class="inp" id="' + id + '" name="member_' + n + '_' + k + '" data-n="' + n + '" data-k="' + k + '" type="' + type + '" inputmode="' + mode + '" autocomplete="off" placeholder="' + ph + '" value="' + esc((kept[n] && kept[n][k]) || '') + '">' + err + '</div>';
    };
    var render = function () {
      var team = format() === 'team', count = size(), html = '';
      if (rules) $('#teamBox').hidden = !team;
      $('#memTitle').textContent = team ? 'Team members' : 'Your details';
      $('#memHint').textContent = team ? 'Member 1 is the team leader. Every member needs their own details.' : 'We need these to confirm your entry.';
      for (var i = 1; i <= count; i++) html += '<div class="member-card"><h3>' + (team ? 'Member ' + i + (i === 1 ? ' <span class="chip-gold">Team leader</span>' : '') : 'Participant') + '</h3><div class="s-fields-grid">' +
        field(i, 'name', 'Full name', 'e.g. Amina Yusuf', 'text', 'text') + field(i, 'phone', 'Contact number', '03XX-XXXXXXX', 'tel', 'numeric') +
        field(i, 'cnic', 'CNIC', '12345-1234567-1', 'text', 'numeric') + field(i, 'email', 'Email', 'name@example.com', 'email', 'email') + '</div></div>';
      $('#members').innerHTML = html;
      $('#totalFee').textContent = paid ? C.money(fee()) : 'Free';
      $('#totalLabel').textContent = team && paid ? 'Total fee for the team of ' + count : 'Total fee';
    };
    var setErr = function (el, msg) {
      var out = el.parentNode.querySelector('.fld-err');
      el.classList.toggle('is-bad', !!msg); el.setAttribute('aria-invalid', msg ? 'true' : 'false');
      if (msg) el.setAttribute('aria-describedby', el.id + '-error'); else el.removeAttribute('aria-describedby');
      if (out) { out.id = el.id + '-error'; out.textContent = msg || ''; out.hidden = !msg; }
    };
    form.addEventListener('input', function (ev) {
      var t = ev.target;
      if (t.dataset.k) {
        if (t.dataset.k === 'cnic') t.value = fmtCnic(t.value);
        if (t.dataset.k === 'phone') t.value = fmtPhone(t.value);
        (kept[t.dataset.n] = kept[t.dataset.n] || {})[t.dataset.k] = t.value;
      }
      if (t.classList.contains('is-bad')) setErr(t, '');
    });
    form.addEventListener('change', function (ev) { if (ev.target.name === 'format' || ev.target.id === 'teamSize') { if (rules) setErr($('#teamSize'), ''); render(); } });
    C.acts['reg-copy'] = function () {
      var done = function () { C.toast('Account number copied.'); }, fail = function () { C.toast('Couldn’t copy. Select the number to copy it.'); };
      if (navigator.clipboard) navigator.clipboard.writeText(C.payment.number).then(done, fail); else fail();
    };
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var first = null, seen = {}, emails = {}, mark = function (el, m) { setErr(el, m); if (m && !first) first = el; };
      var team = format() === 'team', now = C.eventById(e.id);
      if (C.outcome(now, C.registered(e.id)) !== 'Register') return;
      if (team) {
        mark($('#teamName'), $('#teamName').value.trim() ? '' : 'Enter a team name.');
        mark($('#teamSize'), size() > C.seats(now) ? 'Only ' + C.seats(now) + ' seats remain.' : '');
      }
      $$('#members [data-k]').forEach(function (el) {
        var k = el.dataset.k, m = CHECK[k](el.value);
        if (!m && k === 'cnic') { var d = digits(el.value); if (seen[d]) m = 'This CNIC is already used by another member of the team.'; seen[d] = 1; }
        if (!m && k === 'email') { var a = el.value.trim().toLowerCase(); if (emails[a]) m = 'Use a different email for each member.'; emails[a] = 1; }
        mark(el, m);
      });
      if (paid) {
        mark($('#txnId'), $('#txnId').value.trim() ? '' : 'Enter the transaction ID.');
        var file = $('#shot').files[0];
        mark($('#shot'), !file ? 'Upload your payment screenshot.' : file.type.indexOf('image/') !== 0 ? 'The screenshot must be an image file.' : '');
      }
      if (first) { first.focus(); first.scrollIntoView({ block: 'center' }); return; }
      /* only names and the fee are remembered for the preview (no CNIC, phone or screenshot) */
      var names = $$('#members [data-k=name]').map(function (el) { return el.value.trim(); });
      if (paid) store.payments[e.id] = fee(); C.store.save();
      C.setRegistration(e.id, true, team ? { name: $('#teamName').value.trim(), members: names } : undefined); C.go('success/' + e.id);
    });
    if (state === 'Register') render();
  }

  /* =========================== SUCCESS =========================== */
  function success() {
    var e = C.eventById(params.get('id')), g = e ? C.group(e) : 'events';
    C.page = { active: g };
    if (!e || !C.registered(e.id)) { C.shell({ active: g, main: unavailable() }); return; }
    var team = store.teams[e.id];
    C.shell({ active: g, main: '<div class="s-wrap s-section"><section class="s-box s-success"><span>' + icon('check', 34) + '</span><p class="s-kicker">' + 'CONFIRMED</p><h1>' + C.flip('You’re in!', false) + '</h1>' +
      (store.payments[e.id] ? '<p><strong>Payment pending:</strong> ' + C.money(store.payments[e.id]) + ' will be checked by the organizers.</p>' : '') +
      '<p>Your demo registration for <strong>' + esc(e.title) + '</strong> is confirmed.</p><p>' + C.day(e.start) + ' · ' + C.time(e.start) + ' · ' + esc(e.venue) + '</p>' +
      (team ? '<section class="s-team-review"><strong>' + esc(team.name) + '</strong><ul>' + team.members.map(function (n, i) { return '<li>' + esc(n) + (i === 0 ? ' · Team lead' : '') + '</li>'; }).join('') + '</ul></section>' : '') +
      '<div>' + btn({ solid: true, attrs: 'data-act="calendar"', html: icon('calendar') + 'Add to calendar' }) + btn({ size: 'sm', variant: 'accent', attrs: 'data-act="go" data-to="registrations"', html: 'My Registrations' }) + '</div></section></div>' });
    C.acts.calendar = function () {                            /* downloads a .ics file */
      var esc2 = function (s) { return s.replace(/\\/g, '\\\\').replace(/\r?\n/g, '\\n').replace(/[,;]/g, '\\$&'); };
      var stamp = function (s) { return new Date(s).toISOString().replace(/[-:]|\.\d{3}/g, ''); };
      var data = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//CIS Community//Student Portal//EN', 'BEGIN:VEVENT', 'UID:' + e.id + '@cis-community', 'DTSTAMP:' + stamp(new Date().toISOString()), 'DTSTART:' + stamp(e.start), 'DTEND:' + stamp(e.end), 'SUMMARY:' + esc2(e.title), 'LOCATION:' + esc2(e.venue), 'END:VEVENT', 'END:VCALENDAR'].join('\r\n');
      var href = URL.createObjectURL(new Blob([data], { type: 'text/calendar;charset=utf-8' })), a = document.createElement('a');
      a.href = href; a.download = 'cis-activity.ics'; a.click(); setTimeout(function () { URL.revokeObjectURL(href); }, 1000);
    };
  }

  /* =========================== MY REGISTRATIONS =========================== */
  function registrations() {
    var tab = store.regTab || 'Upcoming';
    C.page = { active: 'registrations' };
    var main = C.heading('My Registrations', 'See what’s coming up and revisit activities you’ve attended.', 'YOUR CAMPUS PLANS') +
      '<section class="s-wrap s-section"><div class="s-chips s-reg-tabs" aria-label="Registration period" id="regTabs"></div><div id="regList"></div></section>';
    C.shell({ active: 'registrations', main: main });
    function paint() {
      $('#regTabs').innerHTML = ['Upcoming', 'Past'].map(function (t) { return btn({ size: 'sm', variant: 'accent', attrs: 'aria-pressed="' + (tab === t) + '" data-act="reg-tab" data-v="' + t + '"', html: t }); }).join('');
      var rows = C.events().filter(function (e) { return C.registered(e.id) && (tab === 'Past' ? C.isPast(e) : !C.isPast(e)); });
      $('#regList').innerHTML = rows.length ? '<div class="s-reg-list">' + rows.map(function (e) {
        return '<article class="s-box s-reg-row">' + C.poster(e.image || C.sampleImages[e.id]) + '<div><div class="s-tag-row">' + C.typeTag(e.kind) + C.badge(e.status) + '</div><h2><a href="' + C.url('detail/' + e.id) + '" data-back="registrations">' + esc(e.title) + '</a></h2><p>' + C.day(e.start) + ' · ' + esc(e.venue) + (store.payments[e.id] ? ' · Payment pending' : '') + '</p></div>' +
          (!C.isPast(e) ? btn({ variant: 'destructive', attrs: 'data-act="reg-cancel" data-id="' + e.id + '"', html: 'Cancel registration' }) : '') + '</article>';
      }).join('') + '</div>' : C.empty('No ' + tab.toLowerCase() + ' registrations', tab === 'Past' ? 'Past activities will appear here after you attend.' : 'Explore the calendar and register for an activity to see it here.', btn({ solid: true, attrs: 'data-act="go" data-to="events"', html: 'Browse events' }));
    }
    C.acts['reg-tab'] = function (el) { tab = store.regTab = el.dataset.v; C.store.save(); paint(); };
    document.addEventListener('click', function (ev) { if (ev.target.closest && ev.target.closest('[data-back]')) { store.backTo = 'registrations'; C.store.save(); } });
    C.acts['reg-cancel'] = function (el) {
      var e = C.eventById(el.dataset.id), team = store.teams[e.id];
      var dlg = C.dialog({ title: 'Cancel registration?', body: '<p>You’ll release ' + (team ? 'your team’s seats' : 'your seat') + ' for <strong>' + esc(e.title) + '</strong>. You can register again if seats are still available.</p><div class="s-modal-actions">' +
        btn({ size: 'sm', variant: 'accent', attrs: 'data-dlg-close', html: 'Keep registration' }) + btn({ size: 'sm', variant: 'destructive', attrs: 'data-act="reg-cancel-yes"', html: 'Cancel registration' }) + '</div>' });
      C.acts['reg-cancel-yes'] = function () { C.setRegistration(e.id, false); dlg.close(); paint(); C.toast('Registration cancelled. Seats released.'); };
    };
    paint();
  }

  /* =========================== LOGIN / SIGN UP =========================== */
  function auth(signup) {
    C.page = { active: signup ? 'signup' : 'login' };
    var fields = (signup ? [['name', 'Full name', 'text', 'name'], ['id', 'Student ID', 'text', 'off'], ['department', 'Department', 'text', 'organization'], ['phone', 'Phone', 'tel', 'tel']] : []).concat([['email', 'University email', 'email', 'email']]);
    var eye = '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 12S6 5 12 5s9.5 7 9.5 7S18 19 12 19s-9.5-7-9.5-7Z"/><circle cx="12" cy="12" r="2.5"/></svg>';
    var eyeOff = '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="m3 3 18 18M10.6 10.6a2 2 0 0 0 2.8 2.8M9 5.5a10 10 0 0 1 3-.5c6 0 9.5 7 9.5 7a16 16 0 0 1-2.6 3.4M6.2 6.2C3.8 8.2 2.5 12 2.5 12S6 19 12 19a10 10 0 0 0 5.2-1.8"/></svg>';
    var main = '<section class="s-auth s-wrap' + (signup ? '' : ' s-auth-login') + '"><div class="s-auth-art"><p class="s-kicker">CIS COMMUNITY · NEDUET</p><h1>Make more of campus.</h1><p>Your place to learn, compete, and meet the people building what’s next.</p></div>' +
      '<form class="s-box" id="authForm" novalidate>' + C.logoBox() + '<p class="s-kicker">STUDENT ACCESS</p><h2>' + (signup ? 'Create a student profile' : 'Welcome back') + '</h2>' +
      fields.map(function (f) { return '<label class="s-field">' + f[1] + '<input name="' + f[0] + '" type="' + f[2] + '" autocomplete="' + f[3] + '" aria-invalid="false"></label>'; }).join('') +
      '<div class="s-field"><label for="student-auth-password">Password</label><div class="s-password-control"><input id="student-auth-password" name="password" type="password" autocomplete="' + (signup ? 'new-password' : 'current-password') + '" aria-invalid="false">' +
      '<button type="button" aria-label="Show password" id="pwToggle">' + eye + '</button></div></div>' +
      btn({ solid: true, type: 'submit', html: signup ? 'Create profile' : 'Log in' }) +
      '<p>' + (signup ? 'Already have a profile?' : 'New here?') + ' <a href="' + C.url(signup ? 'login' : 'signup') + '">' + (signup ? 'Log in' : 'Sign up') + '</a></p>' +
      (signup ? '' : '<p>Organizer? <a href="' + C.ORGANIZER_URL + '">Login as Admin</a></p>') + '</form></section>';
    C.shell({ active: signup ? 'signup' : 'login', main: main });

    var form = $('#authForm'), pw = $('#student-auth-password'), tg = $('#pwToggle');
    tg.addEventListener('click', function () {
      var show = pw.type === 'password'; pw.type = show ? 'text' : 'password';
      tg.setAttribute('aria-label', show ? 'Hide password' : 'Show password'); tg.innerHTML = show ? eyeOff : eye;
    });
    form.addEventListener('submit', function (ev) {
      ev.preventDefault();
      var get = function (k) { return (form.elements[k].value || '').trim(); }, next = {};
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(get('email'))) next.email = 'Enter a valid university email.';
      if (get('password').length < 8) next.password = 'Enter at least 8 characters.';
      if (signup) {
        if (!get('name')) next.name = 'Enter your full name.'; if (!get('id')) next.id = 'Enter your student ID.'; if (!get('department')) next.department = 'Enter your department.';
        if (!/^\+?[\d\s-]{8,18}$/.test(get('phone'))) next.phone = 'Enter a valid phone number.';
      }
      $$('.s-error', form).forEach(function (x) { x.remove(); });
      ['name', 'id', 'department', 'phone', 'email', 'password'].forEach(function (k) {
        var el = form.elements[k]; if (!el) return;
        el.setAttribute('aria-invalid', String(!!next[k]));
        if (next[k]) { el.setAttribute('aria-describedby', 'auth-' + k); (k === 'password' ? el.closest('.s-field') : el.parentNode).insertAdjacentHTML('beforeend', '<span id="auth-' + k + '" class="s-error">' + icon('alert', 16) + next[k] + '</span>'); }
        else el.removeAttribute('aria-describedby');
      });
      var first = Object.keys(next)[0];
      if (first) { form.elements[first].focus(); return; }
      store.profile = signup ? { name: get('name'), email: get('email'), id: get('id'), department: get('department'), phone: get('phone'), program: '', year: '' } : Object.assign({}, C.studentDemo, { email: get('email') });
      store.signedIn = true; C.store.save(); C.go('home');
    });
  }

  /* =========================== ABOUT =========================== */
  function about() {
    C.page = { active: 'about' };
    C.shell({ active: 'about', main: C.heading('About CIS Community', 'A student-led tech community at NED University.') +
      '<section class="s-wrap s-section"><div class="s-box s-about"><h2>Learn together, build together</h2><p>From a first Git commit to a team’s final hackathon pitch, CIS Community gives students space to practise, collaborate and share what they’ve learned.</p>' +
      btn({ solid: true, attrs: 'data-act="go" data-to="events"', html: 'Browse events' }) + '</div></section>' });
  }

  ({ home: home, events: function () { listing('events'); }, competitions: function () { listing('competitions'); }, detail: detail, register: register, success: success,
     registrations: registrations, login: function () { auth(false); }, signup: function () { auth(true); }, about: about })[page]();
})();
