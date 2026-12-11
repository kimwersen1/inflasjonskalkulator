"""Kanonisk nav, footer og skript (identisk med resten av nettstedet).

Brukes av oppdater_kpi.py slik at nye KPI-rapporter får samme meny, bunn og
stiler (/nav.css og /site.css) som alle andre sider. Hold i synk med forsiden.
"""
import re

CSS_LINKS = (
    '<link rel="stylesheet" href="/nav.css?v=20261207f">\n'
    '<link rel="stylesheet" href="/site.css?v=20261207f">\n'
)

NAV_BLOCK = r'''<nav>
  <div class="nav-inner">
    <a href="/" class="nav-logo">💰 Inflasjonskalkulator.no</a>
    <ul class="nav-links">
      <li><a href="/">Hjem</a></li>
      <li><a href="/kalkulatorer">Kalkulatorer</a></li>
      <li><a href="/artikler/">Artikler</a></li>
      <li><a href="/ressurser">Ressurser</a></li>
    </ul>
    <button class="nav-search-btn" onclick="openSearch()" aria-label="Søk">
      <svg width="15" height="15" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
      <span class="nav-search-label">Søk</span>
    </button>
    <button class="nav-burger" id="navBurger" aria-label="Meny" onclick="toggleMobileNav()">
      <span></span><span></span><span></span>
    </button>
  </div>
</nav>
<div class="nav-mobile" id="nav-mobile">
  <a href="/">Hjem</a>
  <a href="/kalkulatorer">Kalkulatorer</a>
  <a href="/artikler/">Artikler</a>
  <a href="/ressurser">Ressurser</a>
</div>
<div class="nav-search-overlay" id="searchOverlay" onclick="closeSearchOnBg(event)">
  <div class="nav-search-box">
    <div class="nav-search-input-wrap">
      <svg width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
      <input class="nav-search-input" id="searchInput" placeholder="Søk etter kalkulator eller artikkel..." autocomplete="off" oninput="doSearch(this.value)" onkeydown="searchKey(event)">
      <button class="nav-search-close" onclick="closeSearch()">ESC</button>
    </div>
    <div class="nav-search-results" id="searchResults"></div>
  </div>
</div>

'''

FOOTER_OG_SKRIPT = r'''<footer class="site-footer">
  <div class="footer-inner">
    <div class="footer-cols">
      <div>
        <div class="footer-col-title">Lønn &amp; skatt</div>
        <a href="/lønnskalkulator">Lønnskalkulator</a>
        <a href="/skattekalkulator">Skattekalkulator</a>
        <a href="/artikler/reallonnsvekst-2026">Reallønn kalkulator</a>
        <a href="/#kalkulator">Kjøpekraft</a>
        <a href="/artikler/ingenior-lonn">Ingeniørlønn</a>
        <a href="/artikler/lege-lonn">Legelønn</a>
      </div>
      <div>
        <div class="footer-col-title">Trygd &amp; støtte</div>
        <a href="/sykepenger-kalkulator">Sykepengekalkulator</a>
        <a href="/foreldrepenger-kalkulator">Foreldrepenger</a>
        <a href="/uforetrygd-kalkulator">Uføretrygd kalkulator</a>
        <a href="/dagpenger-kalkulator">Dagpenger kalkulator</a>
        <a href="/bostøtte-kalkulator">Bostøtte kalkulator</a>
        <a href="/barnebidrag-kalkulator">Barnebidrag kalkulator</a>
      </div>
      <div>
        <div class="footer-col-title">Pensjon &amp; sparing</div>
        <a href="/pensjonskalkulator">Pensjonskalkulator</a>
        <a href="/skatt-pensjon-kalkulator">Skatt på pensjon</a>
        <a href="/formuesskatt-kalkulator">Formuesskatt</a>
        <a href="/renters-rente-kalkulator">Renters rente</a>
        <a href="/mva-kalkulator">MVA-kalkulator</a>
        <a href="/">Inflasjonskalkulator</a>
      </div>
      <div>
        <div class="footer-col-title">Artikler</div>
        <a href="/artikler/beste-sparekonto-2026">Beste sparekonto</a>
        <a href="/artikler/beste-kredittkort-2026">Beste kredittkort</a>
        <a href="/artikler/beste-forbrukslan-2026">Beste forbrukslån</a>
        <a href="/artikler/bsu-2026">BSU 2026</a>
        <a href="/artikler/skatt-pa-aksjegevinst">Skatt aksjegevinst</a>
        <a href="/artikler">Alle artikler →</a>
      </div>
    </div>
    <div class="footer-bottom">
      <span>Tall basert på <a href="https://www.ssb.no/priser-og-prisindekser/konsumpriser/statistikk/konsumprisindeksen" target="_blank" rel="noopener">SSBs Konsumprisindeks</a>. Kun veiledende.</span>
      <span class="footer-legal"><a href="/om-oss">Om oss</a> · <a href="/kontakt">Kontakt</a> · <a href="/personvern">Personvern</a> · <a href="/annonseinformasjon">Annonseinformasjon</a></span>
      <span>&copy; __AAR__ inflasjonskalkulator.no</span>
    </div>
  </div>
</footer>
<script>
const PAGES=[{icon:'📊',name:'Inflasjonskalkulator',url:'/',type:'Kalkulator'},{icon:'🏠',name:'Husleiekalkulator',url:'/husleiekalkulator',type:'Kalkulator'},{icon:'💼',name:'Lønnskalkulator',url:'/lønnskalkulator',type:'Kalkulator'},{icon:'💰',name:'Nettolønnskalkulator',url:'/nettolønn-kalkulator',type:'Kalkulator'},{icon:'🏖️',name:'Feriepengekalkulator',url:'/feriepengekalkulator',type:'Kalkulator'},{icon:'💳',name:'Tabelltrekk kalkulator',url:'/tabelltrekk-kalkulator',type:'Kalkulator'},{icon:'👶',name:'Foreldrepenger kalkulator',url:'/foreldrepenger-kalkulator',type:'Kalkulator'},{icon:'🏛️',name:'Skatt på pensjon',url:'/skatt-pensjon-kalkulator',type:'Kalkulator'},{icon:'⏱️',name:'Timelønn kalkulator',url:'/timelønnskalkulator',type:'Kalkulator'},{icon:'♿',name:'Uføretrygd kalkulator',url:'/uforetrygd-kalkulator',type:'Kalkulator'},{icon:'🚗',name:'Kjøregodtgjørelse',url:'/kjøregodtgjørelse-kalkulator',type:'Kalkulator'},{icon:'🏥',name:'Sykepengekalkulator',url:'/sykepenger-kalkulator',type:'Kalkulator'},{icon:'📜',name:'Arveavgift kalkulator',url:'/arveavgift-kalkulator',type:'Kalkulator'},{icon:'💼',name:'Dagpenger kalkulator',url:'/dagpenger-kalkulator',type:'Kalkulator'},{icon:'🏘️',name:'Bostøtte kalkulator',url:'/bostøtte-kalkulator',type:'Kalkulator'},{icon:'🏡',name:'Eiendomsskatt kalkulator',url:'/eiendomsskatt-kalkulator',type:'Kalkulator'},{icon:'🍺',name:'Promillekalkulator',url:'/promille-kalkulator',type:'Kalkulator'},{icon:'📈',name:'Renters rente-kalkulator',url:'/renters-rente-kalkulator',type:'Kalkulator'},{icon:'🧾',name:'MVA-kalkulator',url:'/mva-kalkulator',type:'Kalkulator'},{icon:'🏦',name:'Pensjonskalkulator',url:'/pensjonskalkulator',type:'Kalkulator'},{icon:'💰',name:'Formuesskatt kalkulator',url:'/formuesskatt-kalkulator',type:'Kalkulator'},{icon:'👶',name:'Barnebidrag kalkulator',url:'/barnebidrag-kalkulator',type:'Kalkulator'},{icon:'📖',name:'Hva er inflasjon?',url:'/artikler/hva-er-inflasjon',type:'Artikkel'},{icon:'🏠',name:'Husleieøkning 2026',url:'/artikler/husleieoekning-2026',type:'Artikkel'},{icon:'💼',name:'Reallønnsvekst 2026',url:'/artikler/reallonnsvekst-2026',type:'Artikkel'},{icon:'💰',name:'Nominell rente',url:'/artikler/nominell-rente',type:'Artikkel'},{icon:'📈',name:'Kroneverdi historisk',url:'/artikler/kroneverdi-historisk',type:'Artikkel'},{icon:'🏖️',name:'Feriepenger prosent',url:'/artikler/feriepenger-prosent',type:'Artikkel'},{icon:'🏠',name:'Indeksregulering husleie',url:'/artikler/indeksregulering-husleie',type:'Artikkel'},{icon:'📊',name:'Konsumprisindeksen 2026',url:'/artikler/konsumprisindeksen-2026',type:'Artikkel'},{icon:'📉',name:'Rentehevinger og inflasjon',url:'/artikler/rentehevinger-og-inflasjon',type:'Artikkel'},{icon:'🛡️',name:'Beskytt sparepengene',url:'/artikler/slik-beskytter-du-sparepengene',type:'Artikkel'},{icon:'📊',name:'Norsk inflasjon historisk',url:'/artikler/norsk-inflasjon-historisk',type:'Artikkel'},{icon:'💳',name:'Beste kredittkort 2026',url:'/artikler/beste-kredittkort-2026',type:'Artikkel'},{icon:'🏦',name:'Beste sparekonto 2026',url:'/artikler/beste-sparekonto-2026',type:'Artikkel'},{icon:'💸',name:'Beste forbrukslån 2026',url:'/artikler/beste-forbrukslan-2026',type:'Artikkel'},{icon:'🔄',name:'Refinansiering av gjeld',url:'/artikler/refinansiering-av-gjeld',type:'Artikkel'},{icon:'🏦',name:'BSU 2026',url:'/artikler/bsu-2026',type:'Artikkel'},{icon:'📋',name:'SIFO-budsjett',url:'/artikler/sifo-budsjett',type:'Artikkel'},{icon:'📈',name:'Skatt på aksjegevinst',url:'/artikler/skatt-pa-aksjegevinst',type:'Artikkel'},{icon:'💰',name:'Skatt på utbytte',url:'/artikler/skatt-pa-utbytte',type:'Artikkel'}];
let selIdx=-1;
function openSearch(){document.getElementById('searchOverlay').classList.add('open');setTimeout(()=>document.getElementById('searchInput').focus(),50);doSearch('');}
function closeSearch(){document.getElementById('searchOverlay').classList.remove('open');document.getElementById('searchInput').value='';selIdx=-1;}
function closeSearchOnBg(e){if(e.target===document.getElementById('searchOverlay'))closeSearch();}
document.addEventListener('keydown',e=>{if(e.key==='/'&&document.activeElement.tagName!=='INPUT'){e.preventDefault();openSearch();}if(e.key==='Escape')closeSearch();});
function doSearch(q){const r=document.getElementById('searchResults');selIdx=-1;if(!q.trim()){r.innerHTML='<div class="nav-search-section">Populære</div>'+PAGES.slice(0,8).map(renderItem).join('');return;}const low=q.toLowerCase();const hits=PAGES.filter(p=>p.name.toLowerCase().includes(low));if(!hits.length){r.innerHTML='<div class="nav-search-empty">Ingen treff for «'+q+'»</div>';return;}const calcs=hits.filter(p=>p.type==='Kalkulator');const arts=hits.filter(p=>p.type==='Artikkel');let html='';if(calcs.length)html+='<div class="nav-search-section">Kalkulatorer</div>'+calcs.map(renderItem).join('');if(arts.length)html+='<div class="nav-search-section">Artikler</div>'+arts.map(renderItem).join('');r.innerHTML=html;}
function renderItem(p){return`<a href="${p.url}" class="nav-search-item"><span class="nav-search-item-icon">${p.icon}</span><span class="nav-search-item-label">${p.name}</span><span class="nav-search-item-type">${p.type}</span></a>`;}
function searchKey(e){const items=document.querySelectorAll('.nav-search-item');if(e.key==='ArrowDown'){selIdx=Math.min(selIdx+1,items.length-1);highlight(items);e.preventDefault();}if(e.key==='ArrowUp'){selIdx=Math.max(selIdx-1,0);highlight(items);e.preventDefault();}if(e.key==='Enter'&&selIdx>=0){items[selIdx].click();}}
function highlight(items){items.forEach((el,i)=>el.classList.toggle('selected',i===selIdx));}
</script>
<script src="/nav.js"></script>
<script>
// Nav søkefunksjon
const NAV_PAGES=[
  {icon:'📊',name:'Inflasjonskalkulator',url:'/',type:'Kalkulator'},
  {icon:'💰',name:'Lønnskalkulator',url:'/kalkulatorer/lonnskalkulator',type:'Kalkulator'},
  {icon:'📈',name:'Reallønn kalkulator',url:'/kalkulatorer/reallonnskalkulator',type:'Kalkulator'},
  {icon:'🏠',name:'Boligpris kalkulator',url:'/kalkulatorer/boligpriskalkulator',type:'Kalkulator'},
  {icon:'🏦',name:'Pensjonskalkulator',url:'/kalkulatorer/pensjonskalkulator',type:'Kalkulator'},
  {icon:'💼',name:'Skattekalkulator',url:'/kalkulatorer/skattekalkulator',type:'Kalkulator'},
  {icon:'📉',name:'Kjøpekraft kalkulator',url:'/kalkulatorer/kjopekraft',type:'Kalkulator'},
  {icon:'🔢',name:'Alle kalkulatorer',url:'/kalkulatorer',type:'Kalkulator'},
  {icon:'🩺',name:'Lege lønn 2025',url:'/artikler/lege-lonn',type:'Artikkel'},
  {icon:'🧠',name:'Psykolog lønn 2025',url:'/artikler/psykolog-lonn',type:'Artikkel'},
  {icon:'⚖️',name:'Advokat lønn 2025',url:'/artikler/advokat-lonn',type:'Artikkel'},
  {icon:'📚',name:'Lærer lønn 2025',url:'/artikler/laerer-lonn',type:'Artikkel'},
  {icon:'👮',name:'Politibetjent lønn 2025',url:'/artikler/politibetjent-lonn',type:'Artikkel'},
  {icon:'🏥',name:'Sykepleier lønn 2025',url:'/artikler/sykepleier-lonn',type:'Artikkel'},
  {icon:'⚙️',name:'Ingeniør lønn 2026',url:'/artikler/ingenior-lonn',type:'Artikkel'},
  {icon:'💻',name:'IT-lønn 2025',url:'/artikler/it-lonn',type:'Artikkel'},
  {icon:'📋',name:'Revisor lønn 2025',url:'/artikler/revisor-lonn',type:'Artikkel'},
  {icon:'📊',name:'Økonom lønn 2025',url:'/artikler/okonom-lonn',type:'Artikkel'},
  {icon:'🦴',name:'Fysioterapeut lønn 2025',url:'/artikler/fysioterapeut-lonn',type:'Artikkel'},
  {icon:'📰',name:'Alle artikler',url:'/artikler',type:'Artikkel'}
];
let navSelIdx=-1;
function toggleMobileNav(){
  const m=document.getElementById('nav-mobile');
  const b=document.getElementById('navBurger');
  if(!m||!b)return;
  const open=m.classList.toggle('open');
  b.classList.toggle('open',open);
  b.setAttribute('aria-expanded',open);
}
document.addEventListener('click',function(e){
  const m=document.getElementById('nav-mobile');
  const b=document.getElementById('navBurger');
  if(!m||!m.classList.contains('open'))return;
  if(!m.contains(e.target)&&!b.contains(e.target)){
    m.classList.remove('open');b.classList.remove('open');b.setAttribute('aria-expanded','false');
  }
});
function openSearch(){document.getElementById('searchOverlay').classList.add('open');setTimeout(()=>document.getElementById('searchInput').focus(),50);doSearch('');}
function closeSearch(){document.getElementById('searchOverlay').classList.remove('open');document.getElementById('searchInput').value='';navSelIdx=-1;}
function closeSearchOnBg(e){if(e.target===document.getElementById('searchOverlay'))closeSearch();}
function doSearch(q){
  const r=document.getElementById('searchResults');if(!r)return;navSelIdx=-1;
  if(!q.trim()){r.innerHTML='<div class="nav-search-section">Populære</div>'+NAV_PAGES.slice(0,8).map(navRender).join('');return;}
  const low=q.toLowerCase();const hits=NAV_PAGES.filter(p=>p.name.toLowerCase().includes(low));
  if(!hits.length){r.innerHTML='<div class="nav-search-empty">Ingen treff for «'+q+'»</div>';return;}
  const calcs=hits.filter(p=>p.type==='Kalkulator');const arts=hits.filter(p=>p.type==='Artikkel');
  let html='';
  if(calcs.length)html+='<div class="nav-search-section">Kalkulatorer</div>'+calcs.map(navRender).join('');
  if(arts.length)html+='<div class="nav-search-section">Artikler</div>'+arts.map(navRender).join('');
  r.innerHTML=html;
}
function navRender(p){return`<a href="${p.url}" class="nav-search-item"><span class="nav-search-item-icon">${p.icon}</span><span class="nav-search-item-label">${p.name}</span><span class="nav-search-item-type">${p.type}</span></a>`;}
function searchKey(e){
  const items=document.querySelectorAll('.nav-search-item');
  if(e.key==='ArrowDown'){navSelIdx=Math.min(navSelIdx+1,items.length-1);items.forEach((el,i)=>el.classList.toggle('selected',i===navSelIdx));e.preventDefault();}
  if(e.key==='ArrowUp'){navSelIdx=Math.max(navSelIdx-1,0);items.forEach((el,i)=>el.classList.toggle('selected',i===navSelIdx));e.preventDefault();}
  if(e.key==='Enter'&&navSelIdx>=0)items[navSelIdx].click();
  if(e.key==='Escape')closeSearch();
}
document.addEventListener('keydown',function(e){if(e.key==='/'&&document.activeElement.tagName!=='INPUT'&&document.activeElement.tagName!=='TEXTAREA'){e.preventDefault();openSearch();}if(e.key==='Escape')closeSearch();});
</script>
<script src="/site.js?v=20261207f" defer></script>
</body>
</html>'''


def kanoniser(html, aar):
    """Bytt ut nav, footer og avsluttende skript, og legg til felles stilark."""
    html = re.sub(r'<nav>.*?(?=<div class="hero">)', lambda m: NAV_BLOCK, html, count=1, flags=re.S)
    html = re.sub(r'<footer>.*', lambda m: FOOTER_OG_SKRIPT.replace('__AAR__', str(aar)), html, count=1, flags=re.S)
    if '/nav.css' not in html:
        html = html.replace('</head>', CSS_LINKS + '</head>', 1)
    return html
