/* inflasjonskalkulator.no – site.js
   FAQ som trekkspill (samme oppførsel som forsiden) – KUN på sider som har <html data-faq-accordion>.
   Sider med egen FAQ-kode (egen pil, onclick eller eget skript) skal ikke ha dette, ellers får de to indikatorer
   og klikkene veksler to ganger. Uten JavaScript vises alle svar åpne, slik at innholdet alltid er tilgjengelig. */
(function () {
  if (!document.documentElement.hasAttribute('data-faq-accordion')) return;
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

/* Tabeller som er bredere enn innholdsområdet (typisk på mobil) rulles sideveis inni seg selv,
   i stedet for å gjøre hele siden bredere enn skjermen. Tabeller som får plass røres ikke. */
(function () {
  function scrollable(el) {
    var o = getComputedStyle(el).overflowX;
    return o === 'auto' || o === 'scroll';
  }
  function innerWidth(el) {
    var cs = getComputedStyle(el);
    return el.clientWidth - (parseFloat(cs.paddingLeft) || 0) - (parseFloat(cs.paddingRight) || 0);
  }
  /* Er tabellen bare litt for bred, får cellene trangere sidemarg først. Passer den da, trengs ingen rulling. */
  function tighten(t, avail) {
    t.classList.add('tbl-compact');
    if (t.offsetWidth <= avail + 1) return true;
    t.classList.remove('tbl-compact');
    return false;
  }
  function wrapTables() {
    var tables = document.querySelectorAll('table');
    for (var i = 0; i < tables.length; i++) {
      var t = tables[i], p = t.parentElement;
      if (!p || t.closest('.nav-search-overlay, .nav-mobile')) continue;
      var pw = innerWidth(p);
      if (!(pw > 0) || t.offsetWidth <= pw + 1) continue;
      if (tighten(t, pw)) continue;
      if (p.classList.contains('table-scroll') || scrollable(p)) continue;
      var w = document.createElement('div');
      w.className = 'table-scroll';
      w.setAttribute('role', 'region');
      w.setAttribute('tabindex', '0');
      w.setAttribute('aria-label', 'Tabell – kan rulles sideveis');
      p.insertBefore(w, t);
      w.appendChild(t);
    }
  }
  var timer;
  function later() { clearTimeout(timer); timer = setTimeout(wrapTables, 120); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', wrapTables);
  else wrapTables();
  window.addEventListener('load', wrapTables);
  window.addEventListener('resize', later);
  /* Nettfonter lastes ofte etter første visning og gjør teksten bredere – mål da på nytt */
  if (document.fonts) {
    if (document.fonts.ready) document.fonts.ready.then(later);
    if (document.fonts.addEventListener) document.fonts.addEventListener('loadingdone', later);
  }
})();

/* Kortrutenett som ellers ender med ett enslig kort på siste rad (4 kort som 3+1, 5 kort som 4+1)
   får færre kolonner, slik at radene blir jevne (2+2, 3+2). Rører ikke rutenett som allerede går opp. */
(function () {
  var SKIP = 'nav, footer, svg, table, .nav-search-overlay, .nav-mobile';
  function colCount(el) {
    var t = getComputedStyle(el).gridTemplateColumns;
    return t && t !== 'none' ? t.split(' ').length : 0;
  }
  function balance() {
    var prev = document.querySelectorAll('[data-balanced]');
    for (var j = 0; j < prev.length; j++) {
      prev[j].style.removeProperty('grid-template-columns');
      prev[j].removeAttribute('data-balanced');
    }
    var all = document.body.getElementsByTagName('*');
    for (var i = 0; i < all.length; i++) {
      var g = all[i], n = g.children.length;
      if (n < 4 || n > 6) continue;
      if (getComputedStyle(g).display !== 'grid' || g.closest(SKIP)) continue;
      var c = colCount(g);
      if (c < 3 || c >= n || n % c !== 1) continue;
      var spans = false;
      for (var s = 0; s < n; s++) {
        var cs = getComputedStyle(g.children[s]);
        if (cs.gridColumnStart !== 'auto' || cs.gridColumnEnd !== 'auto' || cs.display === 'none') { spans = true; break; }
      }
      if (spans) continue;
      var k = 0, kk;
      for (kk = c - 1; kk >= 2; kk--) { if (n % kk === 0) { k = kk; break; } }
      if (!k) { for (kk = c - 1; kk >= 2; kk--) { if (n % kk !== 1) { k = kk; break; } } }
      if (k) {
        g.style.gridTemplateColumns = 'repeat(' + k + ', minmax(0, 1fr))';
        g.setAttribute('data-balanced', '');
      }
    }
  }
  var timer;
  function later() { clearTimeout(timer); timer = setTimeout(balance, 150); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', balance);
  else balance();
  window.addEventListener('load', balance);
  window.addEventListener('resize', later);
  if (document.fonts) {
    if (document.fonts.ready) document.fonts.ready.then(later);
    if (document.fonts.addEventListener) document.fonts.addEventListener('loadingdone', later);
  }
})();
