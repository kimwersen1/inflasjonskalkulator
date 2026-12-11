"""
Henter siste KPI-tall fra SSBs API og:
1. Oppdaterer index.html automatisk
2. Genererer en ny månedlig KPI-rapport HTML-side
3. Oppdaterer sitemap.xml

Kjøres via GitHub Actions den 10. hver måned.
"""

import requests
import re
import os
from datetime import datetime, timedelta
from kanonisk_nav import kanoniser
import html as _html
import json as _json

try:
    import og_bilder  # lager PNG-delingsbilder (se og_bilder.py)
except Exception as _feil:  # bildene skal aldri stoppe selve KPI-oppdateringen
    og_bilder = None
    print("OG-bildegenerator er ikke tilgjengelig:", _feil)

SSB_API_URL = "https://data.ssb.no/api/v0/no/table/14700"

# Konsumgruppe-koder i SSBs nye tabell 14700 (VareTjenesteGrp)
# Bekreftet fra metadata 10. april 2026
GRUPPER = {
    "00":    "kpi_total",     # I alt
    "01":    "matvarer",      # Matvarer og alkoholfrie drikkevarer
    "04.5.1":"elektrisitet",  # Elektrisitet inkl. nettleie
    "04.1":  "husleie",       # Betalt husleie
    "07.2.2":"drivstoff",     # Drivstoff og smøremidler
    "08.3":  "teletjenester", # Teletjenester (informasjons- og kommunikasjonstjenester)
}
AKTIVE_KODER = {}  # Fylles ut dynamisk ved API-kall

MND_LANG = {1:"januar",2:"februar",3:"mars",4:"april",5:"mai",6:"juni",7:"juli",8:"august",9:"september",10:"oktober",11:"november",12:"desember"}
MND_KORT = {1:"jan.",2:"feb.",3:"mars",4:"apr.",5:"mai",6:"juni",7:"juli",8:"aug.",9:"sep.",10:"okt.",11:"nov.",12:"des."}
MND_SLUG = {1:"januar",2:"februar",3:"mars",4:"april",5:"mai",6:"juni",7:"juli",8:"august",9:"september",10:"oktober",11:"november",12:"desember"}


def hent_metadata():
    """Henter metadata fra SSB for å finne gyldige koder dynamisk."""
    try:
        response = requests.get(SSB_API_URL, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        koder = {}
        for var in data.get("variables", []):
            koder[var["code"]] = {
                "values": var["values"],
                "valueTexts": var["valueTexts"]
            }
        print(f"Metadata hentet. Variabler: {list(koder.keys())}")
        return koder
    except Exception as e:
        print(f"Feil ved henting av metadata: {e}")
        return None


def finn_konsumgruppe_koder(metadata):
    """Finner riktige konsumgruppe-koder basert på metadata."""
    if not metadata:
        return None, None
    
    # Finn variabelnavn for konsumgruppe
    konsumgrp_var = None
    for key in metadata:
        if "vare" in key.lower() or "konsum" in key.lower() or "grp" in key.lower() or "coicop" in key.lower():
            konsumgrp_var = key
            break
    
    if not konsumgrp_var:
        # Prøv første ikke-tid variabel
        for key in metadata:
            if "tid" not in key.lower() and "content" not in key.lower():
                konsumgrp_var = key
                break
    
    if not konsumgrp_var:
        print("Fant ikke konsumgruppe-variabel!")
        return None, None

    values = metadata[konsumgrp_var]["values"]
    texts = metadata[konsumgrp_var]["valueTexts"]
    
    print(f"Konsumgruppe-variabel: {konsumgrp_var}")
    print(f"Tilgjengelige koder (første 15): {values[:15]}")
    
    # Finn koder for kategoriene vi trenger
    soek = {
        "kpi_total": ["total", "tot", "alle", "00", "kpi i alt", "konsumprisindeks i alt"],
        "matvarer": ["matvare", "mat og", "food", "cp01", "01"],
        "elektrisitet": ["elektrisitet", "electricity", "strøm", "cp045", "045"],
        "husleie": ["husleie", "rent", "cp041", "041"],
        "drivstoff": ["drivstoff", "fuel", "bensin", "cp072", "072"],
        "teletjenester": ["teletjeneste", "telecom", "telefon", "cp081", "081", "083"],
    }
    
    funnet = {}
    for kategori, nokkelord in soek.items():
        for i, (val, tekst) in enumerate(zip(values, texts)):
            tekst_lower = tekst.lower()
            val_lower = val.lower()
            for nok in nokkelord:
                if nok in tekst_lower or nok in val_lower:
                    funnet[kategori] = val
                    print(f"  {kategori}: {val} ({tekst})")
                    break
            if kategori in funnet:
                break
    
    # Eksakte koder (GRUPPER) går foran fritekstsøket over, som kan treffe feil
    # gruppe (f.eks. "04 Bolig, elektrisitet og brensel" i stedet for elektrisitet).
    for kode, navn in GRUPPER.items():
        if kode in values:
            funnet[navn] = kode

    # Finn ContentsCode
    contents_var = None
    contents_code = None
    for key in metadata:
        if "content" in key.lower():
            contents_var = key
            if metadata[key]["values"]:
                contents_code = metadata[key]["values"][0]
            break
    
    print(f"ContentsCode variabel: {contents_var}, kode: {contents_code}")
    
    return funnet, konsumgrp_var, contents_var, contents_code


def hent_siste_kpi():
    i_dag = datetime.now()
    forrige_mnd = (i_dag.replace(day=1) - timedelta(days=1))
    samme_mnd_i_fjor = forrige_mnd.replace(year=forrige_mnd.year - 1)
    mnd_kode = forrige_mnd.strftime("%YM%m")
    fjor_kode = samme_mnd_i_fjor.strftime("%YM%m")
    print(f"Henter KPI for {mnd_kode} og {fjor_kode}...")

    # Hent metadata for å finne riktige koder
    metadata = hent_metadata()
    resultat = finn_konsumgruppe_koder(metadata)
    
    if resultat and len(resultat) == 4:
        koder, konsumgrp_var, contents_var, contents_code = resultat
    else:
        print("Bruker standard koder som fallback...")
        koder = GRUPPER
        konsumgrp_var = "VareTjenesteGrp"
        contents_var = "ContentsCode"
        contents_code = "KpiIndMnd"

    if not koder:
        print("Ingen gyldige koder funnet. Avbryter.")
        return None, None, None, None

    query = {
        "query": [
            {"code": konsumgrp_var, "selection": {"filter": "item", "values": list(koder.values())}},
            {"code": contents_var, "selection": {"filter": "item", "values": [contents_code]}},
            {"code": "Tid", "selection": {"filter": "item", "values": [mnd_kode, fjor_kode]}}
        ],
        "response": {"format": "json-stat2"}
    }
    try:
        response = requests.post(SSB_API_URL, json=query, timeout=30)
        response.raise_for_status()
        print("SSB API svar mottatt!")
        # Lagre kategorinavnene for bruk i beregning
        global AKTIVE_KODER
        AKTIVE_KODER = {v: k for k, v in koder.items()}
        return response.json(), mnd_kode, fjor_kode, forrige_mnd
    except Exception as e:
        print(f"Feil ved API-kall: {e}")
        if hasattr(e, 'response') and e.response:
            print(f"Response: {e.response.text[:500]}")
        return None, None, None, None


def beregn_endringer(data, mnd_kode, fjor_kode):
    if not data:
        return None
    verdier = data.get("value", [])
    dims = data.get("dimension", {})
    # Finn riktig dimensjonsnavn dynamisk
    grp_dim = None
    for key in dims:
        if "tid" not in key.lower() and "content" not in key.lower():
            grp_dim = key
            break
    if not grp_dim:
        print("Fant ikke gruppdimensjon i data!")
        return None
    konsumgrp_ids = list(dims[grp_dim]["category"]["index"].keys())
    tid_ids = list(dims["Tid"]["category"]["index"].keys())
    n_tid = len(tid_ids)
    try:
        idx_ny = tid_ids.index(mnd_kode)
        idx_gammel = tid_ids.index(fjor_kode)
    except ValueError:
        print("Fant ikke begge månedene i data")
        return None
    endringer = {}
    for i, grp_kode in enumerate(konsumgrp_ids):
        navn = AKTIVE_KODER.get(grp_kode) or GRUPPER.get(grp_kode)
        if not navn:
            continue
        ny_v = verdier[i * n_tid + idx_ny]
        gl_v = verdier[i * n_tid + idx_gammel]
        if ny_v and gl_v:
            e = ((ny_v - gl_v) / gl_v) * 100
            endringer[navn] = round(e, 1)
            print(f"  {navn}: {e:.1f}%")
    return endringer


def fp(v):
    """+3,6 % / -1,2 % (norsk desimalkomma)."""
    return (f"+{v:.1f} %" if v >= 0 else f"{v:.1f} %").replace(".", ",")


def kf(v):
    """3,6 (norsk desimalkomma, uten fortegn)."""
    return f"{v:.1f}".replace(".", ",")

def farge(v):
    return "pos" if v >= 0 else "neg"

def pil(v):
    return "up" if v >= 0 else "down"


def oppdater_kpi_bar(html, e, mnd_label):
    kpi = e.get("kpi_total", 0)
    mat = e.get("matvarer", 0)
    strom = e.get("elektrisitet", 0)
    ny_bar = f'''  <div class="kpi-bar">
    <div class="kpi-bar-item">KPI {mnd_label}: <strong>{fp(kpi)}</strong> <span class="arrow {"up" if kpi >= 0 else "down"}">{chr(8593) if kpi >= 0 else chr(8595)}</span></div>
    <div class="kpi-bar-item">Matvarer: <strong>{fp(mat)}</strong> <span class="arrow {"up" if mat >= 0 else "down"}">{chr(8593) if mat >= 0 else chr(8595)}</span></div>
    <div class="kpi-bar-item">Str&#248;m: <strong>{fp(strom)}</strong> <span class="arrow {"up" if strom >= 0 else "down"}">{chr(8593) if strom >= 0 else chr(8595)}</span></div>
    <div class="kpi-bar-item hide-mobile">Kilde: <strong>SSB</strong></div>
  </div>'''
    return re.sub(r'<div class="kpi-bar">.*?</div>\s*</div>', ny_bar, html, flags=re.DOTALL, count=1)


def oppdater_kategori_kort(html, e, mnd_label):
    mapping = {
        "kpi_total": "KPI totalt(?: \\(alle varer\\))?",
        "matvarer": "Matvarer og (?:alkoholfrie )?drikkevarer",
        "elektrisitet": "Elektrisitet(?: inkl\\. nettleie)?",
        "husleie": "Husleie",
        "drivstoff": "Drivstoff(?: og sm\\xf8remidler)?",
        "teletjenester": "Teletjenester",
    }
    for key, pattern in mapping.items():
        if key not in e:
            continue
        v = e[key]
        klasse = "pos" if v >= 0 else "neg"
        ny_pct = f'<div class="cat-pct {klasse}">{fp(v)}</div>'
        p = rf'(<div class="cat-name">{pattern}</div>\s*<div class="cat-src">)[^<]*(</div>\s*</div>\s*<div class="cat-pct (?:pos|neg)">)[^<]*(</div>)'
        def erstatt(m, lbl=mnd_label, pct=ny_pct):
            return m.group(1) + f'SSB KPI, {lbl}' + '</div>\n          </div>\n          ' + pct
        html = re.sub(p, erstatt, html, flags=re.DOTALL)
    return html


def oppdater_highlight_box(html, e, forrige_mnd):
    kpi = e.get("kpi_total", 0)
    mat = e.get("matvarer", 0)
    mnd_str = MND_LANG[forrige_mnd.month]
    aar = forrige_mnd.year
    tekst = f'I {mnd_str} {aar} var den norske inflasjonen p\xe5 <strong>{f"{kpi:.1f}".replace(".", ",")} %</strong> sammenlignet med {mnd_str} {aar-1}. Matvarer steg med hele {f"{mat:.1f}".replace(".", ",")} % i samme periode.'
    return re.sub(
        r'(<div class="highlight-box">\s*)(.*?)(\s*</div>)',
        lambda m: m.group(1) + tekst + m.group(3),
        html, flags=re.DOTALL, count=1
    )


def generer_kpi_rapport(e, forrige_mnd, pub_dato):
    mnd_str = MND_LANG[forrige_mnd.month]
    mnd_kort = MND_KORT[forrige_mnd.month]
    slug = MND_SLUG[forrige_mnd.month]
    aar = forrige_mnd.year
    aar_fjor = aar - 1

    kpi = e.get("kpi_total", 0)
    mat = e.get("matvarer", 0)
    strom = e.get("elektrisitet", 0)
    husleie = e.get("husleie", 0)
    drivstoff = e.get("drivstoff", 0)
    tele = e.get("teletjenester", 0)
    pris_10k = int(10000 * (1 + kpi/100))

    def fg(v): return "neg" if v < 0 else ""

    # Delingsbilde (PNG) for denne måneden – lages i generer_og_bilder() i samme kjøring
    bilde_url = f"https://inflasjonskalkulator.no/kpi-rapport/og-{slug}-{aar}.png"
    if og_bilder:
        bilde_alt = og_bilder.kpi_alt(mnd_str, aar, kpi, mat, strom)
    else:
        bilde_alt = f"KPI {mnd_str} {aar}: norsk inflasjon {fp(kpi)}. Tall fra SSB. Bilde fra inflasjonskalkulator.no"
    bilde_alt_attr = _html.escape(bilde_alt, quote=True)
    bilde_ld = _json.dumps({"@type": "ImageObject", "url": bilde_url, "width": 1200, "height": 630, "caption": bilde_alt},
                           ensure_ascii=False, separators=(",", ":"))

    html = f"""<!DOCTYPE html>
<html lang="no">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>KPI {mnd_str} {aar} – Norsk inflasjon {mnd_str} {aar} | inflasjonskalkulator.no</title>
<meta name="description" content="Norsk inflasjon i {mnd_str} {aar}: KPI {fp(kpi)} fra {mnd_str} {aar_fjor} til {mnd_str} {aar}. Se alle tall og hva det betyr for din økonomi.">
<link rel="canonical" href="https://inflasjonskalkulator.no/kpi-rapport/{slug}-{aar}">
<link rel="icon" type="image/x-icon" href="/favicon.ico">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Syne:wght@700;800&family=DM+Sans:wght@300;400;500&display=swap" rel="stylesheet">
<meta property="og:type" content="article">
<meta property="og:title" content="KPI {mnd_str} {aar} – Norsk inflasjon {fp(kpi)}">
<meta property="og:description" content="Norsk inflasjon i {mnd_str} {aar}: KPI {fp(kpi)}. Se alle tall fra SSB.">
<meta property="og:url" content="https://inflasjonskalkulator.no/kpi-rapport/{slug}-{aar}">
<meta property="og:image" content="{bilde_url}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:type" content="image/png">
<meta property="og:image:alt" content="{bilde_alt_attr}">
<meta property="og:locale" content="nb_NO">
<meta property="og:site_name" content="inflasjonskalkulator.no">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="KPI {mnd_str} {aar} – Norsk inflasjon {fp(kpi)}">
<meta name="twitter:description" content="Norsk inflasjon i {mnd_str} {aar}: KPI {fp(kpi)}. Se alle tall fra SSB.">
<meta name="twitter:image" content="{bilde_url}">
<meta name="twitter:image:alt" content="{bilde_alt_attr}">
<script type="application/ld+json">
{{"@context":"https://schema.org","@type":"NewsArticle","image":{bilde_ld},"headline":"KPI {mnd_str} {aar} – Norsk inflasjon","datePublished":"{pub_dato}","dateModified":"{pub_dato}","publisher":{{"@type":"Organization","name":"inflasjonskalkulator.no","url":"https://inflasjonskalkulator.no"}}}}
</script>
<style>
*,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
:root{{--green:#1a7a4a;--green-light:#e8f5ee;--green-dark:#114d2e;--red:#c0392b;--text:#1a1a1a;--text-muted:#5a6472;--bg:#f7f8f5;--white:#ffffff;--border:#dde3d8;--fh:'Syne',sans-serif;--fb:'DM Sans',sans-serif;--r:12px;--rs:8px}}
body{{font-family:var(--fb);background:var(--bg);color:var(--text);font-size:17px;line-height:1.7}}
nav{{background:var(--green-dark);padding:0 1.5rem;display:flex;align-items:center;justify-content:space-between;height:60px;position:sticky;top:0;z-index:200}}
.nav-logo{{font-family:var(--fh);font-weight:800;font-size:1.2rem;color:#fff;text-decoration:none;letter-spacing:-0.02em;flex-shrink:0}}
.nav-logo span{{color:#6ee09e}}
.nav-links{{display:flex;gap:1.25rem;list-style:none;align-items:center;margin:0;padding:0}}
.nav-links a{{color:rgba(255,255,255,0.75);text-decoration:none;font-size:0.85rem;white-space:nowrap}}
.nav-links a:hover{{color:#fff}}
.nav-burger{{display:none;flex-direction:column;gap:5px;background:none;border:none;cursor:pointer;padding:8px;flex-shrink:0}}
.nav-burger span{{display:block;width:22px;height:2px;background:#fff;border-radius:2px}}
.nav-mobile{{display:none;position:fixed;top:60px;left:0;right:0;background:var(--green-dark);z-index:199;padding:0.5rem 0;border-top:1px solid rgba(255,255,255,0.1);box-shadow:0 8px 24px rgba(0,0,0,0.3)}}
.nav-mobile.open{{display:block}}
.nav-mobile a{{display:block;color:rgba(255,255,255,0.85);text-decoration:none;padding:0.75rem 1.5rem;font-size:1rem;border-bottom:1px solid rgba(255,255,255,0.06)}}
@media(max-width:900px){{.nav-links{{display:none!important}}.nav-burger{{display:flex}}}}
.hero{{background:var(--green-dark);padding:3rem 1.5rem 3.5rem}}
.wrap{{max-width:760px;margin:0 auto;padding:0 1.5rem}}
.bc{{font-size:0.82rem;color:rgba(255,255,255,0.5);margin-bottom:1rem}}
.bc a{{color:rgba(255,255,255,0.6);text-decoration:none}}
.bc span{{margin:0 6px}}
.tag{{display:inline-block;background:rgba(110,224,158,0.15);border:1px solid rgba(110,224,158,0.3);color:#6ee09e;font-size:0.78rem;font-weight:500;letter-spacing:0.08em;text-transform:uppercase;padding:4px 14px;border-radius:99px;margin-bottom:1rem}}
h1{{font-family:var(--fh);font-weight:800;font-size:clamp(1.6rem,4vw,2.6rem);color:#fff;letter-spacing:-0.03em;line-height:1.15;margin-bottom:0.75rem;word-break:break-word}}
.meta{{color:rgba(255,255,255,0.5);font-size:0.85rem}}
.sg{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:1rem;margin:2rem 0}}
.sc{{background:var(--white);border:1px solid var(--border);border-radius:var(--r);padding:1.25rem;text-align:center}}
.sv{{font-family:var(--fh);font-weight:800;font-size:1.9rem;color:var(--green-dark);letter-spacing:-0.02em;display:block;line-height:1.2}}
.sl{{font-size:0.78rem;color:var(--text-muted);margin-top:6px}}
.ab{{padding:2rem 0 3rem}}
.ab h2{{font-family:var(--fh);font-weight:700;font-size:1.35rem;color:var(--green-dark);margin:2rem 0 0.75rem}}
.ab p{{margin-bottom:1.1rem;font-size:0.97rem}}
.hb{{background:var(--green-light);border-left:4px solid var(--green-dark);border-radius:0 var(--rs) var(--rs) 0;padding:1rem 1.25rem;margin:1.5rem 0;font-size:0.95rem}}
.kg{{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:0.75rem;margin:1.25rem 0}}
.kc{{background:var(--white);border:1px solid var(--border);border-radius:var(--r);padding:0.9rem 1rem;display:flex;align-items:center;gap:0.75rem}}
.ki{{font-size:1.35rem;flex-shrink:0}}
.kinfo{{flex:1;min-width:0}}
.kn{{font-weight:500;font-size:0.85rem;color:var(--text)}}
.ks{{font-size:0.68rem;color:var(--text-muted)}}
.kp{{font-family:var(--fh);font-weight:800;font-size:1.2rem;letter-spacing:-0.02em;flex-shrink:0;white-space:nowrap;color:var(--green-dark)}}
.kp.neg{{color:var(--red)}}
.cta{{background:var(--green-dark);border-radius:var(--r);padding:1.75rem 2rem;margin:2rem 0;display:flex;align-items:center;justify-content:space-between;gap:1.5rem;flex-wrap:wrap}}
.cta p{{color:rgba(255,255,255,0.8);font-size:0.95rem;margin:0}}
.cta strong{{color:#fff;display:block;font-family:var(--fh);font-size:1.1rem;margin-bottom:4px}}
.cta-btn{{background:#6ee09e;color:var(--green-dark);text-decoration:none;font-family:var(--fh);font-weight:800;font-size:0.95rem;padding:10px 20px;border-radius:var(--rs);white-space:nowrap;flex-shrink:0}}
.relatert{{background:var(--white);border:1px solid var(--border);border-radius:var(--r);padding:1.5rem 2rem;margin:2rem 0}}
.relatert h2{{font-family:var(--fh);font-weight:700;font-size:1.1rem;color:var(--green-dark);margin-bottom:1rem}}
.rl{{display:flex;flex-wrap:wrap;gap:0.75rem}}
.rl a{{background:var(--green-light);color:var(--green-dark);text-decoration:none;font-weight:500;font-size:0.88rem;padding:8px 16px;border-radius:99px;border:1px solid #b2dfc6;white-space:nowrap}}
.back{{display:inline-flex;align-items:center;gap:8px;color:var(--green-dark);text-decoration:none;font-weight:500;font-size:0.95rem;margin-top:1rem}}
footer{{background:var(--green-dark);color:rgba(255,255,255,0.6);padding:2rem 1.5rem;text-align:center;font-size:0.88rem;margin-top:2rem}}
footer a{{color:rgba(255,255,255,0.8);text-decoration:none}}
.fl{{display:flex;justify-content:center;gap:2rem;margin-bottom:0.75rem;flex-wrap:wrap}}
</style>
</head>
<body>
<nav>
  <a class="nav-logo" href="/">inflasjonskalkulator<span>.no</span></a>
  <ul class="nav-links">
    <li><a href="/">Inflasjonskalkulator</a></li>
    <li><a href="/husleiekalkulator">Husleie</a></li>
    <li><a href="/lønnskalkulator">Lønn</a></li>
    <li><a href="/feriepengekalkulator">Feriepenger</a></li>
    <li><a href="/mva-kalkulator">MVA</a></li>
    <li><a href="/kpi-rapport">KPI-rapport</a></li>
    <li><a href="/ressurser">Ressurser</a></li>
  </ul>
  <button class="nav-burger" onclick="toggleMenu()" aria-label="Meny">
    <span></span><span></span><span></span>
  </button>
</nav>
<div class="nav-mobile" id="nav-mobile">
  <a href="/">📊 Inflasjonskalkulator</a>
  <a href="/husleiekalkulator">🏠 Husleiekalkulator</a>
  <a href="/lønnskalkulator">💼 Lønnskalkulator</a>
  <a href="/feriepengekalkulator">🏖️ Feriepengekalkulator</a>
  <a href="/renters-rente-kalkulator">📈 Renters rente</a>
  <a href="/mva-kalkulator">🧾 MVA-kalkulator</a>
  <a href="/pensjonskalkulator">🏦 Pensjonskalkulator</a>
  <a href="/kpi-rapport">📋 KPI-rapporter</a>
  <a href="/ressurser">🔗 Ressurser</a>
</div>
<div class="hero">
  <div class="wrap">
    <div class="bc"><a href="/">Hjem</a><span>›</span><a href="/kpi-rapport">KPI-rapporter</a><span>›</span>{mnd_str.capitalize()} {aar}</div>
    <div class="tag">Månedlig KPI-rapport</div>
    <h1>KPI {mnd_str} {aar} – Norsk inflasjon</h1>
    <div class="meta">Publisert {pub_dato} &nbsp;·&nbsp; Kilde: SSB</div>
  </div>
</div>
<div class="wrap">
  <div class="sg">
    <div class="sc"><span class="sv">{fp(kpi)}</span><div class="sl">KPI totalt (12 mnd.)</div></div>
    <div class="sc"><span class="sv">{fp(mat)}</span><div class="sl">Matvarer</div></div>
    <div class="sc"><span class="sv">{fp(strom)}</span><div class="sl">Strøm</div></div>
    <div class="sc"><span class="sv">{fp(husleie)}</span><div class="sl">Husleie</div></div>
  </div>
  <div class="ab">
    <p>Konsumprisindeksen (KPI) steg <strong>{kf(kpi)} prosent</strong> fra {mnd_str} {aar_fjor} til {mnd_str} {aar}, viser tall fra SSB. Matvarer steg {kf(mat)} %, mens strømprisene endret seg med {kf(strom)} %.</p>
    <div class="hb"><strong>Kort oppsummert:</strong> Norsk inflasjon var {fp(kpi)} i {mnd_str} {aar}. Det som kostet 10 000 kr i {mnd_str} {aar_fjor} koster {pris_10k} kr i {mnd_str} {aar}.</div>
    <h2>Inflasjon per kategori – {mnd_str} {aar}</h2>
    <div class="kg">
      <div class="kc"><div class="ki">🛒</div><div class="kinfo"><div class="kn">Matvarer</div><div class="ks">SSB KPI, {mnd_kort} {aar}</div></div><div class="kp {fg(mat)}">{fp(mat)}</div></div>
      <div class="kc"><div class="ki">⚡</div><div class="kinfo"><div class="kn">Elektrisitet</div><div class="ks">SSB KPI, {mnd_kort} {aar}</div></div><div class="kp {fg(strom)}">{fp(strom)}</div></div>
      <div class="kc"><div class="ki">🏠</div><div class="kinfo"><div class="kn">Husleie</div><div class="ks">SSB KPI, {mnd_kort} {aar}</div></div><div class="kp {fg(husleie)}">{fp(husleie)}</div></div>
      <div class="kc"><div class="ki">⛽</div><div class="kinfo"><div class="kn">Drivstoff</div><div class="ks">SSB KPI, {mnd_kort} {aar}</div></div><div class="kp {fg(drivstoff)}">{fp(drivstoff)}</div></div>
      <div class="kc"><div class="ki">📱</div><div class="kinfo"><div class="kn">Teletjenester</div><div class="ks">SSB KPI, {mnd_kort} {aar}</div></div><div class="kp {fg(tele)}">{fp(tele)}</div></div>
      <div class="kc"><div class="ki">📊</div><div class="kinfo"><div class="kn">KPI totalt</div><div class="ks">SSB KPI, {mnd_kort} {aar}</div></div><div class="kp {fg(kpi)}">{fp(kpi)}</div></div>
    </div>
    <h2>Hva betyr dette for deg?</h2>
    <p>En inflasjon på {kf(kpi)} % betyr at det som kostet 10 000 kr i {mnd_str} {aar_fjor} koster {pris_10k} kr i {mnd_str} {aar}. Bruk vår <a href="/" style="color:var(--green-dark);">inflasjonskalkulator</a> for å beregne hva dine konkrete beløp er verdt etter prisvekst.</p>
    <div class="cta">
      <div><strong>Beregn din kjøpekraft</strong><p>Se hva pengene dine er verdt etter {kf(kpi)} % prisvekst.</p></div>
      <a href="/" class="cta-btn">Åpne inflasjonskalkulator →</a>
    </div>
    <div class="relatert">
      <h2>Relaterte verktøy og artikler</h2>
      <div class="rl">
        <a href="/kpi-rapport">📋 Alle KPI-rapporter</a>
        <a href="/">📊 Inflasjonskalkulator</a>
        <a href="/husleiekalkulator">🏠 Husleiekalkulator</a>
        <a href="/lønnskalkulator">💼 Lønnskalkulator</a>
        <a href="/pensjonskalkulator">🏦 Pensjonskalkulator</a>
      </div>
    </div>
    <a href="/kpi-rapport" class="back">← Tilbake til alle KPI-rapporter</a>
  </div>
</div>
<footer>
  <div class="wrap">
    <div class="fl">
      <a href="/">Hjem</a>
      <a href="/kpi-rapport">KPI-rapporter</a>
      <a href="/husleiekalkulator">Husleiekalkulator</a>
      <a href="/lønnskalkulator">Lønnskalkulator</a>
      <a href="/ressurser">Ressurser</a>
    </div>
    <p>Tall basert på <a href="https://www.ssb.no" target="_blank" rel="noopener">SSBs Konsumprisindeks</a>. Informasjonen er kun veiledende.</p>
    <p style="margin-top:0.5rem;">&copy; {aar} inflasjonskalkulator.no</p>
  </div>
</footer>
<script>
function toggleMenu(){{const m=document.getElementById('nav-mobile');if(m)m.classList.toggle('open')}}
document.addEventListener('click',function(e){{const m=document.getElementById('nav-mobile');if(m&&m.classList.contains('open')&&!e.target.closest('nav')&&!e.target.closest('.nav-mobile'))m.classList.remove('open')}});
</script>
</body>
</html>"""
    html = kanoniser(html, aar)
    return html, slug, aar


def oppdater_sitemap(slug, aar, pub_dato):
    ny_url = f"""  <url>
    <loc>https://inflasjonskalkulator.no/kpi-rapport/{slug}-{aar}</loc>
    <lastmod>{pub_dato}</lastmod>
    <changefreq>never</changefreq>
    <priority>0.8</priority>
  </url>"""
    with open("sitemap.xml", "r", encoding="utf-8") as f:
        sitemap = f.read()
    if f"kpi-rapport/{slug}-{aar}" not in sitemap:
        sitemap = sitemap.replace("</urlset>", ny_url + "\n</urlset>")
        with open("sitemap.xml", "w", encoding="utf-8") as f:
            f.write(sitemap)
        print(f"Sitemap oppdatert: kpi-rapport/{slug}-{aar}")
    else:
        print("Allerede i sitemap.")



# ── HENT JANUAR KPI FOR HUSLEIEREGULERING ────────────────────────────────────

def hent_januar_kpi():
    aar = datetime.now().year
    jan_i_aar = f"{aar}M01"
    jan_i_fjor = f"{aar-1}M01"
    query = {
        "query": [
            {"code": "Konsumgrp", "selection": {"filter": "item", "values": ["00"]}},
            {"code": "ContentsCode", "selection": {"filter": "item", "values": ["KpiIndMnd"]}},
            {"code": "Tid", "selection": {"filter": "item", "values": [jan_i_aar, jan_i_fjor]}}
        ],
        "response": {"format": "json-stat2"}
    }
    try:
        r = requests.post(SSB_API_URL, json=query, timeout=30)
        r.raise_for_status()
        data = r.json()
        verdier = data["value"]
        tid_ids = list(data["dimension"]["Tid"]["category"]["index"].keys())
        idx_aar = tid_ids.index(jan_i_aar)
        idx_fjor = tid_ids.index(jan_i_fjor)
        ny = verdier[idx_aar]
        gammel = verdier[idx_fjor]
        if ny and gammel:
            vekst = round(((ny - gammel) / gammel) * 100, 1)
            print(f"Januar KPI-vekst {aar}: {vekst}%")
            return vekst, aar
    except Exception as e:
        print(f"Feil ved henting av januar KPI: {e}")
    return None, None


def hent_aarlig_kpi_snitt():
    aar = datetime.now().year
    forrige_aar = aar - 1
    maaneder = [f"{forrige_aar}M{str(m).zfill(2)}" for m in range(1, 13)]
    query = {
        "query": [
            {"code": "Konsumgrp", "selection": {"filter": "item", "values": ["00"]}},
            {"code": "ContentsCode", "selection": {"filter": "item", "values": ["KpiIndMnd"]}},
            {"code": "Tid", "selection": {"filter": "item", "values": maaneder}}
        ],
        "response": {"format": "json-stat2"}
    }
    try:
        r = requests.post(SSB_API_URL, json=query, timeout=30)
        r.raise_for_status()
        data = r.json()
        verdier = [v for v in data["value"] if v is not None]
        if len(verdier) == 12:
            snitt = round(sum(verdier) / 12, 1)
            print(f"Aarlig KPI-snitt {forrige_aar}: {snitt}")
            return snitt, forrige_aar
    except Exception as e:
        print(f"Feil ved henting av arsgjennomsnitt: {e}")
    return None, None


# ── OPPDATER HUSLEIEKALKULATOR ────────────────────────────────────────────────

def oppdater_husleiekalkulator(jan_vekst, aar):
    fil = "husleiekalkulator.html"
    if not os.path.exists(fil):
        print(f"{fil} ikke funnet, hopper over.")
        return
    with open(fil, "r", encoding="utf-8") as f:
        html = f.read()

    # Oppdater tittel og meta
    html = re.sub(r"Husleiekalkulator \d{4}", f"Husleiekalkulator {aar}", html)
    html = re.sub(r"Gyldig for \d{4}", f"Gyldig for {aar}", html)

    # Oppdater highlight-boks
    html = re.sub(
        r"Husleieøkning i \d{4} kan maksimalt være <strong>[^<]+</strong>[^.]+\.",
        f"Husleieøkning i {aar} kan maksimalt v\u00e6re <strong>{jan_vekst} %</strong>, basert p\u00e5 KPI-veksten fra januar {aar-1} til januar {aar} (SSB).",
        html
    )

    # Legg til nytt år i kpiVekst hvis ikke finnes
    if f"{aar}:" not in html:
        html = html.replace(
            "const kpiVekst = {",
            f"const kpiVekst = {{ {aar}: {jan_vekst},"
        ).replace("= {{ ", "= { ")

    # Legg til nytt år i dropdown hvis ikke finnes
    ny_option = f'<option value="{aar}">{aar} (KPI jan. {aar-1}\u2013jan. {aar}: +{jan_vekst} %)</option>'
    if f'value="{aar}"' not in html:
        html = html.replace(
            '<select id="reg-ar">',
            f'<select id="reg-ar">\n          {ny_option}'
        )

    # Legg til i historikk-listen
    ny_linje = f"<li><strong>{aar}:</strong> KPI jan. {aar-1}\u2013jan. {aar} = +{jan_vekst} %</li>"
    if f"<strong>{aar}:</strong>" not in html:
        forrige = f"<li><strong>{aar-1}:</strong>"
        if forrige in html:
            html = html.replace(forrige, ny_linje + "\n        " + forrige)

    with open(fil, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"husleiekalkulator.html oppdatert for {aar}!")


# ── OPPDATER LØNNSKALKULATOR ──────────────────────────────────────────────────

def oppdater_lonnskalkulator(kpi_snitt, forrige_aar):
    fil = "l\u00f8nnskalkulator.html"
    if not os.path.exists(fil):
        print(f"{fil} ikke funnet, hopper over.")
        return
    with open(fil, "r", encoding="utf-8") as f:
        html = f.read()

    # Legg til nytt ar i kpiData hvis ikke finnes
    if f"{forrige_aar}:" not in html:
        # Finn siste verdi og legg til
        match = re.search(r"(\d{4}):([\d.]+)\s*\}", html)
        if match:
            siste_aar = match.group(1)
            html = html.replace(
                f"{siste_aar}:{match.group(2)}",
                f"{siste_aar}:{match.group(2)},{forrige_aar}:{kpi_snitt}"
            )

    # Oppdater default arsvalgene
    aar = forrige_aar + 1
    html = re.sub(r"fraEl\.value = \d+", f"fraEl.value = {forrige_aar}", html)
    html = re.sub(r"tilEl\.value = \d+", f"tilEl.value = {aar}", html)

    with open(fil, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"lonnskalkulator.html oppdatert med {forrige_aar} (snitt {kpi_snitt})!")



# ── OPPDATER ARTIKLER ─────────────────────────────────────────────────────────

def oppdater_artikler(endringer, forrige_mnd):
    """Oppdaterer KPI-tall og datoer i alle artikler."""
    kpi = endringer.get("kpi_total", 0)
    mat = endringer.get("matvarer", 0)
    kpijae = endringer.get("kpi_total", 0) - 0.1  # approksimasjon

    mnd_str = MND_LANG[forrige_mnd.month]
    aar = forrige_mnd.year
    aar_fjor = aar - 1
    oppdatert_dato = f"{mnd_str.capitalize()} {aar}"

    artikler = [
        "artikler/hva-er-inflasjon.html",
        "artikler/rentehevinger-og-inflasjon.html",
        "artikler/slik-beskytter-du-sparepengene.html",
        "artikler/norsk-inflasjon-historisk.html",
    ]

    for fil in artikler:
        if not os.path.exists(fil):
            print(f"{fil} ikke funnet, hopper over.")
            continue

        with open(fil, "r", encoding="utf-8") as f:
            html = f.read()

        # 1. Oppdater "Oppdatert [måned] [år]"
        html = re.sub(
            r"Oppdatert \w+ \d{4}",
            f"Oppdatert {oppdatert_dato}",
            html
        )

        # 2. Oppdater siste KPI-tall i fact-kort
        # Pattern: <span class="fact-val">X,X %</span> etterfulgt av KPI-lbl
        html = re.sub(
            r'(<span class="fact-val">)\d+,\d+ %(<\/span>\s*<div class="fact-lbl">KPI)',
            '\\g<1>' + str(kpi).replace('.', ',') + ' %\\g<2>',
            html
        )

        # 3. Oppdater matvare-tall i fact-kort
        html = re.sub(
            r'(<span class="fact-val">)\d+,\d+ %(<\/span>\s*<div class="fact-lbl">Matvare)',
            '\\g<1>' + str(mat).replace('.', ',') + ' %\\g<2>',
            html
        )

        # 4. Oppdater referanser til siste KPI i løpende tekst
        # F.eks. "i desember 2025 var KPI 3,2 % og KPI-JAE 3,1 %"
        html = re.sub(
            r"i \w+ \d{4} var KPI \d+,\d+ % og KPI-JAE \d+,\d+ %",
            f"i {mnd_str} {aar} var KPI {str(kpi).replace('.', ',')} % og KPI-JAE {str(round(kpijae, 1)).replace('.', ',')} %",
            html,
            flags=re.IGNORECASE
        )

        # 5. Oppdater "inflasjonen på X % i ÅÅÅÅ"
        html = re.sub(
            r"norsk inflasjon på \d+,\d+ % i \d{4}",
            f"norsk inflasjon på {str(kpi).replace('.', ',')} % i {aar}",
            html,
            flags=re.IGNORECASE
        )

        # 6. Oppdater "I ÅÅÅÅ endte inflasjonen på X %"
        html = re.sub(
            r"I \d{4} endte inflasjonen på \d+,\d+ %",
            f"I {aar} endte inflasjonen på {str(kpi).replace('.', ',')} %",
            html
        )

        with open(fil, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"{fil} oppdatert!")



# ── OPPDATER KONSUMPRISINDEKSEN-ARTIKKEL ──────────────────────────────────────

def oppdater_konsumprisindeksen_artikkel(endringer, forrige_mnd, pub_dato):
    """Oppdaterer konsumprisindeksen-2026.html med nye KPI-tall og ny tabellrad."""
    fil = "artikler/konsumprisindeksen-2026.html"
    if not os.path.exists(fil):
        print(f"{fil} ikke funnet, hopper over.")
        return

    kpi = endringer.get("kpi_total", 0)
    kpi_str = str(kpi).replace(".", ",")
    mnd_str = MND_LANG[forrige_mnd.month].capitalize()
    aar = forrige_mnd.year
    # pub_dato kan være str ("2026-11-10") eller datetime — håndter begge
    if isinstance(pub_dato, str):
        from datetime import datetime as _dt
        pub_dato_dt = _dt.strptime(pub_dato[:10], "%Y-%m-%d")
    else:
        pub_dato_dt = pub_dato
    pub_dato_str = f"{pub_dato_dt.day}. {MND_LANG[pub_dato_dt.month]} {pub_dato_dt.year}"
    pub_dato_str = pub_dato_str[0].upper() + pub_dato_str[1:]

    # Beregn neste publiseringsdato (10. neste måned)
    if forrige_mnd.month == 12:
        neste_pub = f"10. januar {aar + 1}"
    else:
        neste_mnd = MND_LANG[forrige_mnd.month + 1]
        neste_pub = f"10. {neste_mnd} {aar}"

    with open(fil, "r", encoding="utf-8") as f:
        html = f.read()

    # 1. Oppdater dateModified i schema.org
    html = re.sub(
        r'"dateModified": "\d{4}-\d{2}-\d{2}"',
        f'"dateModified": "{datetime.now().strftime("%Y-%m-%d")}"',
        html
    )

    # 2. Oppdater "Siste tall"-boksen
    html = re.sub(
        r'<strong>Siste tall:</strong> KPI for \w+ \d{4} var <strong>\+[\d,]+ %</strong> \(12-månedersvekst\)\. Neste publisering fra SSB er [\w\. ]+\.',
        f'<strong>Siste tall:</strong> KPI for {mnd_str.lower()} {aar} var <strong>+{kpi_str} %</strong> (12-månedersvekst). Neste publisering fra SSB er {neste_pub}.',
        html
    )

    # 3. Legg til ny tabellrad øverst i tabellen (unngå duplikater)
    ny_rad = f'        <tr><td>{mnd_str} {aar}</td><td>+{kpi_str} %</td><td>{pub_dato_str}</td></tr>'
    if f'<td>{mnd_str} {aar}</td>' not in html:
        thead = '<thead><tr><th>Måned</th><th>KPI (12 mnd)</th><th>Publisert</th></tr></thead>\n'
        if thead + '      <tbody>\n' in html:
            # Tabellen har allerede en tbody: legg raden øverst i den (ikke åpne en ny)
            html = html.replace(thead + '      <tbody>\n', thead + '      <tbody>\n' + ny_rad + '\n', 1)
        else:
            html = html.replace(thead, thead + '      <tbody>\n' + ny_rad + '\n', 1)
            # Lukk tbody om den ikke finnes
            if '<tbody>' in html and '</tbody>' not in html:
                html = html.replace('</table>', '      </tbody>\n    </table>')

    # 4. Oppdater FAQ-svar med siste tall
    html = re.sub(
        r'I \w+ \d{4} var KPI [\d,]+ %\.',
        f'I {mnd_str.lower()} {aar} var KPI {kpi_str} %.',
        html
    )

    # 5. Oppdater "Oppdatert [måned] [år]"-tag
    html = re.sub(
        r'Artikkel · Oppdatert \w+ \d{4}',
        f'Artikkel · Oppdatert {mnd_str.lower()} {aar}',
        html
    )

    # 6. Oppdater ingress
    html = re.sub(
        r'Siste publiserte tall er \w+ \d{4} med [\d,]+ %',
        f'Siste publiserte tall er {mnd_str.lower()} {aar} med {kpi_str} %',
        html
    )

    # 7. Oppdater schema.org FAQ
    html = re.sub(
        r'"I \w+ \d{4} var KPI [\d,]+ %, ifølge SSB\.',
        f'"I {mnd_str.lower()} {aar} var KPI {kpi_str} %, ifølge SSB.',
        html
    )

    with open(fil, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"{fil} oppdatert med KPI {kpi_str} % for {mnd_str.lower()} {aar}!")


# ── GENERER OG-BILDER ─────────────────────────────────────────────────────────

def generer_og_bilder(endringer, forrige_mnd):
    """Genererer OG-bilder for alle sider. KPI-rapport-bildet oppdateres månedlig."""

    kpi = endringer.get("kpi_total", 0)
    mat = endringer.get("matvarer", 0)
    strom = endringer.get("elektrisitet", 0)
    mnd_str = MND_LANG[forrige_mnd.month]
    aar = forrige_mnd.year

    def fp(v):
        return (f"+{v:.1f} %" if v >= 0 else f"{v:.1f} %").replace(".", ",")

    def lag_base_svg(tittel_linjer, undertittel, emoji, bilde_id):
        tittel_html = ""
        for i, linje in enumerate(tittel_linjer):
            y = 195 + i * 82
            tittel_html += f'  <text x="80" y="{y}" font-family="system-ui,sans-serif" font-size="68" font-weight="800" fill="#ffffff" letter-spacing="-2">{linje}</text>\n'

        undertittel_y = 195 + len(tittel_linjer) * 82 + 18

        return f'''<svg width="1200" height="630" viewBox="0 0 1200 630" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bg{bilde_id}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0d3d22"/>
      <stop offset="100%" stop-color="#114d2e"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="630" fill="url(#bg{bilde_id})"/>
  <circle cx="1080" cy="100" r="220" fill="#6ee09e" opacity="0.10"/>
  <circle cx="1120" cy="520" r="160" fill="#2a9d60" opacity="0.08"/>
  <circle cx="80" cy="560" r="180" fill="#0a2e1a" opacity="0.5"/>
  <line x1="0" y1="210" x2="1200" y2="210" stroke="#6ee09e" stroke-width="1" opacity="0.07"/>
  <line x1="0" y1="420" x2="1200" y2="420" stroke="#6ee09e" stroke-width="1" opacity="0.07"/>
  <line x1="400" y1="0" x2="400" y2="630" stroke="#6ee09e" stroke-width="1" opacity="0.07"/>
  <line x1="800" y1="0" x2="800" y2="630" stroke="#6ee09e" stroke-width="1" opacity="0.07"/>
  <text x="900" y="390" font-size="210" text-anchor="middle" opacity="0.15">{emoji}</text>
  <text x="80" y="78" font-family="system-ui,sans-serif" font-size="17" font-weight="500" fill="rgba(255,255,255,0.38)" letter-spacing="1">inflasjonskalkulator.no</text>
  <rect x="80" y="98" width="60" height="5" rx="2.5" fill="#6ee09e"/>
{tittel_html}  <text x="80" y="{undertittel_y}" font-family="system-ui,sans-serif" font-size="25" font-weight="300" fill="rgba(255,255,255,0.52)">{undertittel}</text>
  <rect x="80" y="555" width="180" height="36" rx="18" fill="#6ee09e" opacity="0.18"/>
  <rect x="80" y="555" width="180" height="36" rx="18" fill="none" stroke="#6ee09e" stroke-width="1" opacity="0.45"/>
  <text x="170" y="578" font-family="system-ui,sans-serif" font-size="13" font-weight="600" fill="#6ee09e" text-anchor="middle" letter-spacing="1">Kilde: SSB / KPI</text>
</svg>'''

    # Statiske bilder – genereres kun hvis de ikke finnes
    # Statiske bilder sjekkes kun – de lastes opp manuelt en gang
    statiske = [
        "og-index.svg", "og-husleie.svg", "og-lonn.svg", "og-pensjon.svg",
        "og-ressurser.svg", "og-hva-inflasjon.svg", "og-rente.svg",
        "og-sparing.svg", "og-historisk.svg",
    ]
    for filnavn in statiske:
        if os.path.exists(filnavn):
            print(f"OG-bilde finnes: {filnavn}")
        else:
            print(f"OG-bilde mangler (last opp manuelt): {filnavn}")

    # KPI-rapport-bildet oppdateres alltid med ferske tall
    slug = MND_SLUG[forrige_mnd.month]
    rapport_svg = f'''<svg width="1200" height="630" viewBox="0 0 1200 630" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bgkpi" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0d3d22"/>
      <stop offset="100%" stop-color="#114d2e"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="630" fill="url(#bgkpi)"/>
  <circle cx="1080" cy="100" r="220" fill="#6ee09e" opacity="0.10"/>
  <circle cx="80" cy="560" r="180" fill="#0a2e1a" opacity="0.5"/>
  <line x1="0" y1="210" x2="1200" y2="210" stroke="#6ee09e" stroke-width="1" opacity="0.07"/>
  <line x1="0" y1="420" x2="1200" y2="420" stroke="#6ee09e" stroke-width="1" opacity="0.07"/>
  <line x1="400" y1="0" x2="400" y2="630" stroke="#6ee09e" stroke-width="1" opacity="0.07"/>
  <line x1="800" y1="0" x2="800" y2="630" stroke="#6ee09e" stroke-width="1" opacity="0.07"/>
  <text x="80" y="78" font-family="system-ui,sans-serif" font-size="17" font-weight="500" fill="rgba(255,255,255,0.38)" letter-spacing="1">inflasjonskalkulator.no</text>
  <rect x="80" y="98" width="60" height="5" rx="2.5" fill="#6ee09e"/>
  <text x="80" y="195" font-family="system-ui,sans-serif" font-size="68" font-weight="800" fill="#ffffff" letter-spacing="-2">KPI {mnd_str} {aar}</text>
  <text x="80" y="277" font-family="system-ui,sans-serif" font-size="68" font-weight="800" fill="#6ee09e" letter-spacing="-2">{fp(kpi)} inflasjon</text>
  <text x="80" y="328" font-family="system-ui,sans-serif" font-size="25" font-weight="300" fill="rgba(255,255,255,0.52)">Offisielle tall fra SSB – publisert 10. {mnd_str} {aar}</text>
  <rect x="80" y="390" width="620" height="2" fill="rgba(255,255,255,0.1)"/>
  <rect x="80" y="420" width="175" height="90" rx="12" fill="rgba(255,255,255,0.07)"/>
  <text x="167" y="460" font-family="system-ui,sans-serif" font-size="30" font-weight="800" fill="#6ee09e" text-anchor="middle">{fp(mat)}</text>
  <text x="167" y="488" font-family="system-ui,sans-serif" font-size="14" fill="rgba(255,255,255,0.45)" text-anchor="middle">Matvarer</text>
  <rect x="275" y="420" width="175" height="90" rx="12" fill="rgba(255,255,255,0.07)"/>
  <text x="362" y="460" font-family="system-ui,sans-serif" font-size="30" font-weight="800" fill="#6ee09e" text-anchor="middle">{fp(strom)}</text>
  <text x="362" y="488" font-family="system-ui,sans-serif" font-size="14" fill="rgba(255,255,255,0.45)" text-anchor="middle">Str&#248;m</text>
  <rect x="470" y="420" width="175" height="90" rx="12" fill="rgba(255,255,255,0.07)"/>
  <text x="557" y="460" font-family="system-ui,sans-serif" font-size="30" font-weight="800" fill="#6ee09e" text-anchor="middle">{fp(kpi)}</text>
  <text x="557" y="488" font-family="system-ui,sans-serif" font-size="14" fill="rgba(255,255,255,0.45)" text-anchor="middle">KPI totalt</text>
  <rect x="80" y="555" width="180" height="36" rx="18" fill="#6ee09e" opacity="0.18"/>
  <rect x="80" y="555" width="180" height="36" rx="18" fill="none" stroke="#6ee09e" stroke-width="1" opacity="0.45"/>
  <text x="170" y="578" font-family="system-ui,sans-serif" font-size="13" font-weight="600" fill="#6ee09e" text-anchor="middle" letter-spacing="1">Kilde: SSB / KPI</text>
</svg>'''

    with open("og-kpi-rapport.svg", "w", encoding="utf-8") as f:
        f.write(rapport_svg)
    print(f"OG KPI-rapport-bilde oppdatert: {mnd_str} {aar} – KPI {fp(kpi)}")

    # PNG-versjoner (Facebook, X, LinkedIn og Google viser ikke SVG som delingsbilde):
    #   og-kpi-rapport.png            – siste måned (KPI-oversikten)
    #   og-index.png                  – forsiden med siste KPI-tall
    #   kpi-rapport/og-<mnd>-<år>.png – egen bilde for månedens rapport
    if og_bilder:
        try:
            svg_mnd, _ = og_bilder.kpi_bilde(mnd_str, aar, kpi, mat, strom, "m")
            svg_rapport, _ = og_bilder.kpi_bilde(mnd_str, aar, kpi, mat, strom, "rapport")
            svg_forside = og_bilder.index_svg(mnd_str, aar, kpi, mat, strom)
            resultat = og_bilder.lag_png({
                f"kpi-rapport/og-{slug}-{aar}.png": svg_mnd,
                "og-kpi-rapport.png": svg_rapport,
                "og-index.png": svg_forside,
            }, rot=os.getcwd())
            print("PNG-bilder:", resultat)
        except Exception as feil:
            print("Kunne ikke lage PNG-bilder (SVG er oppdatert som før):", feil)



# ── OPPDATER KPI-RAPPORT OVERSIKTSSIDE ───────────────────────────────────────

def oppdater_kpi_oversikt(endringer, forrige_mnd, pub_dato):
    """Oppdaterer kpi-rapport/index.html med siste rapport øverst."""
    oversikt_fil = "kpi-rapport/index.html"
    if not os.path.exists(oversikt_fil):
        print(f"{oversikt_fil} ikke funnet, hopper over.")
        return

    kpi = endringer.get("kpi_total", 0)
    mnd_str = MND_LANG[forrige_mnd.month]
    slug = MND_SLUG[forrige_mnd.month]
    aar = forrige_mnd.year
    pub_mnd = MND_LANG[datetime.now().month]
    pub_dag = datetime.now().day
    fp_val = fp(kpi)
    hoy_klasse = "hoy" if kpi >= 3.0 else ""

    with open(oversikt_fil, "r", encoding="utf-8") as f:
        html = f.read()

    # Oppdater siste rapport-boksen
    html = re.sub(
        r'<strong>Siste rapport: KPI [^<]+</strong>',
        f'<strong>Siste rapport: KPI {mnd_str} {aar}</strong>',
        html
    )
    html = re.sub(
        r'Publisert \d+\. \w+ \d+ &nbsp;·&nbsp; Kilde: SSB',
        f'Publisert {pub_dag}. {pub_mnd} {aar} &nbsp;·&nbsp; Kilde: SSB',
        html
    )
    html = re.sub(
        r'(<div class="siste-tall">)[^<]+(</div>)',
        r'\g<1>' + fp_val + r'\g<2>',
        html
    )
    html = re.sub(
        r'(<a href="/kpi-rapport/)[^"]+(" class="les-btn">)',
        r'\g<1>' + f'{slug}-{aar}' + r'\g<2>',
        html
    )

    # Legg til nytt rapport-kort øverst i riktig år-seksjon
    ny_rapport_html = f'''      <a href="/kpi-rapport/{slug}-{aar}" class="rc siste-kort">
        <span class="badge">Siste</span>
        <div class="rc-mnd">{mnd_str.capitalize()} {aar}</div>
        <div class="rc-kpi">{fp_val}</div>
        <div class="rc-dato">Publisert {pub_dag}. {pub_mnd} {aar}</div>
      </a>'''

    # Fjern "siste-kort" badge og klasse fra forrige kort
    html = re.sub(r'<span class="badge">Siste</span>\s*\n\s*', '', html)
    html = re.sub(r' class="rc siste-kort"', ' class="rc"', html)

    # Legg til nytt kort øverst i år-seksjonen
    aar_id = f"rapporter-{aar}"
    if aar_id in html:
        html = html.replace(
            f'<div class="rg" id="{aar_id}">',
            f'<div class="rg" id="{aar_id}">\n{ny_rapport_html}'
        )
    else:
        # Nytt år – legg til ny seksjon
        ny_aar_seksjon = f'''
    <div class="year-title">{aar}</div>
    <div class="rg" id="{aar_id}">
{ny_rapport_html}
    </div>'''
        html = html.replace('    <div class="year-title">2025</div>', ny_aar_seksjon + '\n\n    <div class="year-title">2025</div>')

    with open(oversikt_fil, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"kpi-rapport/index.html oppdatert med {mnd_str} {aar}!")


def main():
    data, mnd_kode, fjor_kode, forrige_mnd = hent_siste_kpi()
    if not data:
        print("Kunne ikke hente data fra SSB. Avbryter.")
        return
    endringer = beregn_endringer(data, mnd_kode, fjor_kode)
    if not endringer:
        print("Kunne ikke beregne endringer. Avbryter.")
        return

    mnd_label = f"{MND_KORT[forrige_mnd.month]} {forrige_mnd.year}"
    pub_dato = datetime.now().strftime("%Y-%m-%d")

    # 1. Oppdater index.html
    with open("index.html", "r", encoding="utf-8") as f:
        html = f.read()
    html = oppdater_kpi_bar(html, endringer, mnd_label)
    html = oppdater_kategori_kort(html, endringer, mnd_label)
    html = oppdater_highlight_box(html, endringer, forrige_mnd)
    with open("index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("index.html oppdatert!")

    # 1b. Oppdater artikler
    oppdater_artikler(endringer, forrige_mnd)
    oppdater_konsumprisindeksen_artikkel(endringer, forrige_mnd, pub_dato)

    # 2. Generer KPI-rapport
    rapport_html, slug, aar = generer_kpi_rapport(endringer, forrige_mnd, pub_dato)
    os.makedirs("kpi-rapport", exist_ok=True)
    with open(f"kpi-rapport/{slug}-{aar}.html", "w", encoding="utf-8") as f:
        f.write(rapport_html)
    print(f"KPI-rapport generert: kpi-rapport/{slug}-{aar}.html")

    # 2b. Send til Google Indexing API
    google_indexing(slug, aar)

    # 2c. Oppdater oversiktsside
    oppdater_kpi_oversikt(endringer, forrige_mnd, pub_dato)

    # 3. Oppdater sitemap
    oppdater_sitemap(slug, aar, pub_dato)

    # 4. Oppdater husleie- og lonnskalkulator kun i februar
    if datetime.now().month == 2:
        jan_vekst, jan_aar = hent_januar_kpi()
        if jan_vekst:
            oppdater_husleiekalkulator(jan_vekst, jan_aar)
        kpi_snitt, snitt_aar = hent_aarlig_kpi_snitt()
        if kpi_snitt:
            oppdater_lonnskalkulator(kpi_snitt, snitt_aar)

    # 5. Generer OG-bilder
    generer_og_bilder(endringer, forrige_mnd)



# ── PING GOOGLE MED OPPDATERT SITEMAP ────────────────────────────────────────

def ping_google():
    """Pinger Google og Bing om oppdatert sitemap."""
    sitemap_url = "https://inflasjonskalkulator.no/sitemap.xml"
    
    # Ping Bing
    try:
        r = requests.get(f"https://www.bing.com/ping?sitemap={sitemap_url}", timeout=10)
        print(f"Bing ping: {r.status_code}")
    except Exception as e:
        print(f"Bing ping feilet: {e}")


def google_indexing(slug, aar):
    """Sender ny KPI-rapport URL til Google Indexing API."""
    import os, json
    
    sa_json = os.environ.get("GOOGLE_INDEXING_SA")
    if not sa_json:
        print("GOOGLE_INDEXING_SA ikke satt, hopper over.")
        return

    try:
        from google.oauth2 import service_account
        from google.auth.transport.requests import Request as GRequest

        creds = service_account.Credentials.from_service_account_info(
            json.loads(sa_json),
            scopes=["https://www.googleapis.com/auth/indexing"]
        )
        creds.refresh(GRequest())
        token = creds.token

        urls = [
            # Ny KPI-rapport
            f"https://inflasjonskalkulator.no/kpi-rapport/{slug}-{aar}",
            "https://inflasjonskalkulator.no/kpi-rapport",
            "https://inflasjonskalkulator.no/",
            # Kalkulatorer
            "https://inflasjonskalkulator.no/husleiekalkulator",
            "https://inflasjonskalkulator.no/lønnskalkulator",
            "https://inflasjonskalkulator.no/pensjonskalkulator",
            "https://inflasjonskalkulator.no/feriepengekalkulator",
            "https://inflasjonskalkulator.no/renters-rente-kalkulator",
            "https://inflasjonskalkulator.no/mva-kalkulator",
            # Artikler
            "https://inflasjonskalkulator.no/artikler/hva-er-inflasjon",
            "https://inflasjonskalkulator.no/artikler/husleieoekning-2026",
            "https://inflasjonskalkulator.no/artikler/konsumprisindeksen-2026",
            "https://inflasjonskalkulator.no/artikler/reallonnsvekst-2026",
            "https://inflasjonskalkulator.no/artikler/kroneverdi-historisk",
            "https://inflasjonskalkulator.no/artikler/indeksregulering-husleie",
            "https://inflasjonskalkulator.no/artikler/feriepenger-prosent",
            "https://inflasjonskalkulator.no/artikler/nominell-rente",
        ]

        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

        for url in urls:
            r = requests.post(
                "https://indexing.googleapis.com/v3/urlNotifications:publish",
                headers=headers,
                json={"url": url, "type": "URL_UPDATED"}
            )
            if r.status_code == 200:
                print(f"✅ Google indeksering: {url}")
            else:
                print(f"❌ Google indeksering feilet {url}: {r.status_code} {r.text[:100]}")
    except Exception as e:
        print(f"Google indeksering feilet: {e}")

    # Ping Google om ny sitemap
    ping_google()

    print("\nAlt ferdig!")


if __name__ == "__main__":
    import traceback
    try:
        main()
    except Exception as e:
        print(f"KRITISK FEIL: {e}")
        traceback.print_exc()
        import sys
        sys.exit(1)
