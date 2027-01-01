/* CIS Community · Student registration (demo handoff for Student 4)
   Plain JavaScript. Sample events below stand in for the Event / TeamFee data; the submit only shows a toast. */
(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var PAY = { method: 'Bank transfer', bank: 'Standard Chartered', title: 'CIS Community NEDUET', number: 'PK36 SCBL 0000 0011 2345 6702', instr: 'Send the fee, then upload the screenshot while registering.' };
  var EVENTS = {
    hackathon: { title: 'CIS Hackathon 2026', sub: 'Main Hall · 19 Dec 2026', individual: false, teams: true, min: 2, max: 4, paid: true, indFee: 0, teamFees: { 2: 1000, 3: 1400, 4: 1800 }, pay: PAY },
    codesprint: { title: 'CodeSprint Karachi', sub: 'Lab 3 · Individual or team', individual: true, teams: true, min: 2, max: 3, paid: false, indFee: 0, teamFees: {} },
    seminar: { title: 'AI Seminar: Beyond the Hype', sub: 'Auditorium B · 28 Dec 2026', individual: true, teams: false, min: 2, max: 2, paid: true, indFee: 500, teamFees: {}, pay: PAY }
  };
  var id = new URLSearchParams(location.search).get('id'), ev = EVENTS[id] || EVENTS.hackathon;
  var form = $('#regForm'), kept = [];                         // kept: typed member values survive size changes
  var money = function (n) { return 'PKR ' + Number(n || 0).toLocaleString('en-US'); };
  var digits = function (v) { return String(v).replace(/\D/g, ''); };

  $('#evTitle').textContent = ev.title; $('#evSub').textContent = ev.sub; document.title = 'Register · ' + ev.title;

  /* format choice: only the allowed formats; a single one is preselected */
  var formats = [];
  if (ev.individual) formats.push(['individual', 'Individual']);
  if (ev.teams) formats.push(['team', 'Group / team']);
  $('#fmtPick').innerHTML = formats.map(function (f, i) {
    return '<label><input type="radio" name="format" value="' + f[0] + '"' + (formats.length === 1 || i === 0 ? ' checked' : '') + '><span>' + f[1] + '</span></label>';
  }).join('');
  if (formats.length === 1) { $('#fmtPick').style.gridTemplateColumns = '1fr'; }
  $('#teamSize').innerHTML = (function () { var o = ''; for (var n = ev.min; n <= ev.max; n++) o += '<option value="' + n + '">' + n + ' members</option>'; return o; })();

  var format = function () { return $('input[name=format]:checked', form).value; };
  var size = function () { return format() === 'team' ? +$('#teamSize').value : 1; };
  var fee = function () { return !ev.paid ? 0 : format() === 'team' ? (ev.teamFees[size()] || 0) : ev.indFee; };

  var field = function (n, k, label, ph, type, mode) {
    var v = (kept[n] && kept[n][k]) || '';
    return '<div class="col-md-6"><label class="lbl" for="m' + n + k + '">' + label + ' <i>*</i></label>' +
      '<input class="inp" id="m' + n + k + '" name="member_' + n + '_' + k + '" data-n="' + n + '" data-k="' + k + '" type="' + (type || 'text') + '" inputmode="' + (mode || 'text') + '" autocomplete="off" placeholder="' + ph + '" value="' + v + '"><span class="fld-err" hidden></span></div>';
  };
  var render = function () {
    var team = format() === 'team', n = size(), html = '';
    $('#teamBox').hidden = !team;
    $('#memTitle').textContent = team ? 'Team members' : 'Your details';
    $('#memHint').textContent = team ? 'Member 1 is the team leader. Every member needs their own details.' : 'We need these to confirm your entry.';
    for (var i = 1; i <= n; i++) {
      html += '<div class="member-card"><h4>' + (team ? 'Member ' + i + (i === 1 ? ' <span class="chip chip-gold">Team leader</span>' : '') : 'Participant') + '</h4><div class="row g-3">' +
        field(i, 'name', 'Full name', 'e.g. Amina Yusuf') + field(i, 'phone', 'Contact number', '03XX-XXXXXXX', 'tel', 'numeric') +
        field(i, 'cnic', 'CNIC', '12345-1234567-1', 'text', 'numeric') + field(i, 'email', 'Email', 'name@example.com', 'email', 'email') + '</div></div>';
    }
    $('#members').innerHTML = html;
    total();
  };
  var total = function () {
    $('#totalFee').textContent = ev.paid ? money(fee()) : 'Free';
    $('#totalLine').firstElementChild.textContent = format() === 'team' && ev.paid ? 'Total fee for the team of ' + size() : 'Total fee';
  };

  /* payment card */
  if (ev.paid) {
    $('#payCard').hidden = false;
    var p = ev.pay, rows = [['Method', p.method], ['Bank / wallet', p.bank], ['Account title', p.title]];
    $('#payList').innerHTML = rows.map(function (r) { return '<div><dt>' + r[0] + '</dt><dd>' + r[1] + '</dd></div>'; }).join('') +
      '<div><dt>Account number</dt><dd class="acct-row"><span class="mono">' + p.number + '</span><button type="button" class="pill-btn dark sm" id="copyAcct"><svg><use href="#i-copy"/></svg><span>Copy</span></button></dd></div>' +
      '<div><dt>Instructions</dt><dd>' + p.instr + '</dd></div>';
    $('#copyAcct').addEventListener('click', function () {
      var b = this, done = function () { b.lastElementChild.textContent = 'Copied'; setTimeout(function () { b.lastElementChild.textContent = 'Copy'; }, 1800); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(p.number).then(done, done); else done();
    });
  }

  /* input formatting */
  var fmtCnic = function (v) { var d = digits(v).slice(0, 13); return d.length > 12 ? d.slice(0, 5) + '-' + d.slice(5, 12) + '-' + d.slice(12) : d.length > 5 ? d.slice(0, 5) + '-' + d.slice(5) : d; };
  var fmtPhone = function (v) { var d = digits(v).slice(0, 11); return d.length > 4 ? d.slice(0, 4) + '-' + d.slice(4) : d; };
  var setErr = function (el, msg) {
    var e = el.parentNode.querySelector('.fld-err');
    el.classList.toggle('is-bad', !!msg); el.setAttribute('aria-invalid', msg ? 'true' : 'false');
    if (e) { e.textContent = msg || ''; e.hidden = !msg; }
  };
  form.addEventListener('input', function (e) {
    var t = e.target;
    if (t.dataset && t.dataset.k) {
      if (t.dataset.k === 'cnic') t.value = fmtCnic(t.value);
      if (t.dataset.k === 'phone') t.value = fmtPhone(t.value);
      (kept[t.dataset.n] = kept[t.dataset.n] || {})[t.dataset.k] = t.value;
    }
    if (t.classList.contains('is-bad')) setErr(t, '');
  });
  form.addEventListener('change', function (e) { if (e.target.name === 'format' || e.target.id === 'teamSize') render(); });

  /* validation */
  var check = {
    name: function (v) { return v.trim().length < 2 ? 'Enter the full name.' : ''; },
    phone: function (v) { var d = digits(v); return d.length !== 11 || d.slice(0, 2) !== '03' ? 'Use 11 digits starting with 03, like 0300-1234567.' : ''; },
    cnic: function (v) { return digits(v).length !== 13 ? 'CNIC must have 13 digits, like 12345-1234567-1.' : ''; },
    email: function (v) { return !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.trim()) ? 'Enter a valid email address.' : ''; }
  };
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    var first = null, seen = {}, mark = function (el, m) { setErr(el, m); if (m && !first) first = el; };
    if (format() === 'team') mark($('#teamName'), $('#teamName').value.trim() ? '' : 'Enter a team name.'); else setErr($('#teamName'), '');
    $$('#members [data-k]').forEach(function (el) { mark(el, check[el.dataset.k](el.value)); });
    $$('#members [data-k=cnic]').forEach(function (el) {         // the same CNIC cannot appear twice in one team
      var d = digits(el.value); if (d.length !== 13) return;
      if (seen[d]) mark(el, 'This CNIC is already used by another member of the team.'); else seen[d] = 1;
    });
    if (ev.paid) {
      mark($('#txnId'), $('#txnId').value.trim() ? '' : 'Enter the transaction ID.');
      mark($('#shot'), $('#shot').files.length ? '' : 'Upload your payment screenshot.');
    }
    if (first) { first.focus(); first.scrollIntoView({ block: 'center' }); return; }
    new bootstrap.Toast($('#demoToast')).show();
  });
  render();
})();
