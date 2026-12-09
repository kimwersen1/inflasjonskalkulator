#!/usr/bin/env python3
"""Legger delingsbilde med alt-tekst inn i <head> på sidene (kun tillegg).

For hver side settes:
  og:image (PNG) + og:image:width/height/type/alt
  twitter:card (summary_large_image), twitter:image + twitter:image:alt
  og:title/og:description/og:url/og:type/og:site_name/og:locale og twitter:title/description - kun hvis de mangler
  "image" (ImageObject med caption) i sidens hoved-JSON-LD (Article/NewsArticle/WebApplication/...), hvis den mangler

Det som allerede står på siden (tittel, beskrivelse, canonical, brødtekst, JSON-LD for øvrig) røres ikke.
Kjør fra repoets rot:  python3 .github/scripts/og_meta.py kart.json
der kart.json lages av  og_bilder.py --kart kart.json
"""
import html as htmlmod
import json
import os
import re
import sys

SITE = "https://inflasjonskalkulator.no"
BRED, HOYDE = 1200, 630

# Rekkefølge når siden har flere JSON-LD-blokker: første treff i denne lista får "image"
LD_TYPER = ["Article", "NewsArticle", "BlogPosting", "SoftwareApplication", "WebApplication", "WebPage"]


def a(t):
    return htmlmod.escape(t, quote=True)


def meta_prop(navn, verdi):
    return f'<meta property="{navn}" content="{a(verdi)}">'


def meta_navn(navn, verdi):
    return f'<meta name="{navn}" content="{a(verdi)}">'


def les_attr(hode, tagregex):
    m = re.search(tagregex, hode)
    return htmlmod.unescape(m.group(1)).strip() if m else ""


def finn_tag(hode, attr, navn):
    """Regex som matcher <meta attr="navn" content="...">  (content i gruppe 1)."""
    return re.compile(r'<meta\s+' + attr + r'="' + re.escape(navn) + r'"\s+content="([^"]*)"\s*/?>')


def har(hode, attr, navn):
    return finn_tag(hode, attr, navn).search(hode) is not None


def sett_meta(hode, attr, navn, verdi, lager):
    """Oppdaterer eksisterende tag (returnerer True) eller returnerer False og legger tag i lager."""
    mal = finn_tag(hode, attr, navn)
    ny = f'<meta {attr}="{navn}" content="{a(verdi)}">'
    if mal.search(hode):
        return mal.sub(lambda m: ny, hode, count=1), True
    lager.append(ny)
    return hode, False


def lag_ld_bilde(url, alt):
    return json.dumps({"@type": "ImageObject", "url": url, "width": BRED, "height": HOYDE, "caption": alt},
                      ensure_ascii=False, separators=(",", ":"))


def oppdater_ld(hode, url, alt):
    """Legger "image" i første JSON-LD-blokk av riktig type. Returnerer (hode, antall_endret)."""
    blokker = list(re.finditer(r'(<script type="application/ld\+json">)(.*?)(</script>)', hode, re.S))
    kandidat = None
    for typ in LD_TYPER:
        for m in blokker:
            try:
                obj = json.loads(m.group(2))
            except Exception:
                continue
            if isinstance(obj, dict) and obj.get("@type") == typ and "@graph" not in obj:
                kandidat = (m, obj, typ)
                break
        if kandidat:
            break
    if not kandidat:
        return hode, 0, "ingen passende JSON-LD"
    m, obj, typ = kandidat
    bilde = lag_ld_bilde(url, alt)
    if "image" in obj:
        # eksisterende image: sett vårt PNG først hvis den peker på en SVG/ikke finnes som PNG
        return hode, 0, "har allerede image"
    tekst = m.group(2)
    mal = re.compile(r'("@type"\s*:\s*"' + typ + r'"\s*,)(\s*)')
    mm = mal.search(tekst)
    if mm:
        ny = tekst[: mm.start()] + mm.group(1) + mm.group(2) + f'"image":{bilde},' + mm.group(2) + tekst[mm.end():]
        # første mellomrom/linjeskift gjentas bare hvis det var linjeskift; unngå doble mellomrom i kompakt JSON
        if "\n" not in mm.group(2):
            ny = tekst[: mm.start()] + mm.group(1) + mm.group(2) + f'"image":{bilde},' + tekst[mm.end():]
    else:
        return hode, 0, "fant ikke @type-plassering"
    # kontroll: samme innhold som før, pluss image
    try:
        ny_obj = json.loads(ny)
    except Exception as e:
        return hode, 0, f"ugyldig JSON etter endring: {e}"
    ny_uten = {k: v for k, v in ny_obj.items() if k != "image"}
    if ny_uten != obj:
        return hode, 0, "innholdet endret seg uventet"
    return hode[: m.start(2)] + ny + hode[m.end(2):], 1, typ


def oppdater_side(s, filrel, png_rel, alt):
    """Returnerer (ny_html, logg). Kun <head> endres."""
    logg = []
    if "</head>" not in s:
        return s, ["ingen </head>"]
    ende = s.index("</head>")
    hode, rest = s[:ende], s[ende:]
    url = f"{SITE}/{png_rel}"

    tittel = les_attr(hode, r"<title>(.*?)</title>")
    beskr = les_attr(hode, r'<meta name="description" content="([^"]*)"')
    kanon = les_attr(hode, r'<link rel="canonical" href="([^"]+)"')
    er_artikkel = filrel.startswith("artikler/") and not filrel.endswith("index.html")

    # ---- Open Graph: bilde (+ underegenskaper rett etter bildet) ----
    bilde_tagger = [meta_prop("og:image", url)]
    for navn, verdi in (("og:image:width", str(BRED)), ("og:image:height", str(HOYDE)), ("og:image:type", "image/png")):
        if not har(hode, "property", navn):
            bilde_tagger.append(meta_prop(navn, verdi))
    alt_tag_finnes = har(hode, "property", "og:image:alt")
    if alt_tag_finnes:
        hode = finn_tag(hode, "property", "og:image:alt").sub(lambda m: meta_prop("og:image:alt", alt), hode, count=1)
    else:
        bilde_tagger.append(meta_prop("og:image:alt", alt))

    ekstra = []  # tagger som legges sammen i ett blokk etter siste eksisterende og:/twitter:-tag
    mal_og_img = finn_tag(hode, "property", "og:image")
    if mal_og_img.search(hode):
        hode = mal_og_img.sub(lambda m: "\n".join(bilde_tagger), hode, count=1)
        logg.append("og:image erstattet")
    else:
        ekstra = bilde_tagger[:]
        logg.append("og:image lagt til")

    # ---- Open Graph: grunnfelt som mangler ----
    grunn = []
    if not har(hode, "property", "og:type"):
        grunn.append(meta_prop("og:type", "article" if er_artikkel else "website"))
    if tittel and not har(hode, "property", "og:title"):
        grunn.append(meta_prop("og:title", tittel))
    if beskr and not har(hode, "property", "og:description"):
        grunn.append(meta_prop("og:description", beskr))
    if kanon and not har(hode, "property", "og:url"):
        grunn.append(meta_prop("og:url", kanon))
    if not har(hode, "property", "og:site_name"):
        grunn.append(meta_prop("og:site_name", "inflasjonskalkulator.no"))
    if not har(hode, "property", "og:locale"):
        grunn.append(meta_prop("og:locale", "nb_NO"))
    ekstra = grunn + ekstra

    # ---- Twitter / X ----
    tw = []
    if har(hode, "name", "twitter:card"):
        hode = finn_tag(hode, "name", "twitter:card").sub(lambda m: meta_navn("twitter:card", "summary_large_image"), hode, count=1)
    else:
        tw.append(meta_navn("twitter:card", "summary_large_image"))
    og_tittel = les_attr(hode, r'<meta property="og:title" content="([^"]*)"') or tittel
    og_beskr = les_attr(hode, r'<meta property="og:description" content="([^"]*)"') or beskr
    if og_tittel and not har(hode, "name", "twitter:title"):
        tw.append(meta_navn("twitter:title", og_tittel))
    if og_beskr and not har(hode, "name", "twitter:description"):
        tw.append(meta_navn("twitter:description", og_beskr))
    tw_bilde = [meta_navn("twitter:image", url)]
    if har(hode, "name", "twitter:image:alt"):
        hode = finn_tag(hode, "name", "twitter:image:alt").sub(lambda m: meta_navn("twitter:image:alt", alt), hode, count=1)
    else:
        tw_bilde.append(meta_navn("twitter:image:alt", alt))
    mal_tw_img = finn_tag(hode, "name", "twitter:image")
    if mal_tw_img.search(hode):
        hode = mal_tw_img.sub(lambda m: "\n".join(tw_bilde), hode, count=1)
    else:
        tw += tw_bilde
    ekstra += tw

    # ---- sett inn samlet blokk ----
    if ekstra:
        blokk = "\n".join(ekstra)
        siste = None
        for m in re.finditer(r'<meta\s+(?:property="(?:og|article):[^"]*"|name="twitter:[^"]*")[^>]*>', hode):
            siste = m
        if siste:
            hode = hode[: siste.end()] + "\n" + blokk + hode[siste.end():]
        else:
            kan = re.search(r'<link rel="canonical"[^>]*>', hode)
            if kan:
                hode = hode[: kan.end()] + "\n" + blokk + hode[kan.end():]
            else:
                hode = hode.rstrip("\n") + "\n" + blokk + "\n"

    # ---- JSON-LD ----
    hode, n, info = oppdater_ld(hode, url, alt)
    logg.append("json-ld: " + info)
    return hode + rest, logg


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    kart = json.load(open(sys.argv[1], encoding="utf-8"))
    endret = 0
    sammendrag = {}
    for filrel, v in kart.items():
        s = open(filrel, encoding="utf-8", newline="").read()
        ny, logg = oppdater_side(s, filrel, v["png"], v["alt"])
        for l in logg:
            sammendrag[l] = sammendrag.get(l, 0) + 1
        if ny != s:
            with open(filrel, "w", encoding="utf-8", newline="") as f:
                f.write(ny)
            endret += 1
    print("Sider endret:", endret, "av", len(kart))
    for k, v in sorted(sammendrag.items()):
        print(f"  {v:4d}  {k}")


if __name__ == "__main__":
    main()
