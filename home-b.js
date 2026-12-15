// Home, direction B. The menu on small screens, and the bill: a bar at the foot of the screen adds up
// what a usual tool for each job costs a year as its hour of the night scrolls past (each hour's own
// line says the same with scripts off).
(function () {
  document.documentElement.classList.add('js');
  var nav = document.querySelector('.nav'), btn = nav && nav.querySelector('.nav-toggle');
  if (btn) btn.addEventListener('click', function () {
    var open = nav.classList.toggle('open');
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
})();

(function () {
  var night = document.getElementById('night');
  if (!night) return;
  var beats = [].slice.call(night.querySelectorAll('.beat'));
  var bar = document.createElement('p');
  bar.className = 'tab'; bar.setAttribute('aria-hidden', 'true');
  bar.innerHTML = '<span>The usual tools so far <b>$0</b> a year</span><span class="z">PeakSense <b>$0</b></span>';
  night.appendChild(bar);
  var out = bar.querySelector('b'), shown = 0, want = 0, raf = 0;
  var calm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  function money(n) { return '$' + (Math.round(n * 100) % 100 ? n.toFixed(2) : String(Math.round(n))); }
  function step() {
    raf = 0;
    var gap = want - shown;
    if (calm || Math.abs(gap) < 1.5) shown = want; else { shown += gap * 0.2; raf = requestAnimationFrame(step); }
    out.textContent = money(shown === want ? want : Math.round(shown));
  }
  function count() {
    var line = window.innerHeight * 0.72, sum = 0;
    beats.forEach(function (b) {
      var usual = b.querySelector('.usual');
      if (usual && usual.getBoundingClientRect().top < line) sum += parseFloat(b.dataset.usual || '0');
    });
    sum = Math.round(sum * 100) / 100;
    if (sum !== want) { want = sum; if (!raf) raf = requestAnimationFrame(step); }
  }
  if (/[?&]still\b/.test(location.search)) {          // (the measuring script's whole-page picture: the bar at the night's end, with its total)
    document.documentElement.classList.add('still');
    want = shown = beats.reduce(function (a, b) { return a + parseFloat(b.dataset.usual || '0'); }, 0);
    out.textContent = money(want);
    return;
  }
  window.addEventListener('scroll', count, { passive: true });
  window.addEventListener('resize', count);
  count();
})();
