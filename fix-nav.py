#!/usr/bin/env python3
"""
fix-nav.py — Patcher nav og footer på ALLE HTML-filer automatisk.
Kjør: python3 fix-nav.py
Idempotent: trygt å kjøre mange ganger.
"""

import os
import re
import glob

# ---- Korrekt nav HTML ----
CORRECT_NAV = """<nav>
  <div class="nav-inner">
    <a href="/" class="nav-logo">💰 Inflasjonskalkulator.no</a>
    <ul class="nav-links">
      <li><a href="/">Hjem</a></li>
      <li><a href="/kalkulatorer.html">Kalkulatorer</a></li>
      <li><a href="/artikler/">Artikler</a></li>
    </ul>
  </div>
</nav>"""

# ---- Korrekt nav CSS ----
CORRECT_NAV_CSS = """nav{background:#0f172a;padding:0 1.5rem}
.nav-inner{max-width:1100px;margin:0 auto;display:flex;align-items:center;justify-content:space-between;height:54px}
.nav-logo{font-family:'Syne',sans-serif;font-weight:800;font-size:1.05rem;color:#fff;text-decoration:none}
.nav-links{display:flex;gap:1.5rem;list-style:none}
.nav-links a{color:rgba(255,255,255,0.75);text-decoration:none;font-size:0.88rem;font-weight:500}
.nav-links a:hover{color:#fff}
@media(max-width:600px){.nav-links{display:none}}"""

# ---- Korrekt footer HTML ----
CORRECT_FOOTER_START = '<footer>'
CORRECT_FOOTER_CSS = """footer{background:#0f172a;color:rgba(255,255,255,0.5);text-align:center;padding:2rem 1rem;font-size:0.82rem;margin-top:3rem}
footer a{color:rgba(255,255,255,0.6);text-decoration:none}
footer a:hover{color:#fff}"""


def fix_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()

    original = content
    changes = []

    # 1. Fix nav HTML — sjekk om nav-inner er riktig
    # Finn eksisterende <nav>...</nav>
    nav_match = re.search(r'<nav>.*?</nav>', content, re.DOTALL)
    if nav_match:
        existing_nav = nav_match.group(0)
        # Sjekk om kalkulatorer.html er i nav-linkene
        if '/kalkulatorer.html' not in existing_nav or 'nav-logo' not in existing_nav:
            content = content[:nav_match.start()] + CORRECT_NAV + content[nav_match.end():]
            changes.append('nav HTML')
        # Sjekk at alle tre lenker er der
        elif ('Hjem' not in existing_nav or
              'Kalkulatorer' not in existing_nav or
              'Artikler' not in existing_nav):
            content = content[:nav_match.start()] + CORRECT_NAV + content[nav_match.end():]
            changes.append('nav lenker')

    # 2. Fix nav CSS
    if 'nav{background:#0f172a' not in content and '.nav-inner{' not in content:
        # Prøv å finne eksisterende nav CSS og erstatt
        nav_css_match = re.search(r'nav\{[^}]*background[^}]*\}', content)
        if nav_css_match:
            # Kompleks erstatning — hopp over for nå, logg
            changes.append('nav CSS (manuell sjekk anbefalt)')

    # 3. Sjekk at footer har riktig CSS
    if 'footer{background:#0f172a' not in content:
        # Prøv å finne og fikse footer CSS
        footer_css_match = re.search(r'footer\{[^}]*\}', content)
        if footer_css_match:
            old_footer_css = footer_css_match.group(0)
            if '#0f172a' not in old_footer_css:
                content = content.replace(old_footer_css,
                    'footer{background:#0f172a;color:rgba(255,255,255,0.5);text-align:center;padding:2rem 1rem;font-size:0.82rem;margin-top:3rem}')
                changes.append('footer CSS farge')

    # 4. Sjekk footer link CSS
    if 'footer a{color:rgba(255,255,255,0.6)' not in content and '<footer' in content:
        # Se om det finnes noen footer a styling
        fa_match = re.search(r'footer a\{[^}]*\}', content)
        if not fa_match:
            # Prøv å legge til etter footer{...}
            footer_rule_match = re.search(r'(footer\{[^}]*\})', content)
            if footer_rule_match:
                insert_pos = footer_rule_match.end()
                addition = '\nfooter a{color:rgba(255,255,255,0.6);text-decoration:none}\nfooter a:hover{color:#fff}'
                content = content[:insert_pos] + addition + content[insert_pos:]
                changes.append('footer a CSS')

    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        return changes
    return []


def main():
    base = os.path.dirname(os.path.abspath(__file__))

    # Finn alle HTML-filer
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
    skipped = []

    for filepath in all_files:
        filename = os.path.relpath(filepath, base)

        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        issues = []

        # Sjekk nav
        if '<nav>' not in content:
            issues.append('MANGLER <nav>')
        elif '/kalkulatorer.html' not in content:
            issues.append('nav mangler Kalkulatorer-lenke')
        elif 'nav-logo' not in content:
            issues.append('nav mangler nav-logo klasse')

        # Sjekk footer
        if '<footer' not in content:
            issues.append('MANGLER <footer>')
        elif '#0f172a' not in content.split('<footer')[1].split('</footer>')[0] if '<footer' in content else '':
            pass  # footer kan ha feil farge

        if issues:
            changes = fix_file(filepath)
            if changes:
                print(f"  ✅ FIKSET {filename}: {', '.join(changes)}")
                fixed += 1
            else:
                print(f"  ⚠️  PROBLEM {filename}: {', '.join(issues)} (manuell sjekk)")
                skipped.append(filename)
        else:
            ok += 1

    print()
    print(f"📊 Resultat:")
    print(f"   ✅ OK uten endringer: {ok}")
    print(f"   🔧 Fikset: {fixed}")
    if skipped:
        print(f"   ⚠️  Trenger manuell sjekk: {len(skipped)}")
        for s in skipped:
            print(f"      - {s}")
    print()
    print("✨ Ferdig!")


if __name__ == '__main__':
    main()
