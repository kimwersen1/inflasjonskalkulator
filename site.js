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

/* Korte tekster (store tall som «7 200 000 kr», etiketter, knapper, korttitler) hvor ett enkelt ord er bredere enn boksen
   på smale skjermer, skaleres ned til de passer. Nettfonten (Syne) er bredere enn reservefonten, og tall i kalkulatorer
   kan bli lengre enn forhåndsvisningen – derfor kjøres dette også etter lasting av fonter og etter hver beregning.
   Måles med midlertidig «ingen ordbryting», slik at tekst som ellers ville blitt brutt midt i ordet også fanges opp.
   Gjelder bare korte tekster uten blokkbarn, og bare der innholdet faktisk stikker ut. Skalerer aldri under 60 %. */
(function () {
  var MAXW = 1e9, MINSCALE = 0.6, MAXLEN = 48, grids = [], LONGOK = /^(H[1-6]|SUMMARY|BUTTON)$/, LONGCLS = /(^|[\s_-])(title|faq-q|btn|cta)([\s_-]|$)/i, touched = [];
  var SKIP = /^(SCRIPT|STYLE|NOSCRIPT|INPUT|SELECT|TEXTAREA|OPTION|CANVAS|IFRAME|IMG|VIDEO|SVG|PRE|CODE)$/i;
  function restore() {
    for (var i = 0; i < touched.length; i++) {
      var e = touched[i], o = e.__fitOrig;
      if (o && o.v) e.style.setProperty('font-size', o.v, o.p); else e.style.removeProperty('font-size');
      e.__fitOrig = null;
    }
    touched = [];
    for (var j = 0; j < grids.length; j++) {
      var g = grids[j], v = g.__fitGrid;
      if (v && v.v) g.style.setProperty('grid-template-columns', v.v, v.p); else g.style.removeProperty('grid-template-columns');
      g.__fitGrid = null;
    }
    grids = [];
  }
  /* Tre eller flere kolonner med partall kort: to kolonner gir hvert kort dobbelt så mye plass */
  function wideGrid(e) {
    for (var a = e.parentElement, d = 0; a && a !== document.body && d < 3; a = a.parentElement, d++) {
      if (getComputedStyle(a).display !== 'grid') continue;
      var cols = getComputedStyle(a).gridTemplateColumns.split(/\s+/).length, n = a.children.length;
      if (!a.__fitGrid && cols >= 3 && n >= 4 && n <= 8 && n % 2 === 0) return a;
      return null;
    }
    return null;
  }
  /* Søsken av samme slag (f.eks. fire tallbokser) får samme skriftstørrelse når én av dem må krympes */
  function harmonize() {
    var seen = [], i, j, k, todo = touched.slice();
    for (i = 0; i < todo.length; i++) {
      var e = todo[i], grand = e.parentElement && e.parentElement.parentElement, dup = false;
      if (!grand || typeof e.className !== 'string') continue;
      for (k = 0; k < seen.length; k++) if (seen[k].g === grand && seen[k].c === e.className && seen[k].t === e.tagName) dup = true;
      if (dup) continue;
      seen.push({ g: grand, c: e.className, t: e.tagName });
      var sibs = [], all = grand.getElementsByTagName(e.tagName);
      for (j = 0; j < all.length; j++) if (all[j].className === e.className && all[j].parentElement.parentElement === grand) sibs.push(all[j]);
      if (sibs.length < 2) continue;
      var min = Infinity;
      for (j = 0; j < sibs.length; j++) min = Math.min(min, parseFloat(getComputedStyle(sibs[j]).fontSize));
      for (j = 0; j < sibs.length; j++) {
        var el = sibs[j];
        if (Math.abs(parseFloat(getComputedStyle(el).fontSize) - min) < 0.05) continue;
        if (!el.__fitOrig) {
          el.__fitOrig = { v: el.style.getPropertyValue('font-size'), p: el.style.getPropertyPriority('font-size') };
          touched.push(el);
        }
        el.style.setProperty('font-size', min.toFixed(2) + 'px', 'important');
      }
    }
  }
  function leafish(e) {
    for (var i = 0; i < e.children.length; i++) {
      var c = e.children[i];
      if (c.tagName === 'WBR' || c.tagName === 'BR') continue;
      var d = getComputedStyle(c).display;
      if (d !== 'inline' && d !== 'inline-block' && d !== 'none') return false;
      if (c.children.length) return false;
    }
    return true;
  }
  function inScroller(e) {
    for (var a = e; a && a !== document.body; a = a.parentElement) {
      var o = getComputedStyle(a).overflowX;
      if (o === 'auto' || o === 'scroll') return true;
    }
    return false;
  }
  function pass() {
    var all = document.body.getElementsByTagName('*'), changed = false, i;
    for (i = 0; i < all.length; i++) {
      var e = all[i];
      if (!e.firstChild || e.clientWidth < 4 || e.scrollWidth <= e.clientWidth + 1) continue;
      if (SKIP.test(e.tagName) || e.closest('svg,[hidden]')) continue;
      var txt = (e.textContent || '').replace(/\s+/g, ' ').trim();
      if (!txt || (txt.length > MAXLEN && !LONGOK.test(e.tagName) && !LONGCLS.test(typeof e.className === 'string' ? e.className : '')) || !leafish(e)) continue;
      var cs = getComputedStyle(e);
      if (cs.overflowX !== 'visible' || cs.display === 'none' || cs.visibility === 'hidden' || cs.whiteSpace.indexOf('pre') === 0 || inScroller(e)) continue;
      var fs = parseFloat(cs.fontSize), padL = parseFloat(cs.paddingLeft) || 0, padR = parseFloat(cs.paddingRight) || 0;
      var avail = e.clientWidth - padL - padR, need = e.scrollWidth - padL;
      if (!(avail > 0) || need <= avail) continue;
      if (avail / need < 0.8) {
        var wg = wideGrid(e);
        if (wg) {
          wg.__fitGrid = { v: wg.style.getPropertyValue('grid-template-columns'), p: wg.style.getPropertyPriority('grid-template-columns') };
          grids.push(wg);
          wg.style.setProperty('grid-template-columns', 'repeat(2, minmax(0, 1fr))', 'important');
          changed = true;
          continue;
        }
      }
      if (!e.__fitOrig) {
        e.__fitOrig = { v: e.style.getPropertyValue('font-size'), p: e.style.getPropertyPriority('font-size') };
        touched.push(e);
      }
      e.style.setProperty('font-size', (fs * Math.max(MINSCALE, avail / need * 0.98)).toFixed(2) + 'px', 'important');
      changed = true;
    }
    return changed;
  }
  function fit() {
    if (!document.body) return;
    /* Overganger (transition) på f.eks. knapper ville gjort at målingen leser verdier midt i en animasjon */
    var st = document.createElement('style');
    st.textContent = 'body *{overflow-wrap:normal!important;word-break:normal!important;transition:none!important}';
    document.head.appendChild(st);
    try {
      restore();
      if (window.innerWidth <= MAXW) { for (var n = 0; n < 4; n++) if (!pass()) break; harmonize(); }
      void document.body.offsetWidth;
    } finally { document.head.removeChild(st); }
  }
  var timer;
  function later() { clearTimeout(timer); timer = setTimeout(fit, 150); }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fit);
  else fit();
  window.addEventListener('load', fit);
  window.addEventListener('resize', later);
  ['click', 'input', 'change', 'keyup'].forEach(function (t) { document.addEventListener(t, later, true); });
  if (document.fonts) {
    if (document.fonts.ready) document.fonts.ready.then(later);
    if (document.fonts.addEventListener) document.fonts.addEventListener('loadingdone', later);
  }
  if (window.MutationObserver) {
    new MutationObserver(later).observe(document.body, { childList: true, characterData: true, subtree: true });
  }
})();
