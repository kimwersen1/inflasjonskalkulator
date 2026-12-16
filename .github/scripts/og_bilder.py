#!/usr/bin/env python3
"""Delingsbilder (1200x630 PNG) for inflasjonskalkulator.no.

Alle bilder tegnes som SVG i samme grønne stil som KPI-bildet og gjøres om til
PNG med Inter-fontene i .github/fonts (se svg_til_png.cjs). PNG brukes fordi
Facebook, X, LinkedIn og Google ikke viser SVG som delingsbilde.

Bruk fra repoets rot:
    python3 .github/scripts/og_bilder.py            # alle sider
    python3 .github/scripts/og_bilder.py --kpi      # kun KPI-bildene (forside, rapport, måneder)

Månedlige KPI-bilder lages også av oppdater_kpi.py (funksjonene under importeres der).
"""
import glob
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import unicodedata
from xml.sax.saxutils import escape

HER = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HER, "..", ".."))
FONTMAPPE = os.path.join(HER, "..", "fonts")
SITE = "https://inflasjonskalkulator.no"
ACCENT = "#6ee09e"
FAMILIE = "Inter,sans-serif"

# ── TEKSTMÅLING (til linjebryting) ───────────────────────────────────────────
_VEKTFIL = {300: "Light", 400: "Regular", 500: "Medium", 600: "SemiBold", 800: "ExtraBold"}
_fontcache = {}


def maal(tekst, vekt, storrelse, ls=0.0):
    """Bredde i px for tekst med Inter (samme font som bildet tegnes med)."""
    try:
        from PIL import ImageFont
        nokkel = (vekt, storrelse)
        if nokkel not in _fontcache:
            fil = os.path.join(FONTMAPPE, f"Inter-{_VEKTFIL[vekt]}.otf")
            _fontcache[nokkel] = ImageFont.truetype(fil, storrelse)
        return _fontcache[nokkel].getlength(tekst) + ls * len(tekst)
    except Exception:
        return 0.58 * storrelse * len(tekst) + ls * len(tekst)


def bryt(tekst, vekt, storrelse, bredde, ls=0.0):
    linjer, cur = [], ""
    for ord_ in tekst.split():
        prov = (cur + " " + ord_).strip()
        if not cur or maal(prov, vekt, storrelse, ls) <= bredde:
            cur = prov
        else:
            linjer.append(cur)
            cur = ord_
    if cur:
        linjer.append(cur)
    return linjer


def e(t):
    return escape(t, {'"': "&quot;"})


# ── BAKGRUNN OG FELLES DELER ─────────────────────────────────────────────────
def start_svg(id_):
    return f'''<svg width="1200" height="630" viewBox="0 0 1200 630" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="bg{id_}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0d3d22"/>
      <stop offset="100%" stop-color="#114d2e"/>
    </linearGradient>
  </defs>
  <rect width="1200" height="630" fill="url(#bg{id_})"/>
  <circle cx="1080" cy="100" r="220" fill="{ACCENT}" opacity="0.10"/>
  <circle cx="1120" cy="540" r="160" fill="#2a9d60" opacity="0.08"/>
  <circle cx="80" cy="560" r="180" fill="#0a2e1a" opacity="0.5"/>
  <line x1="0" y1="210" x2="1200" y2="210" stroke="{ACCENT}" stroke-width="1" opacity="0.07"/>
  <line x1="0" y1="420" x2="1200" y2="420" stroke="{ACCENT}" stroke-width="1" opacity="0.07"/>
  <line x1="400" y1="0" x2="400" y2="630" stroke="{ACCENT}" stroke-width="1" opacity="0.07"/>
  <line x1="800" y1="0" x2="800" y2="630" stroke="{ACCENT}" stroke-width="1" opacity="0.07"/>
  <text x="80" y="78" font-family="{FAMILIE}" font-size="17" font-weight="500" fill="rgba(255,255,255,0.38)" letter-spacing="1">inflasjonskalkulator.no</text>
  <rect x="80" y="98" width="60" height="5" rx="2.5" fill="{ACCENT}"/>
'''


def pille(tekst, x=80, y=555):
    b = int(maal(tekst, 600, 13, 1.0)) + 44
    return (
        f'  <rect x="{x}" y="{y}" width="{b}" height="36" rx="18" fill="{ACCENT}" opacity="0.18"/>\n'
        f'  <rect x="{x}" y="{y}" width="{b}" height="36" rx="18" fill="none" stroke="{ACCENT}" stroke-width="1" opacity="0.45"/>\n'
        f'  <text x="{x + b / 2:.0f}" y="{y + 23}" font-family="{FAMILIE}" font-size="13" font-weight="600" fill="{ACCENT}" text-anchor="middle" letter-spacing="1">{e(tekst)}</text>\n'
    )


# ── IKONER (tegnet rundt 0,0, ca. ±80 px) ────────────────────────────────────
IKONER = {
    "kalkulator": '<rect x="-52" y="-72" width="104" height="144" rx="14"/><rect x="-36" y="-56" width="72" height="30" rx="6" fill="#6ee09e" fill-opacity="0.25"/>'
                  + "".join(f'<circle cx="{x}" cy="{y}" r="7" fill="#6ee09e" stroke="none"/>' for y in (-4, 22, 48) for x in (-26, 0, 26)),
    "hus": '<path d="M-72 10 L0 -60 L72 10"/><path d="M-52 -6 V64 H52 V-6"/><rect x="-14" y="26" width="28" height="38" rx="4"/>',
    "diagram": '<path d="M-66 -68 V66 H72"/><rect x="-42" y="8" width="26" height="58" rx="4" fill="#6ee09e" fill-opacity="0.85" stroke="none"/>'
               '<rect x="-4" y="-22" width="26" height="88" rx="4" fill="#6ee09e" fill-opacity="0.85" stroke="none"/>'
               '<rect x="34" y="-54" width="26" height="120" rx="4" fill="#6ee09e" fill-opacity="0.85" stroke="none"/>',
    "prosent": '<circle cx="-38" cy="-38" r="18"/><circle cx="38" cy="38" r="18"/><path d="M54 -66 L-54 66"/>',
    "mynter": '<ellipse cx="0" cy="-46" rx="56" ry="20"/><path d="M-56 -46 V-14 A56 20 0 0 0 56 -14 V-46"/>'
              '<path d="M-56 -14 V18 A56 20 0 0 0 56 18 V-14"/><path d="M-56 18 V50 A56 20 0 0 0 56 50 V18"/>',
    "dokument": '<rect x="-50" y="-68" width="100" height="136" rx="12"/><path d="M-28 -32 H28 M-28 -8 H28 M-28 16 H28 M-28 40 H4"/>',
    "koffert": '<rect x="-66" y="-30" width="132" height="92" rx="14"/><path d="M-26 -30 V-44 A8 8 0 0 1 -18 -52 H18 A8 8 0 0 1 26 -44 V-30"/><path d="M-66 8 H66"/><rect x="-10" y="0" width="20" height="18" rx="4" fill="#6ee09e" stroke="none"/>',
    "hjerte": '<path d="M0 62 C-94 2 -74 -64 -34 -60 C-14 -58 0 -42 0 -32 C0 -42 14 -58 34 -60 C74 -64 94 2 0 62 Z"/>',
    "bil": '<rect x="-80" y="6" width="160" height="40" rx="12"/><path d="M-52 6 L-36 -30 Q-33 -36 -26 -36 H30 Q37 -36 42 -30 L58 6"/><path d="M0 -36 V6"/><circle cx="-46" cy="48" r="16" fill="#114d2e"/><circle cx="46" cy="48" r="16" fill="#114d2e"/>',
    "lyn": '<path d="M14 -74 L-42 8 H-4 L-16 74 L46 -14 H8 Z"/>',
    "klode": '<circle cx="0" cy="0" r="62"/><ellipse cx="0" cy="0" rx="26" ry="62"/><path d="M-62 0 H62 M-54 -30 H54 M-54 30 H54"/>',
    "hatt": '<path d="M0 -50 L82 -12 L0 26 L-82 -12 Z"/><path d="M-48 8 V42 Q0 68 48 42 V8"/><path d="M82 -12 V32"/>',
    "skjold": '<path d="M0 -70 L60 -46 V4 Q60 50 0 74 Q-60 50 -60 4 V-46 Z"/><path d="M-22 4 L-6 22 L26 -14"/>',
    "snakkebobler": '<rect x="-74" y="-58" width="92" height="62" rx="14"/><path d="M-50 4 L-58 24 L-32 4"/><rect x="-18" y="-6" width="92" height="62" rx="14"/><path d="M50 56 L58 76 L32 56"/>',
    "klokke": '<circle cx="0" cy="0" r="64"/><path d="M0 -36 V0 L26 18"/>',
    "vekt": '<path d="M0 -66 V58 M-32 66 H32 M-66 -46 H66"/><path d="M-66 -46 L-86 8 H-46 Z"/><path d="M66 -46 L46 8 H86 Z"/>',
    "smilefjes": '<circle cx="0" cy="0" r="64"/><circle cx="-22" cy="-14" r="5" fill="#6ee09e" stroke="none"/><circle cx="22" cy="-14" r="5" fill="#6ee09e" stroke="none"/><path d="M-30 18 Q0 46 30 18"/>',
    "sol": '<circle cx="0" cy="0" r="28"/><path d="M0 -64 V-44 M0 44 V64 M-64 0 H-44 M44 0 H64 M-45 -45 L-31 -31 M45 45 L31 31 M-45 45 L-31 31 M45 -45 L31 -31"/>',
    "person": '<circle cx="0" cy="-34" r="26"/><path d="M-60 66 Q-60 12 0 12 Q60 12 60 66"/>',
}


def velg_ikon(slug, tittel, kind):
    if kind == "info":
        return {"om-oss": "person", "kontakt": "snakkebobler", "personvern": "skjold", "annonseinformasjon": "dokument"}.get(
            os.path.splitext(os.path.basename(slug))[0], "dokument")
    t = (slug + " " + rens_tittel(tittel)).lower()
    if "ferie" in slug.lower() and "oppsigelse" not in slug.lower():
        return "sol"
    regler = [
        ("oversetter", "snakkebobler"),
        (r"krypto|bitcoin", "mynter"),
                (r"kurs|valuta|dollar|euro|pund|zloty|svensk krone|dansk krone|vekslings", "klode"),
        (r"forsikring", "skjold"),
        (r"lånekassen|studie|student", "hatt"),
        (r"strøm|strom|spotpris", "lyn"),
        (r"\b(elbil|bil|firmabil)\b|kjøre|kjore|kilometer|bompenge|henger|rulleomkrets|pendler|reisefradrag|naturalytelser", "bil"),
        (r"timel|arslonn-kalkulator", "klokke"),
        (r"bolig|husleie|eiendom|dokumentavgift|energimerking|hvem-eier|bsu|gjeldsrenter", "hus"),
        (r"netto", "prosent"),
        (r"bmi|kmi|kalori|vekt|promille|alkohol|gravid|svangerskap|frikort|egenandel", "hjerte"),
        (r"kredittkort|aksje|fond|spar|rente|lån|laan|refinans|gjeld|budsjett|terminbel|termin|\bips\b|ips-|egenkapital|depositum", "mynter"),
        (r"barn|foreldre|pappa|kontantst|engangsst|\bsfo\b|sfo-|klær", "smilefjes"),
        (r"\barv|arveavgift|\bgave|gave-", "vekt"),
        (r"dagpenger|sykepenger|uføre|ufore|\baap\b|aap-|arbeidsavklaring|bostøtte|bostotte|sosialhjelp|nav-|alderspensjon|\bafp\b|afp-|pensjon|sykemelding|permittering", "person"),
        (r"kpi|inflasjon|konsumpris|indeksreg|kroneverdi|prisvekst|historisk|lonnsvekst", "diagram"),
        (r"skatt|fradrag|mva|prosent|avgift", "prosent"),
        (r"lønn|lonn|yrke|arbeidsgiver|minstel|oppsigelse|overtid|arbeidsmilj|ansatt|bonus", "koffert"),
    ]
    for monster, ikon in regler:
        if re.search(monster, t):
            return ikon
    return "dokument" if kind == "artikkel" else "kalkulator"


def ikon_panel(ikon):
    return (
        '  <rect x="790" y="110" width="330" height="410" rx="26" fill="rgba(255,255,255,0.06)" stroke="rgba(110,224,158,0.20)" stroke-width="1.5"/>\n'
        '  <circle cx="955" cy="315" r="128" fill="none" stroke="rgba(110,224,158,0.16)" stroke-width="2"/>\n'
        '  <circle cx="955" cy="315" r="100" fill="rgba(110,224,158,0.07)"/>\n'
        f'  <g transform="translate(955 315) scale(1.05)" fill="none" stroke="{ACCENT}" stroke-width="7" stroke-linecap="round" stroke-linejoin="round">{IKONER[ikon]}</g>\n'
    )


# ── ALMINNELIG SIDEKORT ──────────────────────────────────────────────────────
def kort_svg(overskrift, undertittel, ikon, merkelapp, id_="kort"):
    bredde = 640
    # tittelstørrelse: størst mulig, helst to linjer
    valg = None
    for maks, s in [(2, 72), (2, 68), (2, 64), (2, 60), (2, 56), (2, 52), (3, 56), (3, 52), (3, 48), (3, 44), (3, 40)]:
        ls = -s * 0.03
        linjer = bryt(overskrift, 800, s, bredde, ls)
        if len(linjer) <= maks and all(maal(x, 800, s, ls) <= bredde for x in linjer):
            valg = (s, linjer, ls)
            break
    if not valg:
        s, ls = 40, -1.2
        valg = (s, bryt(overskrift, 800, s, bredde, ls)[:3], ls)
    s, linjer, ls = valg
    lh = round(s * 1.1)

    sub = []
    if undertittel:
        sub = bryt(undertittel, 300, 28, bredde)
        if len(sub) > 2:
            sub = sub[:2]
            sub[1] = sub[1].rstrip(" ,.;:–-") + "…"
            while maal(sub[1], 300, 28) > bredde and " " in sub[1]:
                sub[1] = sub[1][: sub[1].rstrip("…").rfind(" ")] + "…"
            # ikke avslutt på et smått bindeord
            ordliste = sub[1].rstrip("…").split(" ")
            while len(ordliste) > 2 and ordliste[-1].strip(",.;:").lower() in ("og", "i", "for", "til", "på", "av", "med", "om", "en", "et", "som", "er"):
                ordliste.pop()
            sub[1] = " ".join(ordliste).rstrip(" ,.;:–-") + "…"
    sub_lh = 38
    gap = 28 if sub else 0
    hoyde = len(linjer) * lh + gap + len(sub) * sub_lh
    topp = 135 + (385 - hoyde) / 2
    topp = max(topp, 130)

    svg = start_svg(id_)
    y = topp + s * 0.80
    for linje in linjer:
        svg += f'  <text x="80" y="{y:.0f}" font-family="{FAMILIE}" font-size="{s}" font-weight="800" fill="#ffffff" letter-spacing="{ls:.1f}">{e(linje)}</text>\n'
        y += lh
    y = topp + len(linjer) * lh + gap + 20
    for linje in sub:
        svg += f'  <text x="80" y="{y:.0f}" font-family="{FAMILIE}" font-size="28" font-weight="300" fill="rgba(255,255,255,0.6)">{e(linje)}</text>\n'
        y += sub_lh
    svg += ikon_panel(ikon)
    svg += pille(merkelapp)
    svg += "</svg>\n"
    return svg


# ── KPI-BILDER (stilen brukeren liker) ───────────────────────────────────────
def kpi_svg(mnd_str, aar, kpi=None, mat=None, strom=None, undertekst=None, id_="kpi"):
    """KPI-bildet. Uten tall (kpi=None) vises en nøytral variant uten statistikk-bokser."""
    svg = start_svg(id_)
    if kpi is not None:
        svg += f'  <text x="80" y="195" font-family="{FAMILIE}" font-size="68" font-weight="800" fill="#ffffff" letter-spacing="-2">KPI {e(mnd_str)} {aar}</text>\n'
        svg += f'  <text x="80" y="277" font-family="{FAMILIE}" font-size="68" font-weight="800" fill="{ACCENT}" letter-spacing="-2">{e(fp(kpi))} inflasjon</text>\n'
    else:
        svg += f'  <text x="80" y="195" font-family="{FAMILIE}" font-size="68" font-weight="800" fill="#ffffff" letter-spacing="-2">KPI {e(mnd_str)} {aar}</text>\n'
        svg += f'  <text x="80" y="277" font-family="{FAMILIE}" font-size="68" font-weight="800" fill="{ACCENT}" letter-spacing="-2">Norsk inflasjon</text>\n'
    svg += f'  <text x="80" y="328" font-family="{FAMILIE}" font-size="25" font-weight="300" fill="rgba(255,255,255,0.52)">{e(undertekst or "Offisielle tall fra SSB")}</text>\n'
    if kpi is not None:
        svg += '  <rect x="80" y="390" width="620" height="2" fill="rgba(255,255,255,0.1)"/>\n'
        for x, verdi, navn in [(80, mat, "Matvarer"), (275, strom, "Strøm"), (470, kpi, "KPI totalt")]:
            if verdi is None:
                continue
            svg += f'  <rect x="{x}" y="420" width="175" height="90" rx="12" fill="rgba(255,255,255,0.07)"/>\n'
            svg += f'  <text x="{x + 87}" y="460" font-family="{FAMILIE}" font-size="30" font-weight="800" fill="{ACCENT}" text-anchor="middle">{e(fp(verdi))}</text>\n'
            svg += f'  <text x="{x + 87}" y="488" font-family="{FAMILIE}" font-size="14" fill="rgba(255,255,255,0.45)" text-anchor="middle">{e(navn)}</text>\n'
    svg += pille("Kilde: SSB / KPI")
    svg += "</svg>\n"
    return svg


def fp(v):
    """+3,6 % / -1,2 % (samme skrivemåte som KPI-sidene)."""
    return (f"+{v:.1f} %" if v >= 0 else f"{v:.1f} %").replace(".", ",")


def index_svg(mnd_str, aar, kpi, mat, strom, id_="index"):
    """Forsiden. Tittelen går over hele bredden og statistikk-boksen ligger under, så ingenting overlapper."""
    s = 78
    ls = -s * 0.03
    while maal("Inflasjonskalkulator.no", 800, s, ls) > 1040 and s > 50:
        s -= 2
        ls = -s * 0.03
    svg = start_svg(id_)
    svg += (
        f'  <text x="80" y="205" font-family="{FAMILIE}" font-size="{s}" font-weight="800" fill="#ffffff" letter-spacing="{ls:.1f}">Inflasjonskalkulator<tspan fill="{ACCENT}">.no</tspan></text>\n'
        f'  <text x="80" y="262" font-family="{FAMILIE}" font-size="28" font-weight="300" fill="rgba(255,255,255,0.58)">Beregn kjøpekraft og prisvekst fra 1960</text>\n'
    )
    # tre fordeler med hake
    for i, tekst in enumerate(["Gratis å bruke", "Oppdatert med SSB-tall", "Fra 1960 til i dag"]):
        y = 380 + i * 52
        svg += (
            f'  <circle cx="98" cy="{y - 8}" r="15" fill="{ACCENT}" fill-opacity="0.18"/>\n'
            f'  <path d="M90 {y - 8} l6 6 l11 -12" fill="none" stroke="{ACCENT}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>\n'
            f'  <text x="128" y="{y}" font-family="{FAMILIE}" font-size="24" font-weight="400" fill="rgba(255,255,255,0.78)">{e(tekst)}</text>\n'
        )
    # statistikk-boks (egen plass, nederst til høyre)
    svg += (
        '  <rect x="700" y="318" width="420" height="232" rx="22" fill="rgba(255,255,255,0.07)" stroke="rgba(110,224,158,0.22)" stroke-width="1.5"/>\n'
        f'  <text x="910" y="362" font-family="{FAMILIE}" font-size="15" font-weight="600" fill="rgba(255,255,255,0.5)" text-anchor="middle" letter-spacing="2">KPI {e(mnd_str.upper())} {aar}</text>\n'
        f'  <text x="910" y="450" font-family="{FAMILIE}" font-size="92" font-weight="800" fill="{ACCENT}" text-anchor="middle" letter-spacing="-3">{e(fp(kpi))}</text>\n'
        f'  <text x="910" y="486" font-family="{FAMILIE}" font-size="17" fill="rgba(255,255,255,0.55)" text-anchor="middle">12-månedersvekst · SSB</text>\n'
    )
    if mat is not None and strom is not None:
        svg += f'  <text x="910" y="522" font-family="{FAMILIE}" font-size="15" fill="rgba(255,255,255,0.42)" text-anchor="middle">Matvarer {e(fp(mat))} · Strøm {e(fp(strom))}</text>\n'
    svg += "</svg>\n"
    return svg


def lonn_svg(id_="lonn"):
    """Lønnskalkulator-bildet (søylediagram) i samme oppsett som før."""
    svg = start_svg(id_)
    svg += (
        f'  <text x="80" y="205" font-family="{FAMILIE}" font-size="66" font-weight="800" fill="#ffffff" letter-spacing="-2">Lønnskalkulator</text>\n'
        f'  <text x="80" y="285" font-family="{FAMILIE}" font-size="66" font-weight="800" fill="{ACCENT}" letter-spacing="-2">2026</text>\n'
        f'  <text x="80" y="352" font-family="{FAMILIE}" font-size="25" font-weight="300" fill="rgba(255,255,255,0.58)">Beregn reallønn og kjøpekraft</text>\n'
        f'  <text x="80" y="388" font-family="{FAMILIE}" font-size="25" font-weight="300" fill="rgba(255,255,255,0.58)">etter inflasjon</text>\n'
    )
    # søyler: (år, prosent, høyde, farge)
    søyler = [(2021, "+3.5%", 260, ACCENT), (2022, "-1.2%", 89, "#e07070"), (2023, "+0.5%", 37, ACCENT),
              (2024, "+1.8%", 133, ACCENT), (2025, "+1.9%", 141, ACCENT)]
    grunn = 500
    for i, (aar, tekst, h, farge) in enumerate(søyler):
        x = 788 + i * 70
        svg += (
            f'  <rect x="{x}" y="{grunn - h}" width="52" height="{h}" rx="6" fill="{farge}" opacity="0.85"/>\n'
            f'  <text x="{x + 26}" y="{grunn - h - 10}" font-family="{FAMILIE}" font-size="15" font-weight="800" fill="{farge}" text-anchor="middle">{tekst}</text>\n'
            f'  <text x="{x + 26}" y="{grunn + 24}" font-family="{FAMILIE}" font-size="14" fill="rgba(255,255,255,0.45)" text-anchor="middle">{aar}</text>\n'
        )
    svg += f'  <line x1="778" y1="{grunn}" x2="1130" y2="{grunn}" stroke="rgba(255,255,255,0.15)" stroke-width="1.5"/>\n'
    svg += pille("Gratis kalkulator")
    svg += "</svg>\n"
    return svg


# ── LES SIDER ────────────────────────────────────────────────────────────────
def alle_sider(rot=REPO):
    sider = []
    for f in sorted(glob.glob("**/*.html", root_dir=rot, recursive=True)):
        if f.startswith((".", "node_modules")) or f == "nav-test.html":
            continue
        sider.append(f)
    return sider


def les_sidemeta(filsti):
    s = open(filsti, encoding="utf-8").read()
    hode = s.split("</head>")[0]
    m = re.search(r"<title>(.*?)</title>", hode, re.S)
    tittel = html.unescape(m.group(1)).strip() if m else ""
    m = re.search(r'<meta name="description" content="([^"]*)"', hode)
    beskr = html.unescape(m.group(1)).strip() if m else ""
    m = re.search(r'<link rel="canonical" href="([^"]+)"', hode)
    kanon = m.group(1) if m else ""
    return tittel, beskr, kanon


def rens_tittel(t):
    t = t.replace("­", "").strip()
    t = re.sub(r"\s*\|\s*inflasjonskalkulator(\.no)?\s*$", "", t, flags=re.I)
    t = re.sub(r"\s*[–-]\s*inflasjonskalkulator\.no\s*$", "", t, flags=re.I)
    return t.strip()


def del_tittel(t):
    for sep in (" – ", " — ", " - "):
        if sep in t:
            a, b = t.split(sep, 1)
            a, b = a.strip(), b.strip()
            if len(a) <= 5:  # f.eks. «IPS – Individuell pensjonssparing 2026: regler»: ta med forklaringen i overskriften
                m = re.match(r"^(.+?)[:,]\s+(.+)$", b)
                if m:
                    return f"{a} – {m.group(1)}", m.group(2)
            return a, b
    m = re.match(r"^(.{4,}?[?:])\s+(.+)$", t)
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return t, ""


def stor_forst(t):
    return t[:1].upper() + t[1:] if t else t


def kort_tekst(filrel, tittel, beskr):
    """Overskrift + undertittel til sidekortet."""
    t = rens_tittel(tittel)
    over, under = del_tittel(t)
    if not under and beskr:
        under = re.split(r"(?<=[.!?])\s", beskr)[0]
    return over, stor_forst(under)


INFOSIDER = ("om-oss.html", "kontakt.html", "personvern.html", "annonseinformasjon.html")


def side_type(filrel):
    if filrel in INFOSIDER:
        return "info"
    if filrel.startswith("kpi-rapport/") and not filrel.endswith("index.html"):
        return "kpi"
    if filrel.startswith("artikler/") and not filrel.endswith("index.html"):
        return "artikkel"
    if filrel.endswith("index.html") or filrel in ("ressurser.html", "kalkulatorer.html", "kalkulator-pa-nett.html"):
        return "oversikt"
    return "kalkulator"


MERKELAPP = {"artikkel": "Artikkel", "kalkulator": "Gratis kalkulator", "oversikt": "Oversikt", "kpi": "Kilde: SSB / KPI", "info": "Om nettstedet"}

_TRANS = str.maketrans({"æ": "ae", "ø": "o", "å": "a", "é": "e", "ö": "o", "ä": "a", "ü": "u", "о": "o"})


def ascii_slug(filrel):
    base = filrel[:-5] if filrel.endswith(".html") else filrel
    base = base.lower().translate(_TRANS)
    base = unicodedata.normalize("NFKD", base).encode("ascii", "ignore").decode()
    base = re.sub(r"[^a-z0-9]+", "-", base).strip("-")
    return base


# ── KPI-DATA FRA EKSISTERENDE RAPPORTSIDER ───────────────────────────────────
MND = ["januar", "februar", "mars", "april", "mai", "juni", "juli", "august", "september", "oktober", "november", "desember"]


def les_kpi_side(filsti):
    """Henter månedens tall fra en kpi-rapport/<måned>-<år>.html. None hvis tallene mangler."""
    navn = os.path.basename(filsti)[:-5]
    m = re.match(r"([a-zæøå]+)-(\d{4})$", navn)
    if not m or m.group(1) not in MND:
        return None
    s = open(filsti, encoding="utf-8").read()
    verdier = {}
    for v, lab in re.findall(r'class="sv[^"]*">([^<]*)</span><div class="sl">([^<]*)', s):
        verdier[lab.strip()] = v.strip()

    def tall(k):
        v = verdier.get(k, "")
        mm = re.match(r"^([+\-−–]?\d+(?:[.,]\d+)?)\s*%$", v)
        return float(mm.group(1).replace(",", ".").replace("−", "-").replace("–", "-")) if mm else None

    kpi = tall("KPI totalt (12 mnd.)")
    mp = re.search(r"Publiser(?:t|es)\s+([^&<]+?)\s*(?:&nbsp;|<)", s)
    return {"mnd": m.group(1), "aar": int(m.group(2)), "kpi": kpi, "mat": tall("Matvarer"), "strom": tall("Strøm"),
            "publisert": mp.group(1).strip() if mp else ""}


def siste_kpi(rot=REPO):
    """Siste måned med faktiske tall."""
    beste = None
    for f in glob.glob(os.path.join(rot, "kpi-rapport", "*-20??.html")):
        d = les_kpi_side(f)
        if d and d["kpi"] is not None:
            nokkel = (d["aar"], MND.index(d["mnd"]))
            if not beste or nokkel > beste[0]:
                beste = (nokkel, d)
    return beste[1] if beste else None


def publisert_tekst(mnd, aar):
    """SSB publiserer månedens KPI den 10. i måneden etter."""
    i = MND.index(mnd) + 1
    pm, pa = (MND[i], aar) if i < 12 else (MND[0], aar + 1)
    return f"publisert 10. {pm} {pa}"


def kpi_alt(mnd, aar, kpi, mat=None, strom=None):
    if kpi is None:
        return f"KPI {mnd} {aar}: norsk inflasjon fra SSB, publiseres 10. i måneden etter. Bilde fra inflasjonskalkulator.no"
    deler = [f"norsk inflasjon {fp(kpi)}"]
    if mat is not None:
        deler.append(f"matvarer {fp(mat)}")
    if strom is not None:
        deler.append(f"strøm {fp(strom)}")
    return f"KPI {mnd} {aar}: " + ", ".join(deler) + ". Tall fra SSB. Bilde fra inflasjonskalkulator.no"


def kpi_bilde(mnd, aar, kpi, mat, strom, id_="kpi"):
    """(svg, alt) for en KPI-måned. Uten tall: nøytral variant."""
    if kpi is not None:
        under = f"Offisielle tall fra SSB – {publisert_tekst(mnd, aar)}"
    else:
        under = f"SSB publiserer tallene 10. {MND[(MND.index(mnd) + 1) % 12]}"
    return kpi_svg(mnd, aar, kpi, mat, strom, under, id_), kpi_alt(mnd, aar, kpi, mat, strom)


# ── BYGG ALLE BILDER ─────────────────────────────────────────────────────────
def alt_for_kort(over, under):
    alt = f"{over} – {under}" if under else over
    alt = alt.rstrip(".")
    return f"{alt}. Illustrasjon fra inflasjonskalkulator.no"


def bygg_bilder(rot=REPO, kun_kpi=False):
    """Returnerer {filrel: (png_rel, alt, svg)} for alle sider."""
    ut = {}
    brukt = set()
    siste = siste_kpi(rot)
    for filrel in alle_sider(rot):
        filsti = os.path.join(rot, filrel)
        tittel, beskr, kanon = les_sidemeta(filsti)
        typ = side_type(filrel)
        if filrel == "index.html":
            if not siste:
                continue
            svg = index_svg(siste["mnd"], siste["aar"], siste["kpi"], siste["mat"], siste["strom"])
            alt = (f"Inflasjonskalkulator.no – beregn kjøpekraft og prisvekst fra 1960. "
                   f"Siste KPI: {fp(siste['kpi'])} i {siste['mnd']} {siste['aar']} (SSB)")
            ut[filrel] = ("og-index.png", alt, svg)
        elif filrel == "kpi-rapport/index.html":
            if not siste:
                continue
            svg, alt = kpi_bilde(siste["mnd"], siste["aar"], siste["kpi"], siste["mat"], siste["strom"], "rapport")
            ut[filrel] = ("og-kpi-rapport.png", "KPI-rapporter fra SSB – siste måned: " + alt[len("KPI "):], svg)
        elif typ == "kpi":
            d = les_kpi_side(filsti)
            if not d:
                continue
            svg, alt = kpi_bilde(d["mnd"], d["aar"], d["kpi"], d["mat"], d["strom"], "m")
            ut[filrel] = (f"kpi-rapport/og-{d['mnd']}-{d['aar']}.png", alt, svg)
        elif kun_kpi:
            continue
        elif filrel == "lønnskalkulator.html":
            ut[filrel] = ("og/lonnskalkulator.png",
                          "Lønnskalkulator 2026 – beregn reallønn og kjøpekraft etter inflasjon. Søylediagram over årlig reallønn 2021–2025. Illustrasjon fra inflasjonskalkulator.no",
                          lonn_svg())
        else:
            over, under = kort_tekst(filrel, tittel, beskr)
            ikon = velg_ikon(filrel, tittel, typ)
            svg = kort_svg(over, under, ikon, MERKELAPP[typ])
            navn = ascii_slug(filrel)
            while navn in brukt:  # to sider kan få samme ascii-navn (f.eks. lik tittel med ulik skrivemåte)
                navn += "-2"
            brukt.add(navn)
            ut[filrel] = (f"og/{navn}.png", alt_for_kort(over, under), svg)
    return ut


def lag_png(bilder, rot=REPO):
    """bilder: {png_rel: svg_tekst}. Skriver PNG-filer med resvg (node)."""
    with tempfile.TemporaryDirectory() as tmp:
        liste = []
        for i, (png_rel, svg) in enumerate(bilder.items()):
            sp = os.path.join(tmp, f"{i}.svg")
            with open(sp, "w", encoding="utf-8") as f:
                f.write(svg)
            liste.append({"svg": sp, "png": os.path.join(rot, png_rel)})
        mf = os.path.join(tmp, "liste.json")
        with open(mf, "w", encoding="utf-8") as f:
            json.dump(liste, f)
        r = subprocess.run(["node", os.path.join(HER, "svg_til_png.cjs"), mf], capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError("svg_til_png feilet: " + r.stderr[-500:])
        krympet = 0
        try:  # 256-fargers PNG: ser lik ut (flate farger og tekst), men filene blir ca. 60 % mindre
            from PIL import Image
            for ent in liste:
                with Image.open(ent["png"]) as im:
                    q = im.convert("RGB").quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
                q.save(ent["png"], "PNG", optimize=True)
                krympet += 1
        except ImportError:
            pass
        return r.stdout.strip() + (f" (komprimert: {krympet})" if krympet else "")


def main():
    kun_kpi = "--kpi" in sys.argv
    bilder = bygg_bilder(REPO, kun_kpi)
    unike = {}
    for filrel, (png_rel, alt, svg) in bilder.items():
        if png_rel in unike and unike[png_rel] != svg:
            print("ADVARSEL: samme bildenavn for flere sider:", png_rel, filrel)
        unike[png_rel] = svg
    print(lag_png(unike))
    if "--kart" in sys.argv:  # skriv oversikt side -> bilde/alt (brukes av og_meta.py)
        sti = sys.argv[sys.argv.index("--kart") + 1]
        with open(sti, "w", encoding="utf-8") as f:
            json.dump({k: {"png": v[0], "alt": v[1]} for k, v in bilder.items()}, f, ensure_ascii=False, indent=1)
    print("Sider med bilde:", len(bilder))


if __name__ == "__main__":
    main()
