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
  <a href="#" role="button" class="nav-mobile-sok" onclick="toggleMobileNav();openSearch();return false;">🔍 Søk</a>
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
  {icon:'🧾',name:'Skattekalkulator 2026',url:'/skattekalkulator',type:'Kalkulator'},
  {icon:'💰',name:'Nettolønnskalkulator',url:'/nettolønn-kalkulator',type:'Kalkulator'},
  {icon:'💼',name:'Lønnskalkulator – reallønn og kjøpekraft',url:'/lønnskalkulator',type:'Kalkulator'},
  {icon:'🏦',name:'Pensjonskalkulator',url:'/pensjonskalkulator',type:'Kalkulator'},
  {icon:'🏡',name:'Boliglånskalkulator',url:'/boliglånskalkulator',type:'Kalkulator'},
  {icon:'🏥',name:'Sykepengekalkulator',url:'/sykepenger-kalkulator',type:'Kalkulator'},
  {icon:'🔢',name:'Alle kalkulatorer',url:'/kalkulatorer',type:'Kalkulator'},
  {icon:'⏱️',name:'Timelønn kalkulator',url:'/timelønnskalkulator',type:'Kalkulator'},
  {icon:'⏱️',name:'Timelønnskalkulator',url:'/timelonn-kalkulator',type:'Kalkulator'},
  {icon:'💳',name:'Tabelltrekk kalkulator',url:'/tabelltrekk-kalkulator',type:'Kalkulator'},
  {icon:'🚗',name:'Kjøregodtgjørelse kalkulator',url:'/kjøregodtgjørelse-kalkulator',type:'Kalkulator'},
  {icon:'🏖️',name:'Feriepengekalkulator',url:'/feriepengekalkulator',type:'Kalkulator'},
  {icon:'🏢',name:'Arbeidsgiver-kalkulator',url:'/arbeidsgiver-kalkulator',type:'Kalkulator'},
  {icon:'🏛️',name:'Skatt på pensjon',url:'/skatt-pensjon-kalkulator',type:'Kalkulator'},
  {icon:'💰',name:'Formuesskatt kalkulator',url:'/formuesskatt-kalkulator',type:'Kalkulator'},
  {icon:'📜',name:'Arveavgift kalkulator',url:'/arveavgift-kalkulator',type:'Kalkulator'},
  {icon:'👶',name:'Foreldrepenger kalkulator',url:'/foreldrepenger-kalkulator',type:'Kalkulator'},
  {icon:'♿',name:'Uføretrygd Kalkulator',url:'/uforetrygd-kalkulator',type:'Kalkulator'},
  {icon:'💼',name:'Dagpenger kalkulator',url:'/dagpenger-kalkulator',type:'Kalkulator'},
  {icon:'🏘️',name:'Bostøtte kalkulator',url:'/bostøtte-kalkulator',type:'Kalkulator'},
  {icon:'👶',name:'Barnebidrag kalkulator',url:'/barnebidrag-kalkulator',type:'Kalkulator'},
  {icon:'🔢',name:'6G Kalkulator',url:'/6g-kalkulator',type:'Kalkulator'},
  {icon:'⚖️',name:'BMI Kalkulator',url:'/bmi-kalkulator',type:'Kalkulator'},
  {icon:'📏',name:'KMI Kalkulator',url:'/kmi-kalkulator',type:'Kalkulator'},
  {icon:'👶',name:'BMI Barn Kalkulator',url:'/bmi-barn-kalkulator',type:'Kalkulator'},
  {icon:'👨',name:'BMI Kalkulator Menn',url:'/bmi-kalkulator-menn',type:'Kalkulator'},
  {icon:'👩',name:'BMI Kalkulator Kvinner',url:'/bmi-kalkulator-dame',type:'Kalkulator'},
  {icon:'⚖️',name:'Vekt Kalkulator',url:'/vekt-kalkulator',type:'Kalkulator'},
  {icon:'🥗',name:'Kalori Kalkulator',url:'/kalori-kalkulator',type:'Kalkulator'},
  {icon:'🍺',name:'Promillekalkulator',url:'/promille-kalkulator',type:'Kalkulator'},
  {icon:'🍺',name:'Alkohol Kalkulator',url:'/alkohol-kalkulator',type:'Kalkulator'},
  {icon:'🤰',name:'Gravid Kalkulator',url:'/gravid-kalkulator',type:'Kalkulator'},
  {icon:'🏦',name:'Termin Kalkulator',url:'/termin-kalkulator',type:'Kalkulator'},
  {icon:'🏦',name:'Terminbeløp Kalkulator',url:'/terminbelop-kalkulator',type:'Kalkulator'},
  {icon:'🔄',name:'Refinansieringskalkulator – samle gjeld og lån',url:'/refinansieringskalkulator',type:'Kalkulator'},
  {icon:'💸',name:'Forbrukslånskalkulator – hva koster forbrukslånet?',url:'/forbrukslanskalkulator',type:'Kalkulator'},
  {icon:'💳',name:'Kredittkortgjeld-kalkulator – hvor lenge tar det å betale ned?',url:'/kredittkortgjeld-kalkulator',type:'Kalkulator'},
  {icon:'🏠',name:'Hvor mye kan jeg låne? – låneevne-kalkulator for bolig og boliglån',url:'/hvor-mye-kan-jeg-lane',type:'Kalkulator'},
  {icon:'💰',name:'Egenkapital-kalkulator – hvor mye egenkapital trenger du?',url:'/egenkapital-kalkulator',type:'Kalkulator'},
  {icon:'📋',name:'Dokumentavgift-kalkulator – avgift og gebyrer ved boligkjøp',url:'/dokumentavgift-kalkulator',type:'Kalkulator'},
  {icon:'⚖️',name:'Kjøpe eller leie bolig? – hva lønner seg?',url:'/kjope-eller-leie-kalkulator',type:'Kalkulator'},
  {icon:'🔑',name:'Depositum-kalkulator – hvor mye depositum kan du kreve?',url:'/depositum-kalkulator',type:'Kalkulator'},
  {icon:'🔑',name:'Råd til å leie? – hvor mye husleie har du råd til?',url:'/rad-til-a-leie-kalkulator',type:'Kalkulator'},
  {icon:'📊',name:'Beste aksjesparekonto 2026 – sammenligning av priser og tilbydere',url:'/artikler/beste-aksjesparekonto-2026',type:'Artikkel'},
  {icon:'📊',name:'Aksjesparekonto kalkulator – skatt ved uttak og ASK mot vanlig konto',url:'/aksjesparekonto-kalkulator',type:'Kalkulator'},
  {icon:'🏦',name:'Høyrentekonto kalkulator – rente etter skatt og inflasjon',url:'/hoyrentekonto-kalkulator',type:'Kalkulator'},
  {icon:'🥇',name:'Gull kalkulator – hva er gullet verdt?',url:'/gull-kalkulator',type:'Kalkulator'},
  {icon:'📈',name:'Gullpris i dag – pris per gram i kroner',url:'/gullpris-i-dag',type:'Kalkulator'},
  {icon:'💍',name:'585 gull (14 karat) – pris per gram',url:'/585-gull',type:'Kalkulator'},
  {icon:'🥈',name:'Sølv kalkulator – verdi og kilopris',url:'/solv-kalkulator',type:'Kalkulator'},
  {icon:'💳',name:'Kredittkort kalkulator – rentekostnad og bonus',url:'/kredittkort-kalkulator',type:'Kalkulator'},
  {icon:'🏦',name:'Hva er en høyrentekonto? Slik fungerer den',url:'/artikler/hva-er-en-hoyrentekonto',type:'Artikkel'},
  {icon:'💳',name:'Kredittkort rente – slik regnes renten ut',url:'/artikler/kredittkort-rente',type:'Artikkel'},
  {icon:'🏦',name:'Utlånsforskriften 2026 – krav til boliglån (belåningsgrad, gjeldsgrad, stresstest)',url:'/artikler/utlansforskriften',type:'Artikkel'},
  {icon:'💰',name:'Egenkapital ved boligkjøp 2026 – hvor mye trenger du?',url:'/artikler/egenkapital-boligkjop',type:'Artikkel'},
  {icon:'🔑',name:'Depositum 2026 – regler, depositumskonto og tilbakebetaling',url:'/artikler/depositum',type:'Artikkel'},
  {icon:'⚖️',name:'Kjøpe eller leie bolig? Fordeler og ulemper',url:'/artikler/kjope-eller-leie',type:'Artikkel'},
  {icon:'⚡',name:'Strømkalkulator',url:'/stromkalkulator',type:'Kalkulator'},
  {icon:'🏠',name:'Husleiekalkulator',url:'/husleiekalkulator',type:'Kalkulator'},
  {icon:'📊',name:'Indeksregulering Kalkulator',url:'/indeksregulering-kalkulator',type:'Kalkulator'},
  {icon:'🏘️',name:'Eiendomsskatt kalkulator',url:'/eiendomsskatt-kalkulator',type:'Kalkulator'},
  {icon:'🏠',name:'Boligverdi Kalkulator',url:'/boligverdi-kalkulator',type:'Kalkulator'},
  {icon:'📈',name:'KPI Kalkulator',url:'/kpi-kalkulator',type:'Kalkulator'},
  {icon:'📈',name:'Renters rente-kalkulator',url:'/renters-rente-kalkulator',type:'Kalkulator'},
  {icon:'🏦',name:'Sparekalkulator',url:'/sparekalkulator',type:'Kalkulator'},
  {icon:'📈',name:'Fond Kalkulator',url:'/fond-kalkulator',type:'Kalkulator'},
  {icon:'💱',name:'Valuta Kalkulator',url:'/valuta-kalkulator',type:'Kalkulator'},
  {icon:'🧾',name:'MVA-kalkulator',url:'/mva-kalkulator',type:'Kalkulator'},
  {icon:'📊',name:'Prosentkalkulator',url:'/prosent-kalkulator',type:'Kalkulator'},
  {icon:'🛣️',name:'Bompenge Kalkulator',url:'/bompenge-kalkulator',type:'Kalkulator'},
  {icon:'🚗',name:'Henger Kalkulator',url:'/henger-kalkulator',type:'Kalkulator'},
  {icon:'🚲',name:'Rulleomkrets Kalkulator',url:'/rulleomkrets-kalkulator',type:'Kalkulator'},
  {icon:'🌐',name:'Kalkulator på nett',url:'/kalkulator-pa-nett',type:'Kalkulator'},
  {icon:'🎓',name:'Studiepoeng Kalkulator',url:'/studiepoeng-kalkulator',type:'Kalkulator'},
  {icon:'👕',name:'Barneklær Størrelse',url:'/barneklær-størrelse',type:'Kalkulator'},
  {icon:'📊',name:'Median lønn Norge',url:'/artikler/median-lonn-norge',type:'Artikkel'},
  {icon:'☀️',name:'Feriepenger av sykepenger',url:'/artikler/feriepenger-sykepenger',type:'Artikkel'},
  {icon:'⚡',name:'Energimerking bolig 2026',url:'/artikler/energimerking-bolig',type:'Artikkel'},
  {icon:'♿',name:'Uføretrygd satser 2026',url:'/artikler/uforetrygd-satser',type:'Artikkel'},
  {icon:'👶',name:'Barnetrygd 2026',url:'/artikler/barnetrygd-satser',type:'Artikkel'},
  {icon:'👨‍👩‍👧',name:'Foreldrepermisjon 2026',url:'/artikler/foreldrepermisjon',type:'Artikkel'},
  {icon:'💰',name:'Lønnsoppgjøret 2026',url:'/artikler/lonnsoppgjor-2026',type:'Artikkel'},
  {icon:'📋',name:'Dagpenger 2026 – satser og krav',url:'/artikler/dagpenger-satser',type:'Artikkel'},
  {icon:'📄',name:'Skatteoppgjøret 2026',url:'/artikler/skatteoppgjor-2026',type:'Artikkel'},
  {icon:'🧓',name:'Pensjonsalder i Norge',url:'/artikler/pensjonsalder-norge',type:'Artikkel'},
  {icon:'📑',name:'Skattekort 2026',url:'/artikler/skattekort-guide',type:'Artikkel'},
  {icon:'🏥',name:'Sykemelding regler 2026',url:'/artikler/sykemelding-regler',type:'Artikkel'},
  {icon:'♿',name:'Søke uføretrygd 2026',url:'/artikler/uforetrygd-soknad',type:'Artikkel'},
  {icon:'📋',name:'Oppsigelsestid regler 2026',url:'/artikler/oppsigelsestid-regler',type:'Artikkel'},
  {icon:'🔢',name:'Grunnbeløpet (G) 2026',url:'/artikler/grunnbelop-2026',type:'Artikkel'},
  {icon:'🏛️',name:'Skatt på pensjon 2026',url:'/artikler/skatt-pa-pensjon',type:'Artikkel'},
  {icon:'⏰',name:'Overtid regler 2026',url:'/artikler/overtid-regler',type:'Artikkel'},
  {icon:'💼',name:'Gjennomsnittslønn Norge 2026',url:'/artikler/gjennomsnittslonn-norge',type:'Artikkel'},
  {icon:'🍼',name:'Pappaperm og Mammaperm 2026',url:'/artikler/pappaperm',type:'Artikkel'},
  {icon:'⚖️',name:'Arbeidsmiljøloven 2026',url:'/artikler/arbeidsmiljoloven',type:'Artikkel'},
  {icon:'📅',name:'NAV Utbetalingsdatoer 2026',url:'/artikler/nav-utbetalingsdatoer',type:'Artikkel'},
  {icon:'🏦',name:'AFP – Avtalefestet Pensjon 2026',url:'/artikler/afp-pensjon',type:'Artikkel'},
  {icon:'📊',name:'Tabelltrekk Kalkulator 2026',url:'/artikler/tabelltrekk-kalkulator',type:'Artikkel'},
  {icon:'📋',name:'Skattelistene 2026 – Søk og Se Hvem Søkte',url:'/artikler/skattelistene',type:'Artikkel'},
  {icon:'💼',name:'Årslønn Kalkulator 2026 – Konverter Lønn',url:'/artikler/arslonn-kalkulator',type:'Artikkel'},
  {icon:'🏥',name:'Frikortgrense 2026 – Helfo Frikort og Egenandeler',url:'/artikler/frikortgrense-2026',type:'Artikkel'},
  {icon:'🚗',name:'Kilometergodtgjørelse 2026 – Satser og Reisefradrag',url:'/artikler/kilometergodtgjorelse',type:'Artikkel'},
  {icon:'🏛️',name:'Lønnstrinn 2026 – Oslo Kommune, Staten og KS',url:'/artikler/lonnstrinn',type:'Artikkel'},
  {icon:'💰',name:'Formuesskatt 2026 – Satser, Grense og Beregning',url:'/artikler/formuesskatt',type:'Artikkel'},
  {icon:'🏦',name:'Pensjonssparing 2026 – Pensjonskalkulator og Tips',url:'/artikler/pensjonssparing',type:'Artikkel'},
  {icon:'🚗',name:'Reisefradrag 2026 – Kalkulator for Pendlere',url:'/artikler/reisefradrag',type:'Artikkel'},
  {icon:'🏢',name:'Arbeidsgiveravgift 2026 – Satser, Soner og Kalkulator',url:'/artikler/arbeidsgiveravgift',type:'Artikkel'},
  {icon:'🚗',name:'Firmabil 2026 – Skatt, Fordelsbeskatning og Kalkulator',url:'/artikler/firmabil',type:'Artikkel'},
  {icon:'🏛️',name:'Skatt på Arv 2026 – Arveavgift, Regler og Kalkulator',url:'/artikler/skatt-pa-arv',type:'Artikkel'},
  {icon:'🏦',name:'Skattefradrag Boliglån 2026 – Rentefradrag Kalkulator',url:'/artikler/skattefradrag-boliglaan',type:'Artikkel'},
  {icon:'⚡',name:'Strømkalkulator 2026 – Beregn Strømforbruk og Strømkostnad',url:'/artikler/stromkalkulator',type:'Artikkel'},
  {icon:'🎓',name:'Lærer og Lektor Lønn 2026 – Lønnskalkulator og Lønnstrinn',url:'/artikler/laerer-lonn-kalkulator',type:'Artikkel'},
  {icon:'🍼',name:'Foreldrepenger Kalkulator 2026 – Beregn Foreldrepenger fra NAV',url:'/artikler/foreldrepenger-kalkulator',type:'Artikkel'},
  {icon:'💰',name:'Rentekalkulator Sparing 2026 – Beregn Renter på Sparekonto',url:'/artikler/rentekalkulator-sparing',type:'Artikkel'},
  {icon:'♿',name:'Uføretrygd Skatt Kalkulator 2026 – Beregn Skatt på Uføretrygd',url:'/artikler/uforetrygd-skatt-kalkulator',type:'Artikkel'},
  {icon:'👨‍👧',name:'Barnebidrag 2026 – Satser, Regler og Kalkulator',url:'/artikler/barnebidrag-satser',type:'Artikkel'},
  {icon:'📋',name:'Skattemelding 2026 – Guide til Altinn, Frister og Fradrag',url:'/artikler/skattemelding-guide-2026',type:'Artikkel'},
  {icon:'⚡',name:'Spotpris Strøm 2026 – Hva er Spotpris? Priser Time for Time',url:'/artikler/spotpris-strom-guide',type:'Artikkel'},
  {icon:'💱',name:'Euro Kurs og Dollar Kurs 2026 – EUR/NOK og USD/NOK Guide',url:'/artikler/euro-kurs-dollar-kurs',type:'Artikkel'},
  {icon:'🇬🇧',name:'Pund Kurs 2026 – GBP til NOK og NOK til GBP Guide',url:'/artikler/pund-kurs-gbp-nok',type:'Artikkel'},
  {icon:'🇸🇪',name:'Svensk Krone Kurs 2026 – SEK til NOK og NOK til SEK Guide',url:'/artikler/svensk-krone-sek-nok',type:'Artikkel'},
  {icon:'🇩🇰',name:'Dansk Krone Kurs 2026 – DKK til NOK og NOK til DKK Guide',url:'/artikler/dansk-krone-dkk-nok',type:'Artikkel'},
  {icon:'🇺🇸',name:'Dollar Kurs 2026 – USD til NOK og NOK til USD Guide',url:'/artikler/dollar-kurs-usd-nok',type:'Artikkel'},
  {icon:'🇪🇺',name:'Euro Kurs 2026 – EUR til NOK og NOK til EUR Guide',url:'/artikler/euro-kurs-eur-nok',type:'Artikkel'},
  {icon:'🇵🇱',name:'NOK til PLN 2026 – Norsk Krone til Zloty Kurs',url:'/artikler/norsk-krone-zloty-nok-pln',type:'Artikkel'},
  {icon:'🔄',name:'Oversetter Norsk Polsk – Norsk til Polsk og Polsk til Norsk',url:'/artikler/oversetter-norsk-polsk',type:'Artikkel'},
  {icon:'🇪🇸',name:'Oversetter Norsk Spansk – Norsk til Spansk og Spansk til Norsk',url:'/artikler/oversetter-norsk-spansk',type:'Artikkel'},
  {icon:'🌙',name:'Oversetter Norsk Arabisk – Norsk til Arabisk og Arabisk til Norsk',url:'/artikler/oversetter-norsk-arabisk',type:'Artikkel'},
  {icon:'🇱🇹',name:'Oversetter Norsk Litauisk – Norsk til Litauisk og Litauisk til Norsk',url:'/artikler/oversetter-norsk-litauisk',type:'Artikkel'},
  {icon:'🇷🇺',name:'Oversetter Norsk Russisk – Norsk til Russisk og Russisk til Norsk',url:'/artikler/oversetter-norsk-russisk',type:'Artikkel'},
  {icon:'🇺🇦',name:'Oversetter Norsk Ukrainsk – Norsk til Ukrainsk og Ukrainsk til Norsk',url:'/artikler/oversetter-norsk-ukrainsk',type:'Artikkel'},
  {icon:'🇬🇧',name:'Oversetter Norsk Engelsk – Norsk til Engelsk og Engelsk til Norsk',url:'/artikler/oversetter-norsk-engelsk',type:'Artikkel'},
  {icon:'🇩🇪',name:'Oversetter Norsk Tysk – Norsk til Tysk og Tysk til Norsk',url:'/artikler/oversetter-norsk-tysk',type:'Artikkel'},
  {icon:'🇫🇷',name:'Oversetter Norsk Fransk – Norsk til Fransk og Fransk til Norsk',url:'/artikler/oversetter-norsk-fransk',type:'Artikkel'},
  {icon:'🇷🇴',name:'Oversetter Norsk Rumensk – Norsk til Rumensk og Rumensk til Norsk',url:'/artikler/oversetter-norsk-rumensk',type:'Artikkel'},
  {icon:'⚖️',name:'Minstelønn Norge 2026 – Satser for 16, 18 år og alle bransjer',url:'/artikler/minstelonn-norge',type:'Artikkel'},
  {icon:'👶',name:'Barnehagelærer lønn 2026 – Årslønn og lønn med erfaring',url:'/artikler/barnehagelarer-lonn',type:'Artikkel'},
  {icon:'🏠',name:'Boliglån rente 2026 – Beste rente, fastrente og flytende',url:'/artikler/boliglaan-rente',type:'Artikkel'},
  {icon:'📄',name:'Oppsigelse Mal 2026 – Gratis oppsigelsesbrev mal',url:'/artikler/oppsigelse-mal',type:'Artikkel'},
  {icon:'🧾',name:'Minstefradrag 2026 – Satser, beregning og personfradrag',url:'/artikler/minstefradrag',type:'Artikkel'},
  {icon:'🚗',name:'Reisefradrag 2026 – Pendlerfradrag, satser og beregning',url:'/artikler/pendlerfradrag',type:'Artikkel'},
  {icon:'🏛️',name:'Fagforeningskontingent 2026 – Fradrag, satser og oversikt',url:'/artikler/fagforeningskontingent',type:'Artikkel'},
  {icon:'💼',name:'IPS 2026 – Individuell pensjonssparing, fradrag og satser',url:'/artikler/ips-pensjonssparing',type:'Artikkel'},
  {icon:'🏠',name:'Skatt på utleieinntekt 2026 – regler, satser og skattefri grense',url:'/artikler/skatt-utleieinntekt',type:'Artikkel'},
  {icon:'📋',name:'Dokumentavgift 2026 – sats, beregning og fritak ved boligkjøp',url:'/artikler/dokumentavgift',type:'Artikkel'},
  {icon:'🛡️',name:'Innboforsikring 2026 – pris, dekning og hva du må vite',url:'/artikler/innboforsikring',type:'Artikkel'},
  {icon:'🚗',name:'Bilforsikring 2026 – pris, dekning og bonus/malus forklart',url:'/artikler/bilforsikring',type:'Artikkel'},
  {icon:'✈️',name:'Reiseforsikring 2026 – pris, dekning og hva du må vite',url:'/artikler/reiseforsikring',type:'Artikkel'},
  {icon:'🏠',name:'Kjøpe bolig 2026 – komplett guide til boligkjøp i Norge',url:'/artikler/boligkjop-guide',type:'Artikkel'},
  {icon:'🏡',name:'Selge bolig 2026 – komplett guide til boligsalg i Norge',url:'/artikler/boligselg-guide',type:'Artikkel'},
  {icon:'👶',name:'Barnehagepris 2026 – makspris, søskenmoderasjon og gratis kjernetid',url:'/artikler/barnehage-pris',type:'Artikkel'},
  {icon:'⚡',name:'Strøm fastpris 2026 – er fastpris eller spotpris billigst?',url:'/artikler/strom-fastpris',type:'Artikkel'},
  {icon:'🏫',name:'SFO-pris 2026 – makspris, moderasjon og gratis SFO',url:'/artikler/sfo-pris',type:'Artikkel'},
  {icon:'🎁',name:'Skatt på gave 2026 – hva er skattefritt og hva er skattepliktig?',url:'/artikler/gave-skatt',type:'Artikkel'},
  {icon:'🎓',name:'Rentefritak studielån 2026 – hvem kan søke og hvordan?',url:'/artikler/studielaan-rentefri',type:'Artikkel'},
  {icon:'🏥',name:'AAP 2026 – arbeidsavklaringspenger satser, beregning og søknad',url:'/artikler/aap-satser',type:'Artikkel'},
  {icon:'🏠',name:'Bostøtte 2026 – hvem kan søke, beregning og grenser',url:'/artikler/bostotte',type:'Artikkel'},
  {icon:'👴',name:'Alderspensjon 2026 – satser, beregning og uttak fra Folketrygden',url:'/artikler/alderspensjon-satser',type:'Artikkel'},
  {icon:'📊',name:'Skatt på aksjer og aksjefond 2026 – aksjonærmodellen, utbytte og gevinst',url:'/artikler/skatt-aksjer',type:'Artikkel'},
  {icon:'💼',name:'Aksjesparekonto ASK 2026 – komplett guide til regler og skattefordeler',url:'/artikler/aksjesparekonto',type:'Artikkel'},
  {icon:'🎯',name:'IPS Individuell Pensjonssparing 2026 – 25 000 kr sparegrense og 22 % skattefradrag',url:'/artikler/ips-pensjonssparing-2026',type:'Artikkel'},
  {icon:'👶',name:'Barnetrygd 2026 – satser, beregning, utbetalingsdatoer og regler',url:'/artikler/barnetrygd-2026',type:'Artikkel'},
  {icon:'🍼',name:'Kontantstøtte 2026 – satser, beregning, hvem har rett og søknad',url:'/artikler/kontantstotte-2026',type:'Artikkel'},
  {icon:'👨‍👩‍👧',name:'Foreldrepenger 2026 – satser, beregning, uker og regler',url:'/artikler/foreldrepenger-satser',type:'Artikkel'},
  {icon:'🏥',name:'Sykepenger 2026 – satser, beregning, arbeidsgiverperiode og regler',url:'/artikler/sykepenger-satser',type:'Artikkel'},
  {icon:'🍼',name:'Engangsstønad 2026 – 92 648 kr ved fødsel uten foreldrepenger',url:'/artikler/engangsstonad',type:'Artikkel'},
  {icon:'🤰',name:'Svangerskapspenger 2026 – satser, vilkår og søknad for gravide',url:'/artikler/svangerskapspenger',type:'Artikkel'},
  {icon:'🏠',name:'Hjemmekontor skattefradrag 2026 – standardfradrag 2 160 kr eller faktiske kostnader',url:'/artikler/hjemmekontor-fradrag',type:'Artikkel'},
  {icon:'🏦',name:'Gjeldsrentefradrag 2026 – fradrag for renter på boliglån og all gjeld',url:'/artikler/gjeldsrenter-fradrag',type:'Artikkel'},
  {icon:'👶',name:'Foreldrefradrag 2026 – fradrag for barnehage, SFO og barnepass (maks 15 000 kr for første barn)',url:'/artikler/foreldrefradrag',type:'Artikkel'},
  {icon:'🏥',name:'Frikort 2026 – grense 3 165 kr, regler og hva som teller som egenandel',url:'/artikler/frikort-regler',type:'Artikkel'},
  {icon:'💊',name:'Egenandeler 2026 – satser for lege, sykehus, psykolog og fysioterapi',url:'/artikler/egenandel-2026',type:'Artikkel'},
  {icon:'🌞',name:'Feriepengerkalkulator 2026 – beregn feriepenger og skatt (10,2% / 12%)',url:'/artikler/feriepenger-kalkulator',type:'Artikkel'},
  {icon:'📅',name:'Ferieregler 2026 – ferieloven, 25 virkedager, sommerferierett og varslingsfrist',url:'/artikler/feriepenger-regler',type:'Artikkel'},
  {icon:'🏘️',name:'Eiendomsskatt 2026 – satser, beregning, fritak og klage',url:'/artikler/eiendomsskatt-regler',type:'Artikkel'},
  {icon:'🤝',name:'Sosialhjelp 2026 – satser, søknad og rettigheter (ekonomisk sosialhjelp)',url:'/artikler/sosialhjelp-satser',type:'Artikkel'},
  {icon:'💰',name:'Skatt på bonus 2026 – marginalskatt, beregning og kalkulator',url:'/artikler/bonus-skatt',type:'Artikkel'},
  {icon:'🍽️',name:'Diettgodtgjørelse 2026 – satser, regler og kalkulator',url:'/artikler/diettgodtgjorelse',type:'Artikkel'},
  {icon:'🎁',name:'Naturalytelser og skatt 2026 – telefon, firmabil, treningsstudio og mer',url:'/artikler/naturalytelser-skatt',type:'Artikkel'},
  {icon:'🌿',name:'Tjenestepensjon 2026 – OTP, innskuddspensjon og regler',url:'/artikler/tjenestepensjon-regler',type:'Artikkel'},
  {icon:'₿',name:'Kryptoskatt 2026 – Skatt på Bitcoin og Kryptovaluta i Norge',url:'/artikler/kryptoskatt',type:'Artikkel'},
  {icon:'💜',name:'Enslig forsørger – Skatteklasse 2 (avviklet) og rettigheter 2026',url:'/artikler/enslig-forsorger',type:'Artikkel'},
  {icon:'🏢',name:'Selvstendig næringsdrivende skatt 2026 – ENK og Frilans',url:'/artikler/selvstendig-naeringsdrivende-skatt',type:'Artikkel'},
  {icon:'🚨',name:'Permittering 2026 – Regler, Varselfrist og Dagpenger',url:'/artikler/permittering',type:'Artikkel'},
  {icon:'🎓',name:'Studielån fra Lånekassen 2026 – Satser, Stipend og Tilbakebetaling',url:'/artikler/studielan-lanekassen',type:'Artikkel'},
  {icon:'⚡',name:'Elbil-fordeler og Avgifter 2026 – Komplett Guide',url:'/artikler/elbil-fordeler-avgifter',type:'Artikkel'},
  {icon:'🏠',name:'Skatt ved Boligsalg 2026 – Skattefritak, Gevinstskatt og Regler',url:'/artikler/skatt-boligsalg',type:'Artikkel'},
  {icon:'⚖️',name:'Arv og Arverett 2026 – Pliktdelsarv, Fribeløp og Testament',url:'/artikler/arv-arverett',type:'Artikkel'},
  {icon:'🛠️',name:'Ingeniørlønn 2026 – Gjennomsnitt, Sektor og Lønnskalkulator',url:'/artikler/ingenior-lonn',type:'Artikkel'},
  {icon:'💼',name:'Siviløkonomlønn 2026 – Hva tjener en siviløkonom?',url:'/artikler/sivilokonom-lonn',type:'Artikkel'},
  {icon:'📈',name:'Lønnsvekst 2026 – Historikk, Reallønn og Prognose',url:'/artikler/lonnsvekst',type:'Artikkel'},
  {icon:'🏡',name:'Hvem Eier Eiendom? GNR/BNR Guide',url:'/artikler/hvem-eier-eiendom',type:'Artikkel'},
  {icon:'🏥',name:'Arbeidsavklaringspenger AAP 2026',url:'/artikler/arbeidsavklaringspenger',type:'Artikkel'},
  {icon:'📖',name:'Hva er inflasjon?',url:'/artikler/hva-er-inflasjon',type:'Artikkel'},
  {icon:'🏠',name:'Husleieøkning 2026',url:'/artikler/husleieoekning-2026',type:'Artikkel'},
  {icon:'💼',name:'Reallønnsvekst 2026',url:'/artikler/reallonnsvekst-2026',type:'Artikkel'},
  {icon:'💰',name:'Nominell rente',url:'/artikler/nominell-rente',type:'Artikkel'},
  {icon:'📈',name:'Kroneverdi historisk',url:'/artikler/kroneverdi-historisk',type:'Artikkel'},
  {icon:'🏖️',name:'Feriepenger prosent',url:'/artikler/feriepenger-prosent',type:'Artikkel'},
  {icon:'🏠',name:'Indeksregulering husleie',url:'/artikler/indeksregulering-husleie',type:'Artikkel'},
  {icon:'📊',name:'Konsumprisindeksen 2026',url:'/artikler/konsumprisindeksen-2026',type:'Artikkel'},
  {icon:'📉',name:'Rentehevinger og inflasjon',url:'/artikler/rentehevinger-og-inflasjon',type:'Artikkel'},
  {icon:'🛡️',name:'Beskytt sparepengene',url:'/artikler/slik-beskytter-du-sparepengene',type:'Artikkel'},
  {icon:'📊',name:'Norsk inflasjon historisk',url:'/artikler/norsk-inflasjon-historisk',type:'Artikkel'},
  {icon:'💳',name:'Beste kredittkort 2026',url:'/artikler/beste-kredittkort-2026',type:'Artikkel'},
  {icon:'🏦',name:'Beste sparekonto 2026',url:'/artikler/beste-sparekonto-2026',type:'Artikkel'},
  {icon:'💸',name:'Beste forbrukslån 2026',url:'/artikler/beste-forbrukslan-2026',type:'Artikkel'},
  {icon:'🔄',name:'Refinansiering av gjeld',url:'/artikler/refinansiering-av-gjeld',type:'Artikkel'},
  {icon:'🏦',name:'BSU 2026',url:'/artikler/bsu-2026',type:'Artikkel'},
  {icon:'📋',name:'SIFO-budsjett',url:'/artikler/sifo-budsjett',type:'Artikkel'},
  {icon:'📈',name:'Skatt på aksjegevinst',url:'/artikler/skatt-pa-aksjegevinst',type:'Artikkel'},
  {icon:'💰',name:'Skatt på utbytte',url:'/artikler/skatt-pa-utbytte',type:'Artikkel'},
  {icon:'🩺',name:'Lege lønn – hva tjener leger i Norge?',url:'/artikler/lege-lonn',type:'Artikkel'},
  {icon:'🧠',name:'Psykolog lønn – hva tjener psykologer?',url:'/artikler/psykolog-lonn',type:'Artikkel'},
  {icon:'⚖️',name:'Advokat lønn – hva tjener advokater?',url:'/artikler/advokat-lonn',type:'Artikkel'},
  {icon:'📚',name:'Lærer lønn – hva tjener lærere?',url:'/artikler/laerer-lonn',type:'Artikkel'},
  {icon:'👮',name:'Politibetjent lønn – hva tjener politiet?',url:'/artikler/politibetjent-lonn',type:'Artikkel'},
  {icon:'🏥',name:'Sykepleier lønn – hva tjener sykepleiere?',url:'/artikler/sykepleier-lonn',type:'Artikkel'},
  {icon:'💻',name:'IT-lønn – hva tjener utviklere?',url:'/artikler/it-lonn',type:'Artikkel'},
  {icon:'📋',name:'Revisor lønn – hva tjener revisorer?',url:'/artikler/revisor-lonn',type:'Artikkel'},
  {icon:'📊',name:'Økonom lønn – hva tjener siviløkonomer?',url:'/artikler/okonom-lonn',type:'Artikkel'},
  {icon:'🦴',name:'Fysioterapeut lønn – hva tjener fysioterapeuter?',url:'/artikler/fysioterapeut-lonn',type:'Artikkel'},
  {icon:'📰',name:'Alle artikler',url:'/artikler',type:'Artikkel'},
  {icon:'📚',name:'Ressurser om inflasjon og økonomi',url:'/ressurser',type:'Artikkel'}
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
