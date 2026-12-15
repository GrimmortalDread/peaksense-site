// Home, direction C: the menu on small screens. Nothing else on this page needs a script.
(function () {
  document.documentElement.classList.add('js');
  var nav = document.querySelector('.nav'), btn = nav && nav.querySelector('.nav-toggle');
  if (btn) btn.addEventListener('click', function () {
    var open = nav.classList.toggle('open');
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  });
})();
