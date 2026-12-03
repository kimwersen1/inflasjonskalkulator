#!/usr/bin/env python3
"""
fix-nav-v2.py — Patcher ALLE HTML-filer til å bruke nav.css (lik forsiden).
Erstatter gammel inline nav-CSS + enkel nav-blokk med:
  1. <link rel="stylesheet" href="/nav.css"> i <head>
  2. Full nav + mobile-meny + søk-overlay HTML etter <body>
  3. Fjerner gammel inline nav-CSS fra <style>-blokken

Kjør fra roten av inflasjonskalkulator-repoet:
  python3 fix-nav-v2.py
"""

import os, re, glob

# ---- Korrekt nav HTML (identisk med forsiden) ----
FULL_NAV_HTML = """<nav>
  <div class="nav-inner">
    <a href="/" class="nav-logo">💰 Inflasjonskalkulator.no</a>
    <ul class="nav-links">
      <li><a href="/">Hjem</a></li>
      <li><a href="/kalkulatorer.html">Kalkulatorer</a></li>
      <li><a href="/artikler/">Artikler</a></li>
    </ul>
    <button class="nav-burger" id="navBurger" aria-label="Meny" onclick="toggleMobileNav()">
      <span></span><span></span><span></span>
    </button>
  </div>
</nav>
<div class="nav-mobile" id="nav-mobile">
  <div class="nav-section">Kalkulatorer</div>
  <a href="/">📊 Inflasjonskalkulator</a>
  <a href="/kpi-kalkulator">📈 KPI Kalkulator</a>
  <a href="/husleiekalkulator">🏠 Husleiekalkulator</a>
  <a href="/lonnskalkulator">💼 Lønnskalkulator</a>
  <a href="/boliglanskalkulator">🏡 Boliglånskalkulator</a>
  <a href="/renters-rente-kalkulator">📈 Renters rente</a>
  <a href="/nettolonn-kalkulator">💰 Nettolønnskalkulator</a>
  <a href="/pensjonskalkulator">🏦 Pensjonskalkulator</a>
  <a href="/kalkulatorer.html" class="nav-mobile-alle">→ Se alle kalkulatorer</a>
  <div class="nav-section">Artikler &amp; mer</div>
  <a href="/artikler/">📰 Artikler</a>
</div>
<div class="nav-search-overlay" id="searchOverlay" onclick="closeSearchOnBg(event)">
  <div class="nav-search-box">
    <div class="nav-search-input-wrap">
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg>
      <input class="nav-search-input" id="searchInput" placeholder="Søk etter kalkulator eller artikkel..." autocomplete="off" oninput="doSearch(this.value)" onkeydown="searchKey(event)">
      <button class="nav-search-close" onclick="closeSearch()">ESC</button>
    </div>
    <div class="nav-search-results" id="searchResults"></div>
  </div>
</div>"""

# ---- Nav JS (mobile toggle + søk) ----
NAV_JS = """<script>
function toggleMobileNav(){
  var m=document.getElementById('nav-mobile');
  var b=document.getElementById('navBurger');
  if(m){m.classList.toggle('open');}
  if(b){b.classList.toggle('open');}
}
function closeSearch(){
  var o=document.getElementById('searchOverlay');
  if(o){o.classList.remove('open');}
}
function closeSearchOnBg(e){
  if(e.target===document.getElementById('searchOverlay'))closeSearch();
}
function doSearch(v){
  var r=document.getElementById('searchResults');
  if(!r)return;
  if(!v||v.length<2){r.innerHTML='';return;}
  r.innerHTML='<div class="nav-search-empty">Søker...</div>';
}
function searchKey(e){if(e.key==='Escape')closeSearch();}
document.addEventListener('keydown',function(e){if(e.key==='Escape')closeSearch();});
</script>"""

# CSS-regler som skal fjernes fra inline <style> (de er nå i nav.css)
NAV_CSS_PATTERNS = [
    r'nav\{background[^}]+\}',
    r'\.nav-inner\{[^}]+\}',
    r'\.nav-logo\{[^}]+\}',
    r'\.nav-links\{[^}]+\}',
    r'\.nav-links a\{[^}]+\}',
    r'\.nav-links a:hover\{[^}]+\}',
    r'@media\(max-width:600px\)\{\.nav-links\{display:none\}\}',
    r'@media\(max-width:600px\)\{\.nav-links\{[^}]+\}\}',
]


def clean_inline_nav_css(style_block):
    """Fjern nav-relatert inline CSS fra en <style>-blokk."""
    result = style_block
    for pattern in NAV_CSS_PATTERNS:
        result = re.sub(pattern, '', result)
    # Fjern doble newlines etter fjerning
    result = re.sub(r'\n{3,}', '\n\n', result)
    return result


def fix_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content
    changes = []

    # 1. Legg til nav.css link i <head> hvis den mangler
    if '/nav.css' not in content:
        # Legg til rett før </head>
        content = content.replace('</head>', '<link rel="stylesheet" href="/nav.css">\n</head>', 1)
        changes.append('la til nav.css link')

    # 2. Rens gammel inline nav-CSS fra <style>-blokker
    def clean_style(m):
        cleaned = clean_inline_nav_css(m.group(0))
        return cleaned

    new_content = re.sub(r'<style[^>]*>.*?</style>', clean_style, content, flags=re.DOTALL)
    if new_content != content:
        content = new_content
        changes.append('fjernet inline nav-CSS')

    # 3. Erstatt gammel enkel nav med full nav
    # Pattern: <nav>...</nav> etterfulgt av IKKE nav-mobile / nav-search
    nav_match = re.search(r'<nav>.*?</nav>', content, re.DOTALL)
    if nav_match:
        existing_nav = nav_match.group(0)
        # Sjekk om dette allerede er den fulle nav (med nav-burger)
        if 'nav-burger' not in content and 'nav-mobile' not in content:
            # Enkel nav — erstatt med full nav
            # Finn posisjonen og erstatt bare nav-blokken
            content = content[:nav_match.start()] + FULL_NAV_HTML + content[nav_match.end():]
            changes.append('erstattet enkel nav med full nav + hamburger + søk')
        elif 'nav-burger' not in content:
            # Har kanskje nav-mobile men ikke burger — erstatt
            # Finn nav + alt etter til </div> for nav-mobile
            nav_section_match = re.search(r'<nav>.*?</div>\s*</div>\s*</nav>', content, re.DOTALL)
            if nav_section_match:
                content = content[:nav_section_match.start()] + FULL_NAV_HTML + content[nav_section_match.end():]
                changes.append('oppgraderte nav med hamburger')

    # 4. Legg til nav JS før </body> hvis det mangler
    if 'toggleMobileNav' not in content and '<nav>' in content:
        content = content.replace('</body>', NAV_JS + '\n</body>', 1)
        changes.append('la til nav JS')

    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        return changes
    return []


def main():
    base = os.path.dirname(os.path.abspath(__file__))

    patterns = [
        os.path.join(base, '*.html'),
        os.path.join(base, 'artikler', '*.html'),
    ]

    all_files = []
    for pattern in patterns:
        all_files.extend(glob.glob(pattern))
    all_files.sort()

    print(f"🔍 Sjekker {len(all_files)} HTML-filer...")
    print()

    fixed = 0
    ok = 0

    for filepath in all_files:
        filename = os.path.relpath(filepath, base)
        changes = fix_file(filepath)
        if changes:
            print(f"  ✅ FIKSET {filename}: {', '.join(changes)}")
            fixed += 1
        else:
            ok += 1

    print()
    print(f"📊 Resultat:")
    print(f"   ✅ OK uten endringer: {ok}")
    print(f"   🔧 Fikset: {fixed}")
    print()
    print("✨ Ferdig!")


if __name__ == '__main__':
    main()
