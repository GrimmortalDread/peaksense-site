// peaksense.net, the remake: the app's menu pages are written out one after another on Home (they read that
// way with scripts off); with scripts on they become tabs named as the app's menu is. Picking one moves
// nothing under it (every page sits in one grid cell, peak.css).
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
