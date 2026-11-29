// PeakSense site: the menu on small screens, things fading up as they come
// into view, and screenshots that aren't there yet stepping aside (add
// ?shots to the address to see where each one goes).
(function () {
  var nav = document.querySelector('.nav'), btn = nav && nav.querySelector('.nav-toggle');
  if (btn) btn.addEventListener('click', function () {
    var open = nav.classList.toggle('open');
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
  if (/[?&]shots\b/.test(location.search)) document.documentElement.classList.add('show-shots');
  document.querySelectorAll('img[data-shot-img]').forEach(function (img) {
    var box = img.closest('[data-shot]');
    var miss = function () { if (box) box.classList.add('pending'); };
    if (img.complete && !img.naturalWidth) miss();
    img.addEventListener('error', miss);
  });
  var els = document.querySelectorAll('.reveal, .stage-shot');
  if (!('IntersectionObserver' in window)) { els.forEach(function (e) { e.classList.add('in'); }); return; }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
  }, { rootMargin: '0px 0px -12% 0px', threshold: 0.08 });
  els.forEach(function (e) { io.observe(e); });
})();

// What's in it (Home): the app's menu pages are written out one after another (they read that way with
// scripts off); with scripts on they become tabs named as the app's menu is. Picking one moves nothing
// under it (every page sits in one grid cell, site.css).
(function () {
  var tour = document.getElementById('tour');
  if (!tour) return;
  var parts = [].slice.call(tour.querySelectorAll('.part'));
  var rail = document.createElement('div');
  rail.className = 'rail'; rail.setAttribute('role', 'tablist'); rail.setAttribute('aria-label', "PeakSense's menu");
  var tabs = parts.map(function (p, i) {
    var b = document.createElement('button');
    b.type = 'button'; b.id = 'tab-' + i; b.textContent = p.dataset.name;
    b.setAttribute('role', 'tab'); b.setAttribute('aria-controls', 'part-' + i);
    p.id = 'part-' + i; p.setAttribute('role', 'tabpanel'); p.setAttribute('aria-labelledby', b.id);
    b.addEventListener('click', function () { show(i); });
    rail.appendChild(b);
    return b;
  });
  function show(n) {
    parts.forEach(function (p, i) {
      if (i === n) p.removeAttribute('data-off'); else p.setAttribute('data-off', '');
      tabs[i].setAttribute('aria-selected', i === n ? 'true' : 'false');
      tabs[i].tabIndex = i === n ? 0 : -1;
    });
  }
  rail.addEventListener('keydown', function (e) {
    var step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]; if (!step) return;
    var now = tabs.indexOf(document.activeElement); if (now < 0) return;
    e.preventDefault();
    var n = (now + step + tabs.length) % tabs.length; show(n); tabs[n].focus();
  });
  tour.insertBefore(rail, tour.firstChild);
  tour.classList.add('tabbed');
  show(0);
})();
