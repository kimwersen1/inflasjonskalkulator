export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    let path = url.pathname;

    // Fjern trailing slash (unntatt root)
    if (path.endsWith('/') && path !== '/') {
      path = path.slice(0, -1);
    }

    // Redirects for gamle/feil URL-er
    const redirects = {
      '/mnd': '/kpi-rapport',
      '/år': '/kpi-rapport',
      // Feilskrevne interne lenker som ellers ga 404 (301 til riktig side)
      '/nettolonn-kalkulator': '/nettolønn-kalkulator',
      '/artikler/nettolonn-kalkulator': '/nettolønn-kalkulator',
      '/lønn-etter-skatt': '/nettolønn-kalkulator',
      '/lonn-etter-skatt': '/nettolønn-kalkulator',
      '/artikler/valuta-kalkulator': '/valuta-kalkulator',
      '/artikler/lønnskalkulator': '/lønnskalkulator',
      '/kalkulatorer/lonnskalkulator': '/lønnskalkulator',
      '/lønn-kalkulator': '/lønnskalkulator',
      '/artikler/mva-kalkulator': '/mva-kalkulator',
      '/kalkulatorer/skattekalkulator': '/skattekalkulator',
      '/skatt-kalkulator': '/skattekalkulator',
      '/kalkulatorer/reallonnskalkulator': '/artikler/reallonnsvekst-2026',
      '/inflasjonsberegner': '/',
      '/inflasjonskalkulator': '/',
      '/kalkulator': '/kalkulatorer',
      '/artikler/minstelønn-norge': '/artikler/minstelonn-norge',
      '/aksjesparekonto': '/artikler/aksjesparekonto',
      '/boliglaanskalkulator': '/boliglånskalkulator',
      '/feriepenger-kalkulator': '/feriepengekalkulator',
      '/arslonn-kalkulator': '/artikler/arslonn-kalkulator',
      '/artikler/ingeniør-lonn': '/artikler/ingenior-lonn',
      '/artikler/inflasjon': '/artikler/hva-er-inflasjon',
      '/artikler/inflasjon-og-renter': '/artikler/rentehevinger-og-inflasjon',
      '/artikler/kapitalinntekt-skatt': '/artikler/skatt-aksjer',
      '/artikler/bsu': '/artikler/bsu-2026',
      '/artikler/studielaan-guide': '/artikler/studielan-lanekassen',
      '/artikler/studielaan-lanekassen': '/artikler/studielan-lanekassen',
      '/artikler/aksjesparekonto-ask': '/artikler/aksjesparekonto',
      '/pensjonsalder-kalkulator': '/pensjonskalkulator',
      '/lonnskalkulator': '/lønnskalkulator',
      '/boliglanskalkulator': '/boliglånskalkulator',
      '/kalkulatorer/pensjonskalkulator': '/pensjonskalkulator',
      '/kalkulatorer/boligpriskalkulator': '/boligverdi-kalkulator',
      '/kalkulatorer/kjopekraft': '/',
    };
    // Slå opp på avkodet sti, slik at tegn som å/ø/æ også matcher
    let redirectKey = path;
    try { redirectKey = decodeURIComponent(path).normalize('NFC'); } catch (e) {}
    if (redirects[redirectKey] && redirects[redirectKey] !== redirectKey) {
      return Response.redirect(url.origin + encodeURI(redirects[redirectKey]), 301);
    }

    // Prøv å hente filen direkte
    const directUrl = new URL(url.toString());
    directUrl.pathname = path;
    let response = await env.ASSETS.fetch(new Request(directUrl.toString(), request));
    if (response.status !== 404) return response;

    // Prøv med .html
    const htmlUrl = new URL(url.toString());
    htmlUrl.pathname = path + '.html';
    response = await env.ASSETS.fetch(new Request(htmlUrl.toString(), request));
    if (response.status !== 404) return response;

    // Prøv index.html i mappen
    const indexUrl = new URL(url.toString());
    indexUrl.pathname = path + '/index.html';
    response = await env.ASSETS.fetch(new Request(indexUrl.toString(), request));
    if (response.status !== 404) return response;

    // Prøv uten leading slash + .html (for undermapper som artikler/)
    const parts = path.split('/');
    if (parts.length >= 3) {
      const altUrl = new URL(url.toString());
      altUrl.pathname = parts.join('/') + '.html';
      response = await env.ASSETS.fetch(new Request(altUrl.toString(), request));
      if (response.status !== 404) return response;
    }

    // Fallback til 404
    return response;
  }
}