/* inflasjonskalkulator.no – site.js
   FAQ som trekkspill (samme oppførsel som forsiden) på sider uten egen FAQ-kode.
   Uten JavaScript vises alle svar åpne, slik at innholdet alltid er tilgjengelig. */
(function () {
  var items = document.querySelectorAll('.faq-item');
  var bound = false;
  Array.prototype.forEach.call(items, function (item) {
    var q = item.querySelector('.faq-q');
    var a = item.querySelector('.faq-a');
    if (!q || !a) return;
    bound = true;
    q.setAttribute('role', 'button');
    q.setAttribute('tabindex', '0');
    q.setAttribute('aria-expanded', 'false');
    function toggle() {
      var open = item.classList.toggle('open');
      q.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
    q.addEventListener('click', toggle);
    q.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); }
    });
  });
  if (bound) {
    var root = document.documentElement;
    /* faq-init slår av overgangen i første bilde, så svarene ikke "klapper sammen" synlig ved innlasting */
    root.classList.add('faq-init', 'faq-js');
    var done = function () { root.classList.remove('faq-init'); };
    if (window.requestAnimationFrame) requestAnimationFrame(function () { requestAnimationFrame(done); });
    else setTimeout(done, 50);
  }
})();
