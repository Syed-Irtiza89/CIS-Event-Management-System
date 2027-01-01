/* ==========================================================================
   CIS Community · Student site · shared parts (Student 4)
   Plain JavaScript. Header, footer, menus, pop-ups, share window, toast, buttons.
   In Django: header and footer become includes (partials/header.html, partials/footer.html).
   ========================================================================== */
(function () {
  'use strict';
  var C = window.CIS, esc = C.esc, icon = C.icon;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  C.$ = $; C.$$ = $$;
  C.reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  C.acts = {};                       /* click handlers, filled by each page: data-act="name" */
  C.page = { listing: false, key: 'home' };

  /* ---------- liquid button ---------- */
  var inkId = 0;
  C.btn = function (o) {
    o = o || {};
    var variant = o.variant || 'default', size = o.size || 'default';
    var cls = 'liquid liquid-' + variant + ' liquid-size-' + size + (o.solid ? ' liquid-solid' : '') + (o.cls ? ' ' + o.cls : '');
    return '<button type="' + (o.type || 'button') + '" class="' + cls + '"' + (o.disabled ? ' disabled' : '') + (o.attrs ? ' ' + o.attrs : '') + '>' + '<span>' + (o.html || '') + '</span></button>';
  };
  document.addEventListener('pointerover', function (e) {
    var b = e.target.closest && e.target.closest('.liquid');
    if (!b || (e.relatedTarget && b.contains(e.relatedTarget))) return;
    var r = b.getBoundingClientRect();
    b.style.setProperty('--ink-x', ((e.clientX - r.left) / r.width) * 100 + '%');
    b.style.setProperty('--ink-y', ((e.clientY - r.top) / r.height) * 100 + '%');
  });

  /* ---------- flipping letters ---------- */
  C.flip = function (text, loop) {
    loop = loop !== false; var i = 0;
    return '<span class="flip-text" aria-label="' + esc(text) + '"><span aria-hidden="true">' + text.split(' ').map(function (word, w) {
      return '<span>' + (w > 0 ? ' ' : '') + '<span class="flip-word">' + Array.from(word).map(function (ch) {
        return '<span style="--flip-delay:' + (i++ * 34) + 'ms;--flip-count:' + (loop ? 'infinite' : '1') + ';--flip-duration:' + (loop ? '4s' : '.85s') + '">' + esc(ch) + '</span>';
      }).join('') + '</span></span>';
    }).join('') + '</span></span>';
  };

  /* ---------- small pieces used on many pages ---------- */
  C.badge = function (status) { return '<span class="badge badge-' + status.toLowerCase() + '">' + status + '</span>'; };
  C.typeTag = function (kind) { return '<span class="type-tag ' + kind.toLowerCase() + '">' + icon(kind === 'Event' ? 'calendar' : 'trophy', 12) + kind + '</span>'; };
  C.progress = function (value, max, gold) { return '<div class="progress"><span class="' + (gold ? 'gold' : '') + '" style="width:' + Math.min(100, value / max * 100) + '%"></span></div>'; };
  C.poster = function (src, cls, children) {
    return '<div class="s-poster ' + (cls || '') + '">' + (src ? '<img src="' + esc(src) + '" alt="" onerror="this.remove()">' : '') + (children || '') + '</div>';
  };
  C.logoBox = function () { return '<div class="s-logo"><img src="' + C.logo + '" alt="CIS Community NEDUET"></div>'; };
  C.empty = function (title, copy, action) { return '<div class="s-empty s-box">' + icon('calendar', 30) + '<h2>' + title + '</h2><p>' + copy + '</p>' + (action || '') + '</div>'; };
  C.heading = function (title, copy, kicker) {
    return '<section class="s-page-hero"><div class="s-wrap"><div class="s-crumb"><a href="' + C.url('home') + '">Home</a>' + icon('chevron', 14) + '<span>' + title + '</span></div><p class="s-kicker">' + (kicker || 'CIS COMMUNITY') + '</p><h1>' + title + '</h1><p>' + copy + '</p></div></section>';
  };

  /* ---------- countdown ---------- */
  C.count = function (until, compact) {
    var seconds = Math.max(0, Math.floor((Date.parse(until) - Date.now()) / 1000));
    var parts = [[Math.floor(seconds / 86400), 'days'], [Math.floor(seconds / 3600) % 24, 'hrs'], [Math.floor(seconds / 60) % 60, 'min'], [seconds % 60, 'sec']];
    return '<div class="s-count" data-until="' + until + '"' + (compact ? ' data-compact="1"' : '') + ' aria-label="' + parts[0][0] + ' days, ' + parts[1][0] + ' hours, ' + parts[2][0] + ' minutes">' +
      parts.slice(0, compact ? 3 : 4).map(function (p) { return '<div><strong>' + String(p[0]).padStart(2, '0') + '</strong><span>' + p[1] + '</span></div>'; }).join('') + '</div>';
  };
  setInterval(function () {
    $$('.s-count').forEach(function (el) {
      var fresh = document.createElement('div'); fresh.innerHTML = C.count(el.dataset.until, !!el.dataset.compact);
      el.outerHTML = fresh.firstChild.outerHTML;
    });
  }, 1000);

  /* ---------- pop-up window (native <dialog>) ---------- */
  var dlgId = 0;
  C.dialog = function (o) {
    var d = document.createElement('dialog'), tid = 'dlg-title-' + (++dlgId), closed = false;
    var prevFocus = document.activeElement, before = document.body.style.overflow;
    d.setAttribute('aria-labelledby', tid);
    d.className = 'student-dialog' + (o.sheet ? ' student-sheet' : '') + (o.theme === 'dark' ? ' student-dialog-dark' : '');
    var api = {
      el: d,
      render: function (title, body) {
        d.innerHTML = '<div class="student-dialog-inner"><header><h2 id="' + tid + '">' + esc(title) + '</h2>' + C.btn({ size: 'icon', variant: o.theme === 'dark' ? 'dark' : 'accent', attrs: 'aria-label="Close dialog" data-dlg-close', html: '×' }) + '</header>' + body + '</div>';
      },
      close: function () {
        if (closed) return; closed = true;
        try { d.close(); } catch (e) { /* already closed */ }
        d.remove(); document.body.style.overflow = before;
        if (prevFocus && prevFocus.focus) prevFocus.focus();
        if (o.onClose) o.onClose();
      }
    };
    api.render(o.title, o.body || '');
    d.addEventListener('cancel', function (e) { e.preventDefault(); api.close(); });
    d.addEventListener('click', function (e) { if (e.target === d || (e.target.closest && e.target.closest('[data-dlg-close]'))) api.close(); });
    $('#student-root').appendChild(d); d.showModal(); document.body.style.overflow = 'hidden';
    return api;
  };

  /* ---------- toast ---------- */
  var toastTimer;
  C.toast = function (text) {
    var old = $('.s-toast'); if (old) old.remove();
    var t = document.createElement('div'); t.className = 's-toast'; t.setAttribute('role', 'status');
    t.innerHTML = icon('check') + esc(text) + C.btn({ size: 'icon', variant: 'dark', attrs: 'aria-label="Dismiss notification" data-act="toast-close"', html: '×' });
    $('#student-root').appendChild(t);
    clearTimeout(toastTimer); toastTimer = setTimeout(function () { t.remove(); }, 3500);
  };
  C.acts['toast-close'] = function () { var t = $('.s-toast'); if (t) t.remove(); };

  /* ---------- navigation pieces ---------- */
  var NAV = [['events', 'Events'], ['competitions', 'Competitions'], ['registrations', 'My Registrations']];
  function navLinks(active, mobile, signedIn) {
    return NAV.filter(function (l) { return !(mobile && signedIn && l[0] === 'registrations'); }).map(function (l) {
      return '<a href="' + C.url(l[0]) + '"' + (active === l[0] ? ' aria-current="page"' : '') + '>' + l[1] + '</a>';
    }).join('');
  }
  function accountOptions(p) {
    return '<div class="s-account-options"><div class="s-account-identity"><strong>' + esc(p.name) + '</strong><span>' + esc(p.email) + '</span></div><a href="' + C.url('registrations') + '">My Registrations</a><button type="button" data-act="logout">Log out</button></div>';
  }
  function loginOptions() {
    return '<div class="s-account-options"><a href="' + C.url('login') + '">Login as Student</a><a href="' + C.ORGANIZER_URL + '">Login as Admin</a></div>';
  }
  C.acts.logout = function () {
    if (window.CIS_DJANGO_MODE && window.CIS_LOGOUT_URL) {
      try { sessionStorage.removeItem('cis-student-demo-v2'); } catch (e) { /* ignore */ }
      var form = document.createElement('form');
      form.method = 'POST';
      form.action = window.CIS_LOGOUT_URL;
      var csrf = document.createElement('input');
      csrf.type = 'hidden';
      csrf.name = 'csrfmiddlewaretoken';
      csrf.value = window.CIS_CSRF_TOKEN || '';
      form.appendChild(csrf);
      document.body.appendChild(form);
      form.submit();
      return;
    }
    var s = C.store.get(); s.profile = C.studentDemo; s.signedIn = false; C.store.save(); C.go('home');
  };

  C.marquee = function (slim) {
    var rows = [['Learn it', 'Build it', 'Compete', 'Connect', 'Show up'], ['Hackathons', 'Workshops', 'Bootcamps', 'Seminars', 'Coding contests', 'Campus events']];
    return '<div class="s-marquee' + (slim ? ' s-marquee-slim' : '') + '"><div class="s-marquee-band" aria-hidden="true">' + rows.map(function (row) {
      return '<div class="s-marquee-track">' + [0, 1].map(function () { return '<div class="s-marquee-copy">' + row.map(function (w) { return '<span>' + w + '<b>✦</b></span>'; }).join('') + '</div>'; }).join('') + '</div>';
    }).join('') + '</div></div>';
  };

  var FB_ICON = '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M14 8h3V4h-3c-2.8 0-5 2.2-5 5v2H6v4h3v5h4v-5h3.2l.8-4h-4V9c0-.6.4-1 1-1Z"/></svg>';
  var INSTA_ICON = '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r="1" fill="currentColor" stroke="none"/></svg>';
  var IN_ICON = '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M6.5 8.5A2 2 0 1 1 6.5 4.5a2 2 0 0 1 0 4ZM4.8 10h3.4v9.5H4.8V10Zm5.4 0h3.3v1.3h.1c.5-.9 1.6-1.6 3.2-1.6 3.4 0 4 2.1 4 4.9v4.9h-3.4v-4.3c0-1 0-2.4-1.6-2.4s-1.8 1.1-1.8 2.3v4.4h-3.4V10Z"/></svg>';

  function footer() {
    var social = [['Facebook', FB_ICON, 'https://www.facebook.com/'], ['Instagram', INSTA_ICON, 'https://www.instagram.com/'], ['LinkedIn', IN_ICON, 'https://www.linkedin.com/']];
    return '<footer id="contact" class="s-footer"><div class="s-watermark" aria-hidden="true">CIS COMMUNITY</div><div class="s-wrap">' +
      '<div class="s-footer-grid"><div class="s-footer-brand"><a href="' + C.url('home') + '" class="s-brand">' + C.logoBox() + '<strong>CIS Community<small>NED UNIVERSITY</small></strong></a><p>Built by students, for students.</p><div class="s-social">' +
      social.map(function (s) { return '<a href="' + s[2] + '" target="_blank" rel="noreferrer" aria-label="' + s[0] + '">' + s[1] + '</a>'; }).join('') + '</div></div>' +
      '<div><h3>Explore</h3><a href="' + C.url('events') + '">Events</a><a href="' + C.url('competitions') + '">Competitions</a>' +
      '<button type="button" class="s-footer-link-button" data-act="past-events">Past Events</button>' +
      '<button type="button" class="s-footer-link-button" data-act="about">About Us</button>' +
      '<a href="mailto:cis.community@example.edu.pk">Contact</a></div>' +
      '<div><h3>Register</h3><a href="' + C.url('events') + '">Event Registration</a><a href="' + C.url('competitions') + '">Competition Registration</a><a href="' + C.url('registrations') + '">My Registrations</a><a href="' + C.ORGANIZER_URL + '">Organizer console</a></div>' +
      '<div><h3>Get in touch</h3><p>' + icon('pin') + 'NED University, Karachi</p><a href="tel:+922199261261">' + icon('phone') + '+92 21 9926 1261</a><a href="mailto:cis.community@example.edu.pk">' + icon('mail') + 'cis.community@example.edu.pk</a></div></div>' +
      '<div class="s-footer-bottom"><span>© ' + new Date().getFullYear() + ' CIS Community NEDUET</span>' + C.btn({ variant: 'dark', attrs: 'data-act="top"', html: icon('up', 17) + 'Back to top' }) + '</div></div></footer>';
  }
  C.acts['past-events'] = function () { var s = C.store.get(), f = C.freshFilters(); f.status = 'Completed'; s.filters.events = f; C.store.save(); C.go('events'); };
  C.acts.about = function () { C.go('about'); };
  C.acts.top = function () { window.scrollTo({ top: 0, behavior: C.reduced ? 'instant' : 'smooth' }); };
  C.acts.go = function (el) { C.go(el.dataset.to); };

  /* ---------- page shell: skip link + header + main + footer ---------- */
  C.shell = function (o) {
    var s = C.store.get(), root = $('#student-root');
    root.className = 'student';
    var account = '<div class="s-account"><button type="button" class="s-account-trigger" aria-expanded="false" aria-controls="s-account-popover">' +
      (s.signedIn ? esc(s.profile.name.split(' ')[0]) : 'Login / Register') + icon('chevron', 14) +
      '</button><div id="s-account-popover" class="s-account-popover" hidden>' +
      (s.signedIn ? accountOptions(s.profile) : loginOptions()) + '</div></div>';
    root.innerHTML =
      '<a href="#student-main" class="s-skip">Skip to content</a>' +
      '<header class="s-nav"><div class="s-wrap s-nav-inner"><a href="' + C.url('home') + '" class="s-brand">' + C.logoBox() + '<strong>CIS Community<small>NED UNIVERSITY</small></strong></a>' +
      '<nav aria-label="Student navigation">' + navLinks(o.active, false, s.signedIn) + '</nav>' +
      '<div class="s-nav-actions">' + account + C.btn({ solid: true, attrs: 'data-act="go" data-to="events"', html: 'Browse' + icon('chevron', 17) }) + '</div>' +
      C.btn({ size: 'icon', variant: 'accent', cls: 's-mobile-menu', attrs: 'aria-label="Open navigation" aria-haspopup="dialog" data-act="drawer"', html: icon('menu', 23) }) + '</div></header>' +
      '<main id="student-main" class="s-main" tabindex="-1">' + o.main + '</main>' +
      (o.listing ? C.marquee(true) : '') + footer();

    var nav = $('.s-nav'), upd = function () { nav.classList.toggle('s-nav-scrolled', window.scrollY > 8); };
    upd(); window.addEventListener('scroll', upd, { passive: true });
    $('.s-skip').addEventListener('click', function (e) { e.preventDefault(); $('#student-main').focus(); });

    var f = $('#contact');
    if ('IntersectionObserver' in window) {
      var ob = new IntersectionObserver(function (en) { if (en[0].isIntersecting) { f.classList.add('s-footer-visible'); ob.disconnect(); } });
      ob.observe(f);
    } else { f.classList.add('s-footer-visible'); }

    /* account pop-up: opens on click, closes on outside click / Escape / focus leaving */
    var box = $('.s-account');
    if (box) {
      var trig = $('.s-account-trigger', box), pop = $('#s-account-popover'), set = function (v) { trig.setAttribute('aria-expanded', String(v)); pop.hidden = !v; };
      trig.addEventListener('click', function () { set(pop.hidden); });
      document.addEventListener('pointerdown', function (e) { if (!pop.hidden && !box.contains(e.target)) set(false); });
      box.addEventListener('focusout', function (e) { if (!box.contains(e.relatedTarget)) set(false); });
      box.addEventListener('keydown', function (e) { if (!pop.hidden && e.key === 'Escape') { e.preventDefault(); set(false); trig.focus(); } });
    }
  };
  C.acts.drawer = function () {
    var s = C.store.get();
    C.dialog({ title: 'Student navigation', sheet: true, body:
      '<nav class="s-drawer-links">' + navLinks(C.page.active, true, s.signedIn) + '</nav><div class="s-drawer-actions">' +
      (s.signedIn ? accountOptions(s.profile) : '<a class="s-plain" href="' + C.url('login') + '">Login as Student</a><a class="s-plain" href="' + C.ORGANIZER_URL + '">Login as Admin</a>') + C.btn({ solid: true, attrs: 'data-act="go" data-to="events"', html: 'Browse' }) + '</div>' });
  };

  /* ---------- share window ---------- */
  C.share = function (ev, theme) {
    var view = 'share', message = ev.title + ' · ' + C.day(ev.start), feedback = '';
    var link = new URL(C.url('detail/' + ev.id), location.href), q = encodeURIComponent, dark = theme === 'dark', variant = dark ? 'dark' : 'accent';
    var dlg;
    function paint() {
      var title = view === 'more' ? 'More ways to share' : view === 'qr' ? 'Share via QR' : view === 'copied' ? 'Link copied!' : 'Share activity', body = '';
      var options = [
        ['WhatsApp', 'W', 'https://api.whatsapp.com/send?text=' + q(message + ' ' + link.href)],
        ['Telegram', '➤', 'https://t.me/share/url?url=' + q(link.href) + '&text=' + q(message)],
        ['X', '𝕏', 'https://twitter.com/intent/tweet?url=' + q(link.href) + '&text=' + q(message)]];
      if (view === 'share') {
        body += '<label class="s-field">Share message<input data-sh-message value="' + esc(message) + '" maxlength="206"></label><div class="share-channels">' +
          '<button type="button" data-sh="copy"><b aria-hidden="true">↗</b>Copy Link</button>' +
          options.map(function (o) { return '<a href="' + o[2] + '" target="_blank" rel="noreferrer"><b aria-hidden="true">' + o[1] + '</b>' + o[0] + '</a>'; }).join('') +
          '<button type="button" data-sh="instagram"><b aria-hidden="true">' + INSTA_ICON + '</b>Instagram</button><button type="button" data-sh="more"><b aria-hidden="true">···</b>More</button></div>';
      }
      if (view === 'copied') body += '<div class="share-qr"><p>Paste the activity link into any conversation.</p>' + C.btn({ solid: true, attrs: 'data-dlg-close', html: 'Done' }) + '</div>';
      if (view === 'more') {
        body += '<div class="share-more"><a href="mailto:?subject=' + q(ev.title) + '&body=' + q(message + '\n' + link.href) + '">Email</a><a href="sms:?body=' + q(message + ' ' + link.href) + '">Messages</a>' +
          C.btn({ size: 'sm', variant: variant, attrs: 'data-sh="qr"', html: 'Share via QR' }) + '<a href="' + link.href + '" target="_blank" rel="noreferrer">Open in Browser</a></div>';
      }
      if (view === 'qr') {
        var qr = '';
        try { var code = window.qrcode(0, 'M'); code.addData(link.href); code.make(); qr = 'data:image/svg+xml,' + q(code.createSvgTag(5, 20).split('#000000').join('#072265')); } catch (e) { /* the direct link remains available */ }
        dlg.qr = qr;
        body += '<div class="share-qr">' + (qr ? '<img src="' + qr + '" width="180" height="180" alt="Scannable QR code for this activity">' + C.btn({ size: 'sm', variant: variant, attrs: 'data-sh="download-qr"', html: 'Download QR' }) : '<p>This link could not be encoded. Use Copy Link instead.</p>') + '</div>';
      }
      if (view !== 'share' && view !== 'copied') body += C.btn({ size: 'sm', variant: variant, attrs: 'data-sh="back"', html: 'Back to sharing' });
      if (feedback) body += '<div role="status"><p>' + esc(feedback) + '</p><input class="share-url" aria-label="Share link" value="' + esc(link.href) + '" readonly></div>';
      dlg.render(title, body);
      var focusEl = dlg.el.querySelector('[data-sh]'); if (view !== 'share' && focusEl) focusEl.focus();
    }
    dlg = C.dialog({ title: 'Share activity', theme: theme, sheet: true, body: '' });
    function copy(insta) {
      var ok = function () { feedback = insta ? 'Link copied! Paste it in Instagram.' : ''; view = insta ? 'share' : 'copied'; paint(); };
      var no = function () { feedback = 'Couldn’t copy automatically. Select and copy the link below.'; paint(); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(link.href).then(ok, no); else no();
    }
    dlg.el.addEventListener('input', function (e) { if (e.target.hasAttribute('data-sh-message')) message = e.target.value; });
    dlg.el.addEventListener('focusin', function (e) { if (e.target.classList.contains('share-url')) e.target.select(); });
    dlg.el.addEventListener('click', function (e) {
      var b = e.target.closest('[data-sh]'); if (!b) return;
      var a = b.dataset.sh;
      if (a === 'copy') copy(false);
      else if (a === 'instagram') {
        if (navigator.share) navigator.share({ title: ev.title, text: message, url: link.href }).catch(function () { feedback = 'Sharing was cancelled or unavailable. Try Copy Link.'; paint(); });
        else copy(true);
      }
      else if (a === 'more') { view = 'more'; paint(); }
      else if (a === 'qr') { view = 'qr'; paint(); }
      else if (a === 'back') { view = view === 'qr' ? 'more' : 'share'; paint(); }
      else if (a === 'download-qr') { var l = document.createElement('a'); l.href = dlg.qr; l.download = 'cis-activity-qr.svg'; l.click(); }
    });
    paint();
  };

  /* ---------- clicks: one listener for every data-act button ---------- */
  document.addEventListener('click', function (e) {
    var a = e.target.closest && e.target.closest('.s-card a');
    if (a) { var s = C.store.get(); s.backTo = C.page.listing ? C.page.key : 'home'; C.store.save(); }
    var el = e.target.closest && e.target.closest('[data-act]');
    if (el && C.acts[el.dataset.act]) C.acts[el.dataset.act](el, e);
  });
})();
