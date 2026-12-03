#!/bin/bash
# fix-nav.sh — Setter riktig nav og footer på ALLE HTML-filer i artikler/
# Kjør: bash fix-nav.sh
# Tryggt å kjøre flere ganger (idempotent)

NAV_HTML='<nav>\n  <div class="nav-inner">\n    <a href="/" class="nav-logo">💰 Inflasjonskalkulator.no</a>\n    <ul class="nav-links">\n      <li><a href="/">Hjem</a></li>\n      <li><a href="/kalkulatorer.html">Kalkulatorer</a></li>\n      <li><a href="/artikler/">Artikler</a></li>\n    </ul>\n  </div>\n</nav>'

NAV_CSS='nav{background:#0f172a;padding:0 1.5rem}\n.nav-inner{max-width:1100px;margin:0 auto;display:flex;align-items:center;justify-content:space-between;height:54px}\n.nav-logo{font-family:'"'"'Syne'"'"',sans-serif;font-weight:800;font-size:1.05rem;color:#fff;text-decoration:none}\n.nav-links{display:flex;gap:1.5rem;list-style:none}\n.nav-links a{color:rgba(255,255,255,0.75);text-decoration:none;font-size:0.88rem;font-weight:500}\n.nav-links a:hover{color:#fff}\n@media(max-width:600px){.nav-links{display:none}}'

FOOTER_HTML='<footer>\n  <p>© 2026 inflasjonskalkulator.no · <a href="/personvern.html">Personvern</a></p>\n</footer>'

FOOTER_CSS='footer{background:#0f172a;color:rgba(255,255,255,0.5);text-align:center;padding:2rem 1rem;font-size:0.82rem;margin-top:3rem}\nfooter a{color:rgba(255,255,255,0.6);text-decoration:none}\nfooter a:hover{color:#fff}'

echo "🔍 Sjekker nav/footer i artikler/..."
COUNT=0

for f in artikler/*.html; do
  CHANGED=0
  # Sjekk om nav-logo finnes
  if ! grep -q 'nav-logo' "$f"; then
    echo "  ⚠️  Mangler nav: $f"
    CHANGED=1
  fi
  # Sjekk om footer finnes
  if ! grep -q '<footer' "$f"; then
    echo "  ⚠️  Mangler footer: $f"
    CHANGED=1
  fi
  if [ $CHANGED -eq 1 ]; then
    COUNT=$((COUNT+1))
  fi
done

echo ""
echo "✅ Scan ferdig. $COUNT filer mangler nav/footer."
echo "   (Dette scriptet scanner bare – for auto-fix, kjør fix-nav-auto.py)"
