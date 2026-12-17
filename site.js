// The site's script. The menu on small screens, and Home's window: the app's pages are written out one
// after another (they read that way with scripts off); with scripts on they share one window and the
// tabs lie over the picture's own menu, so clicking a page in the picture shows that page. Until
// someone touches it, it walks through the pages by itself (not for anyone who asks for less motion,
// and not with ?still in the address, which the measuring script uses). And the Free and Pro page's
// thank-you, for someone Stripe has sent back from paying.
(function () {
  document.documentElement.classList.add('js');
  var nav = document.querySelector('.nav'), btn = nav && nav.querySelector('.nav-toggle');
  if (btn) btn.addEventListener('click', function () {
    var open = nav.classList.toggle('open');
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
})();

// Stripe sends a buyer to pro.html?bought=1: the thank-you takes the place of the page's other sections.
(function () {
  var bought = document.getElementById('bought');
  if (!bought || !/[?&]bought=1(&|$)/.test(location.search)) return;
  [].slice.call(bought.parentNode.children).forEach(function (s) { if (s !== bought) s.remove(); });
  bought.hidden = false;
  document.title = 'Your payment went through | PeakSense';
})();

(function () {
  var tour = document.getElementById('tour');
  if (!tour) return;
  var frame = tour.querySelector('.frame');
  var parts = [].slice.call(tour.querySelectorAll('.part'));
  var rail = document.createElement('div');
  rail.className = 'rail'; rail.setAttribute('role', 'tablist'); rail.setAttribute('aria-label', "PeakSense's menu");
  var now = document.createElement('p');
  now.className = 'now';
  var at = 0, timer = null, stopped = false, inView = true, hover = false;
  var tabs = parts.map(function (p, i) {
    var b = document.createElement('button');
    b.type = 'button'; b.id = 'tab-' + i; b.textContent = p.dataset.name;
    b.style.setProperty('--i', i);
    b.setAttribute('role', 'tab'); b.setAttribute('aria-controls', 'part-' + i);
    p.id = 'part-' + i; p.setAttribute('role', 'tabpanel'); p.setAttribute('aria-labelledby', b.id);
    b.addEventListener('click', function () { stop(); show(i); });
    rail.appendChild(b);
    return b;
  });
  function show(n) {
    at = n;
    parts.forEach(function (p, i) {
      if (i === n) p.removeAttribute('data-off'); else p.setAttribute('data-off', '');
      tabs[i].setAttribute('aria-selected', i === n ? 'true' : 'false');
      tabs[i].tabIndex = i === n ? 0 : -1;
      tabs[i].classList.remove('next');
    });
    var says = parts[n].querySelector('.says');
    now.textContent = '';
    var b = document.createElement('b'); b.textContent = parts[n].dataset.name;
    var s = document.createElement('span'); s.textContent = says ? says.textContent : '';
    var f = document.createElement('i'); f.textContent = 'Free';
    now.appendChild(b); now.appendChild(s); now.appendChild(f);
  }
  function stop() { stopped = true; if (timer) clearTimeout(timer); timer = null; }
  function tick() {
    if (stopped) return;
    if (!inView || hover || document.hidden) { timer = setTimeout(tick, 600); return; }
    var n = (at + 1) % parts.length;
    tabs[n].classList.add('next');
    timer = setTimeout(function () { if (!stopped) { show(n); timer = setTimeout(tick, 3600); } }, 700);
  }
  rail.addEventListener('keydown', function (e) {
    var step = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key]; if (!step) return;
    var here = tabs.indexOf(document.activeElement); if (here < 0) return;
    e.preventDefault(); stop();
    var n = (here + step + tabs.length) % tabs.length; show(n); tabs[n].focus();
  });
  frame.appendChild(rail);
  var head = tour.querySelector('.tour-head');
  head.insertBefore(now, head.firstChild);
  tour.classList.add('tabbed');
  show(0);
  var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (calm || /[?&]still\b/.test(location.search)) return;
  frame.addEventListener('pointerenter', function () { hover = true; });
  frame.addEventListener('pointerleave', function () { hover = false; });
  if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { inView = es[0].isIntersecting; }, { threshold: 0.35 }).observe(frame);
  timer = setTimeout(tick, 3600);
})();
