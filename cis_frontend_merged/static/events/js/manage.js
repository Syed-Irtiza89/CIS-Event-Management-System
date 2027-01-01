/* CIS Community · Organizer interface (Student 5)
   Plain JavaScript + Bootstrap. No build step. Every block is guarded, so a page only
   runs the code for elements it actually contains. */
(function () {
  'use strict';
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var RM = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var store = {
    get: function (k) { try { return localStorage.getItem(k); } catch (e) { return null; } },
    set: function (k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  };

  /* ---------- toasts from Django messages ---------- */
  $$('.cis-toast').forEach(function (t) { new bootstrap.Toast(t).show(); });

  /* ---------- sidebar collapse / mobile menu ---------- */
  var shell = $('#shell'), brandToggle = $('#brandToggle'), menuToggle = $('#menuToggle'), scrim = $('#scrim');
  if (shell && brandToggle) {
    if (store.get('cis-side') === '1' && innerWidth > 991) shell.classList.add('collapsed');
    var syncSidebarState = function () {
      var mobile = innerWidth <= 991;
      brandToggle.setAttribute('aria-expanded', mobile ? String(shell.classList.contains('menu-open')) : String(!shell.classList.contains('collapsed')));
      if (menuToggle) {
        menuToggle.setAttribute('aria-expanded', String(shell.classList.contains('menu-open')));
        menuToggle.setAttribute('aria-label', shell.classList.contains('menu-open') ? 'Close navigation menu' : 'Open navigation menu');
      }
    };
    brandToggle.addEventListener('click', function () {
      if (innerWidth <= 991) {
        shell.classList.remove('menu-open');
      } else {
        shell.classList.toggle('collapsed');
        store.set('cis-side', shell.classList.contains('collapsed') ? '1' : '0');
      }
      syncSidebarState();
    });
    if (menuToggle) menuToggle.addEventListener('click', function () {
      if (innerWidth > 991) return;
      shell.classList.toggle('menu-open');
      syncSidebarState();
    });
    if (scrim) scrim.addEventListener('click', function () {
      shell.classList.remove('menu-open');
      syncSidebarState();
    });
    window.addEventListener('resize', syncSidebarState);
    syncSidebarState();
  }

  /* ---------- confirm modal for forms with data-confirm ---------- */
  var cm = $('#confirmModal'), pendingForm = null;
  if (cm) {
    var modal = new bootstrap.Modal(cm);
    document.addEventListener('submit', function (e) {
      var f = e.target;
      if (f.matches && f.matches('form[data-confirm]') && !f.dataset.ok) {
        e.preventDefault(); pendingForm = f;
        $('#confirmText').textContent = f.dataset.confirm;
        modal.show();
      }
    });
    $('#confirmYes').addEventListener('click', function () {
      if (pendingForm) { pendingForm.dataset.ok = '1'; modal.hide(); pendingForm.submit(); }
    });
  }

  /* ---------- hover effects for gold / wipe buttons: remember where the cursor entered and left ---------- */
  $$('.btn-gold, .btn-wipe').forEach(function (b) {
    function pos(e) {
      var r = b.getBoundingClientRect();
      b.style.setProperty('--x', (e.clientX - r.left) + 'px');
      b.style.setProperty('--y', (e.clientY - r.top) + 'px');
    }
    b.addEventListener('pointerenter', pos);
    b.addEventListener('pointerleave', pos);
  });

  /* ---------- count-up numbers ---------- */
  $$('[data-count]').forEach(function (el) {
    var n = +el.dataset.count; if (RM || !n) return;
    var t0 = performance.now();
    (function f(t) { var p = Math.min((t - t0) / 1200, 1); el.textContent = Math.round(n * (1 - Math.pow(1 - p, 3))); if (p < 1) requestAnimationFrame(f); })(t0);
  });

  /* ---------- dashboard: tabs ---------- */
  $$('.tabs .tab').forEach(function (tab) {
    tab.addEventListener('click', function () {
      $$('.tabs .tab').forEach(function (t) { var on = t === tab; t.classList.toggle('on', on); t.setAttribute('aria-selected', on); });
      $$('[data-pane]').forEach(function (p) { p.hidden = p.dataset.pane !== tab.dataset.tab; });
    });
  });

  /* ---------- dashboard: calendar ---------- */
  var cal = $('#calendar');
  if (cal && $('#cal-data')) {
    var evs = JSON.parse($('#cal-data').textContent), byDate = {};
    evs.forEach(function (e) { (byDate[e.date] = byDate[e.date] || []).push(e); });
    var today = cal.dataset.today, cur = new Date(today + 'T00:00:00'), sel = today;
    var MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
    var pad = function (n) { return (n < 10 ? '0' : '') + n; };
    var key = function (d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()); };
    var renderCal = function () {
      var y = cur.getFullYear(), m = cur.getMonth();
      $('#calTitle').textContent = MONTHS[m] + ' ' + y;
      var html = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'].map(function (d) { return '<span class="dow">' + d + '</span>'; }).join('');
      var first = new Date(y, m, 1).getDay(), start = new Date(y, m, 1 - first);
      for (var i = 0; i < 42; i++) {
        var d = new Date(start.getFullYear(), start.getMonth(), start.getDate() + i), k = key(d);
        var cls = (d.getMonth() !== m ? 'out ' : '') + (byDate[k] ? 'has ' : '') + (k === sel ? 'sel ' : '') + (k === today ? 'today' : '');
        html += '<button type="button" class="' + cls + '" data-d="' + k + '" aria-label="' + k + '">' + d.getDate() + '</button>';
      }
      $('#calGrid').innerHTML = html; day();
    };
    var day = function () {
      var list = byDate[sel] || [], d = new Date(sel + 'T00:00:00'), box = $('#calDay');
      var head = '<b>' + d.getDate() + ' ' + MONTHS[d.getMonth()].slice(0, 3) + '</b>';
      box.innerHTML = head + (list.length ? list.map(function (e) { return '<a href="' + e.url + '">' + e.title.replace(/</g, '&lt;') + ' ›</a>'; }).join('') : 'No activities scheduled.');
    };
    $('#calGrid').addEventListener('click', function (e) { var b = e.target.closest('button[data-d]'); if (b) { sel = b.dataset.d; renderCal(); } });
    $('#calPrev').addEventListener('click', function () { cur = new Date(cur.getFullYear(), cur.getMonth() - 1, 1); renderCal(); });
    $('#calNext').addEventListener('click', function () { cur = new Date(cur.getFullYear(), cur.getMonth() + 1, 1); renderCal(); });
    renderCal();
  }

  /* ---------- events & competitions list: open card, filters ---------- */
  var grid = $('#evGrid');
  if (grid) {
    var cards = $$('.ev-card', grid), f = { type: '', status: '', q: '' };
    var seg = $('#typeSeg'); f.type = seg ? (seg.dataset.initial || '') : '';
    var qIn = $('#evSearch'); f.q = (qIn && qIn.value || '').trim().toLowerCase();
    var apply = function () {
      var shown = 0, openOk = false;
      cards.forEach(function (c) {
        var ok = (!f.type || c.dataset.type === f.type) && (!f.status || c.dataset.status === f.status) && (!f.q || c.dataset.title.indexOf(f.q) > -1);
        c.hidden = !ok; if (ok) { shown++; if (c.classList.contains('is-open')) openOk = true; }
      });
      if (!openOk) { var first = cards.filter(function (c) { return !c.hidden; })[0]; cards.forEach(function (c) { c.classList.toggle('is-open', c === first); }); }
      $('#evCount').textContent = shown + ' ' + (shown === 1 ? 'activity' : 'activities');
      $('#evEmpty').hidden = shown > 0;
    };
    grid.addEventListener('click', function (e) {
      var mini = e.target.closest('.ev-mini'); if (!mini) return;
      var card = mini.closest('.ev-card'); cards.forEach(function (c) { c.classList.toggle('is-open', c === card); });
      card.scrollIntoView({ behavior: RM ? 'auto' : 'smooth', block: 'nearest' });
    });
    if (seg) seg.addEventListener('click', function (e) {
      var b = e.target.closest('button[data-type]'); if (!b) return;
      $$('button', seg).forEach(function (x) { x.classList.toggle('on', x === b); }); f.type = b.dataset.type; apply();
    });
    $$('.status-chips .sc').forEach(function (b) {
      b.addEventListener('click', function () { $$('.status-chips .sc').forEach(function (x) { x.classList.toggle('on', x === b); }); f.status = b.dataset.status; apply(); });
    });
    if (qIn) qIn.addEventListener('input', function () { f.q = qIn.value.trim().toLowerCase(); apply(); });
    var clear = function () {
      f = { type: '', status: '', q: '' }; if (qIn) qIn.value = '';
      $$('button', seg).forEach(function (x, i) { x.classList.toggle('on', i === 0); });
      $$('.status-chips .sc').forEach(function (x, i) { x.classList.toggle('on', i === 0); }); apply();
    };
    $('#clearFilters').addEventListener('click', clear); $('#emptyClear').addEventListener('click', clear);
    apply();
  }

  /* ---------- create / edit form ---------- */
  var form = $('#activityForm');
  if (form) {
    var evCats = form.dataset.eventCats.split('|'), compCats = form.dataset.compCats.split('|'), spkCats = form.dataset.speakerCats.split('|');
    var typeVal = function () { return $('input[name=type]:checked', form).value; };
    var catSel = $('#f_category'), g = function (id) { return document.getElementById(id); };
    var fillCats = function (keep) {
      var list = typeVal() === 'Competition' ? compCats : evCats, cur = keep || catSel.value;
      catSel.innerHTML = list.map(function (c) { return '<option' + (c === cur ? ' selected' : '') + '>' + c + '</option>'; }).join('');
    };
    var money = function (n) { return 'PKR ' + Number(n || 0).toLocaleString('en-US'); };
    var fees = {};                                  // typed team fees, kept when min/max change
    var num = function (id) { var v = parseInt(g(id).value, 10); return isNaN(v) ? 0 : v; };
    var sizesOk = function () { var a = num('f_tmin'), b = num('f_tmax'); return a >= 2 && b >= a && b <= 10; };
    var buildFees = function () {
      var box = g('feeRows'), html = '';
      if (sizesOk()) for (var n = num('f_tmin'); n <= num('f_tmax'); n++) {
        html += '<div class="fee-row"><label for="tf_' + n + '">Team of ' + n + '</label><div class="prefix"><span>PKR</span>' +
          '<input class="inp" id="tf_' + n + '" name="team_fee_' + n + '" data-size="' + n + '" type="number" min="1" value="' + (fees[n] || '') + '"></div></div>';
      }
      box.innerHTML = html || '<p class="muted m-0">Enter a valid team size range to set prices.</p>';
    };
    var options = function () {                     // [{label, amount}] for the preview chips
      var o = [];
      if (g('allowInd').checked) o.push({ label: 'Individual', amount: g('f_indfee').value });
      if (g('allowTeams').checked && sizesOk()) for (var n = num('f_tmin'); n <= num('f_tmax'); n++) o.push({ label: 'Team of ' + n, amount: fees[n] });
      return o;
    };
    var fmtDT = function (v) { if (!v) return ''; var d = new Date(v); return isNaN(d) ? '' : d.toLocaleString('en-GB', { day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' }); };
    var step = function () {                       // keep the numbered circles in order
      var n = 3; if (!g('speakerCard').hidden) { g('speakerCard').querySelector('.step-n').textContent = n++; }
      g('feeStep').textContent = n++; g('schedStep').textContent = n;
    };
    var sync = function () {
      var isComp = typeVal() === 'Competition', cat = catSel.value;
      g('partBox').hidden = !isComp;
      g('feeTitle').textContent = isComp ? 'Participation & registration fee' : 'Registration fee';
      g('feeSub').textContent = isComp ? 'Who can take part and what it costs.' : 'Is this activity free or paid?';
      var allowT = isComp && g('allowTeams').checked;
      g('teamSizeBox').hidden = !allowT;
      var needSpk = !isComp && spkCats.indexOf(cat) > -1;
      g('speakerCard').hidden = !needSpk; g('speakerKind').textContent = cat.toLowerCase();
      if (needSpk && !$$('#speakerList [data-row]').length) addSpeaker();
      var paid = $('input[name=fee_mode]:checked', form).value === 'paid';
      g('paidBox').hidden = !paid; g('freeNote').hidden = paid;
      g('feeSingle').hidden = isComp; g('feeInd').hidden = !(isComp && g('allowInd').checked); g('feeTeams').hidden = !allowT;
      if (allowT) buildFees();
      g('schedBox').hidden = !g('schedSwitch').checked;
      step(); preview();
    };
    var addSpeaker = function () { g('speakerList').appendChild(document.importNode(g('tplSpeaker').content, true)); };
    var addRow = function () { g('schedList').appendChild(document.importNode(g('tplRow').content, true)); };
    var preview = function () {
      var isComp = typeVal() === 'Competition';
      g('pvType').innerHTML = '<svg><use href="#i-' + (isComp ? 'trophy' : 'calendar') + '"/></svg>' + (isComp ? 'Competition' : 'Event');
      g('pvCat').textContent = catSel.value;
      g('pvTitle').textContent = g('f_title').value || 'Your activity title';
      g('pvShort').textContent = g('f_short').value || 'A short summary will help students understand what to expect.';
      var s = fmtDT(g('f_start').value); g('pvDate').textContent = s || 'Date and time';
      g('pvVenue').textContent = g('f_venue').value || 'Venue';
      g('pvSeats').textContent = (g('f_cap').value || '0') + ' seats';
      var dl = fmtDT(g('f_dl').value); g('pvDl').textContent = dl ? 'Register by ' + dl : 'Registration deadline';
      var paid = $('input[name=fee_mode]:checked', form).value === 'paid', fee = g('pvFee');
      var ob = g('pvOpts'), ops = isComp ? options() : [];
      if (isComp && paid) {
        var amts = ops.map(function (o) { return +o.amount || 0; });
        fee.textContent = !ops.length ? 'PKR 0' : ops.length > 1 ? 'From ' + money(Math.min.apply(null, amts)) : money(amts[0]);
      } else fee.textContent = paid ? money(g('f_fee').value) : 'Free';
      fee.classList.toggle('paid', paid);
      ob.hidden = !isComp;
      if (isComp) {
        var chips = ops.map(function (o) { return '<span class="chip chip-o">' + o.label + (paid ? ' · ' + money(o.amount) : '') + '</span>'; });
        if (g('allowTeams').checked && sizesOk()) chips.push('<span class="chip chip-cyan">Teams of ' + num('f_tmin') + ' to ' + num('f_tmax') + ' members</span>');
        ob.innerHTML = chips.join('');
      }
      var pay = g('pvPay'); pay.hidden = !paid;
      if (paid) pay.querySelector('span').textContent = (g('f_method').value || 'Pay') + ' · upload a screenshot to confirm';
      var sp = $('input[name=speaker_name]', g('speakerList')), spBox = g('pvSpeaker'), show = !g('speakerCard').hidden && sp && sp.value.trim();
      spBox.hidden = !show; if (show) spBox.querySelector('span').textContent = 'Speaker: ' + sp.value.trim();
    };
    var readImg = function (inp, label, apply) {
      inp.addEventListener('change', function () {
        var file = inp.files[0]; if (!file) return;
        if (file.size > 2 * 1024 * 1024) { alert('Keep the image under 2 MB.'); inp.value = ''; return; }
        g(label).textContent = file.name;
        var r = new FileReader(); r.onload = function () { apply(r.result); }; r.readAsDataURL(file);
      });
    };
    var img = g('pvImg'), cardSrc = '', banSrc = '';
    var setImg = function () { var s = banSrc || cardSrc; img.style.backgroundImage = s ? 'url("' + s + '")' : ''; };
    readImg(g('f_card'), 'cardName', function (s) { cardSrc = s; setImg(); });
    readImg(g('f_ban'), 'banName', function (s) { banSrc = s; setImg(); });

    $$('input[name=type]', form).forEach(function (r) { r.addEventListener('change', function () { fillCats(); sync(); }); });
    catSel.addEventListener('change', sync);
    $$('input[name=fee_mode]', form).forEach(function (r) { r.addEventListener('change', sync); });
    g('allowInd').addEventListener('change', sync); g('allowTeams').addEventListener('change', sync);
    ['f_tmin', 'f_tmax'].forEach(function (id) { g(id).addEventListener('input', buildFees); });
    g('feeRows').addEventListener('input', function (e) { if (e.target.dataset.size) fees[e.target.dataset.size] = e.target.value; });
    g('schedSwitch').addEventListener('change', function () { if (g('schedSwitch').checked && !$$('#schedList [data-row]').length) addRow(); sync(); });
    g('addSpeaker').addEventListener('click', function () { addSpeaker(); });
    g('addRow').addEventListener('click', addRow);
    form.addEventListener('click', function (e) { var rm = e.target.closest('[data-remove]'); if (rm) { rm.closest('[data-row]').remove(); preview(); } });
    form.addEventListener('input', function (e) { if (e.target.classList) e.target.classList.remove('is-bad'); preview(); });

    /* light client-side check; the server (Django) is the real validator */
    form.addEventListener('submit', function (e) {
      var bad = null;
      $$('.inp', form).forEach(function (i) { i.classList.remove('is-bad'); });
      var must = ['f_title', 'f_venue', 'f_cap', 'f_start', 'f_end', 'f_dl'];
      var isComp = typeVal() === 'Competition', paid = $('input[name=fee_mode]:checked', form).value === 'paid', msg = '';
      if (paid) must = must.concat(['f_acctitle', 'f_accnum', 'f_bank']);
      if (paid && !isComp) must.push('f_fee');
      must.forEach(function (id) { var el = g(id); if (!el.value.trim()) { el.classList.add('is-bad'); bad = bad || el; } });
      var flag = function (el, m) { if (el) el.classList.add('is-bad'); bad = bad || el || g('allowInd'); msg = msg || m; };
      if (paid && !isComp && g('f_fee').value.trim() && !(+g('f_fee').value > 0)) flag(g('f_fee'), 'The fee must be more than 0.');
      if (isComp) {
        var ind = g('allowInd').checked, tm = g('allowTeams').checked;
        if (!ind && !tm) flag(null, 'Allow individual participants, groups / teams, or both.');
        if (tm) {
          if (num('f_tmin') < 2) flag(g('f_tmin'), 'Minimum team size must be at least 2.');
          else if (num('f_tmax') < num('f_tmin')) flag(g('f_tmax'), 'Maximum team size cannot be below the minimum.');
          else if (num('f_tmax') > 10) flag(g('f_tmax'), 'Maximum team size cannot be more than 10.');
        }
        if (paid) {
          if (ind && !(+g('f_indfee').value > 0)) flag(g('f_indfee'), 'Enter an individual fee above 0.');
          if (tm && sizesOk()) $$('#feeRows .inp').forEach(function (i) { if (!(+i.value > 0)) flag(i, 'Enter a fee above 0 for every team size.'); });
        }
      }
      g('partErr').textContent = msg; g('partErr').hidden = !msg;
      if (!g('speakerCard').hidden && !$$('input[name=speaker_name]', form).some(function (i) { return i.value.trim(); })) {
        var first = $('input[name=speaker_name]', form); if (first) { first.classList.add('is-bad'); bad = bad || first; }
      }
      if (bad) { e.preventDefault(); bad.focus(); bad.scrollIntoView({ block: 'center', behavior: RM ? 'auto' : 'smooth' }); }
    });
    fillCats(catSel.dataset.selected || undefined); sync();
  }

  /* ---------- participants ---------- */
  var pick = $('#pickEvent');
  if (pick) pick.addEventListener('change', function () { location.href = pick.value; });
  var table = $('#pTable');
  if (table) {
    var pf = { pay: '', q: '' };
    var run = function () {
      var shown = 0;
      $$('tbody tr[data-pay]', table).forEach(function (tr) {
        var ok = (!pf.pay || tr.dataset.pay === pf.pay) && (!pf.q || tr.dataset.search.indexOf(pf.q) > -1);
        tr.hidden = !ok; if (ok) shown++;
      });
      $('#pNone').hidden = shown > 0 || !$$('tbody tr[data-pay]', table).length;
    };
    $$('.status-chips .sc[data-pay]').forEach(function (b) {
      b.addEventListener('click', function () { $$('.status-chips .sc').forEach(function (x) { x.classList.toggle('on', x === b); }); pf.pay = b.dataset.pay; run(); });
    });
    var ps = $('#pSearch'); if (ps) ps.addEventListener('input', function () { pf.q = ps.value.trim().toLowerCase(); run(); });
    var regs = $('#regData') ? JSON.parse($('#regData').textContent) : [], byId = {};
    regs.forEach(function (r) { byId[r.id] = r; });
    var mm = $('#membersModal'), mmod = mm && new bootstrap.Modal(mm);
    table.addEventListener('click', function (e) {          // Members: full details are shown only here
      var b = e.target.closest('[data-members]'); if (!b || !mmod) return;
      var r = byId[b.dataset.members]; if (!r) return;
      $('#membersTitle').textContent = r.team;
      $('#membersMeta').textContent = r.size + ' members · ' + 'PKR ' + r.total.toLocaleString('en-US') + ' total';
      var list = $('#membersList'); list.textContent = '';
      r.members.forEach(function (m) {
        var li = document.createElement('li'); li.className = 'mem-item';
        var h = document.createElement('b'); h.textContent = m.name;
        if (m.leader) { var c = document.createElement('span'); c.className = 'chip chip-gold'; c.textContent = 'Team leader'; h.appendChild(c); }
        li.appendChild(h);
        [['Contact', m.phone], ['CNIC', m.cnic], ['Email', m.email]].forEach(function (p) {
          var sp = document.createElement('span'), i = document.createElement('i'); i.textContent = p[0] + ': '; sp.appendChild(i); sp.appendChild(document.createTextNode(p[1])); li.appendChild(sp);
        });
        list.appendChild(li);
      });
      mmod.show();
    });
    var ex = $('#exportCsv');                               // one line per member
    if (ex) ex.addEventListener('click', function () {
      var q = function (v) { v = String(v); return /[",\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v; };
      var lines = [['Team name', 'Member name', 'Phone', 'CNIC', 'Email', 'Payment status', 'Total fee (PKR)'].join(',')];
      regs.forEach(function (r) { r.members.forEach(function (m) { lines.push([r.team, m.name, m.phone, m.cnic, m.email, r.pay, r.total].map(q).join(',')); }); });
      var url = URL.createObjectURL(new Blob(['\ufeff' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8' })), a = document.createElement('a');
      a.href = url; a.download = 'participants.csv'; document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url);
    });
    var pm = $('#proofModal');
    if (pm) {
      var pmod = new bootstrap.Modal(pm);
      table.addEventListener('click', function (e) {
        var b = e.target.closest('[data-proof]'); if (!b) return;
        $('#proofTitle').textContent = 'Payment proof · ' + b.dataset.name;
        $('#proofMeta').textContent = b.dataset.amount + (b.dataset.txn ? ' · Transaction ' + b.dataset.txn : '');
        var box = $('#proofBox'); box.textContent = '';
        if (b.dataset.img) { var im = document.createElement('img'); im.src = b.dataset.img; im.alt = 'Uploaded payment screenshot'; box.appendChild(im); }
        else box.textContent = 'Sample screenshot placeholder. The student’s uploaded image appears here.';
        pmod.show();
      });
    }
  }
})();
